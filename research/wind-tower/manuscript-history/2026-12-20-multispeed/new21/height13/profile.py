"""Abaqus Python, read-only after successful H120 completion.
    abaqus python profile.py FE21_DIRECTORY
W11 and D11 are independent linear perturbations from the same IR120
gravity checkpoint. D11-W11 denotes a reconstructed earthquake component.
Y is vertical. Units in the output are m, s, MPa, MN and MN m.
"""
from pathlib import Path as P
import csv
import hashlib
import json
import re
import sys
import numpy as np

HERE=P(__file__).resolve().parent
OUT=HERE/'data'
sys.path.insert(0,str(HERE.parent/'sections'))
from section import parse, jac, summary, mag

CASES=('W11','D11-W11','D11')
PARTS=['CSEG_%02d-1'%j for j in range(1,32)]+['SSEG_%02d-1'%j for j in range(1,5)]
RINGS=['R46_%02d_U'%j for j in list(range(1,32))+[33,34,35,36]]
TS=np.r_[np.arange(30.,279.),278.995]
assert len(TS)==250

def sha(f):
    h=hashlib.sha256()
    with f.open('rb') as stream:
        for buf in iter(lambda:stream.read(2**20),b''):
            h.update(buf)
    return h.hexdigest()

def write_table(name,rows):
    with (OUT/name).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def cut(X):
    """Lowest of four C3D8R layers. Natural coordinate xi is vertical."""
    low,up=X[:,[0,3,7,4]],X[:,[1,2,6,5]]
    for face in [low,up]:
        assert mag(np.ptp(face[:,:,1],axis=1))<1.e-7
    assert np.min(up[:,:,1]-low[:,:,1])>0
    mid=.5*(low+up)
    center=mid.mean(axis=1)
    assert mag(center-X.mean(axis=1))<1.e-9
    levels=np.unique(np.round(center[:,1],5))
    assert len(levels)==4
    ids=np.where(abs(center[:,1]-center[:,1].min())<1.e-7)[0]
    assert len(ids)==96
    xyz=center[ids]
    # Cross-check 1-point reduced quadrature with the polygon area.
    x,z=mid[ids,:,0],mid[ids,:,2]
    polygon=.5*abs(np.sum(x*np.roll(z,-1,axis=1)-z*np.roll(x,-1,axis=1),axis=1))
    area=4.*jac(X[ids],np.zeros((1,3)))[:,0]
    assert area.min()>0 and mag(area-polygon)<1.e-11
    geom=summary(xyz,area)
    yc=float(xyz[:,1].mean())
    assert abs(yc-(7.*X[:,:,1].min()+X[:,:,1].max())/8.)<.0001
    M1=-xyz[:,2]*area
    M3= xyz[:,0]*area
    weights=np.column_stack([area,M1,M3])
    # Unit axial field and two bending gradients, about the axis at this cut.
    xx,zz=xyz[:,0],xyz[:,2]
    matrix=np.column_stack([np.ones(len(ids)),-zz,xx]).T@weights
    assert mag(matrix[0,1:])<1.e-5 and mag(matrix[1:,0])<1.e-5
    assert abs(matrix[1,2])<1.e-5 and min(matrix[1,1],matrix[2,2])>0
    geom.update(cut_m=round(yc,5),area_error_m2=mag(area-polygon),
        levels_m=levels.tolist(),unit_and_gradient_check=matrix.tolist())
    return ids,weights,geom

def geometry(parent,assembly=None):
    """Use input precision for centroids and areas; validate ODB labels and positions."""
    with parent.open(encoding='ascii') as fh:
        deck=fh.read(4300000)
    assert '*End Assembly' in deck
    res={};checks={}
    for name,ring in zip(PARTS,RINGS):
        part=name[:-2]
        concrete=name.startswith('C')
        count,kind,nip,nnode=(384,'C3D8R',1,48) if concrete else (96,'C3D8I',8,24)
        X=parse(deck,part,kind,count)
        lines=deck.split('*Part, name='+part+'\n')[1].split('*End Part')[0]
        conn=np.fromstring(lines.split('*Element, type='+kind+'\n')[1].split('*')[0].replace(',',' '),sep=' ').reshape(-1,9).astype(int)[:,1:]
        tag='*Nset, nset='+ring+', instance='+name+', generate\n'
        nums=np.fromstring(deck.split(tag)[1].splitlines()[0],sep=',',dtype=int)
        labels=np.arange(nums[0],nums[1]+1,nums[2])
        assert len(labels)==nnode
        by_node=np.zeros((int(conn.max())+1,3))
        by_node[conn]=X
        assert mag(by_node[conn]-X)<1.e-8
        top=float(X[:,:,1].max())
        topids=np.unique(conn[abs(X[:,:,1]-top)<.00001])
        radius=np.hypot(by_node[:,0],by_node[:,2])
        outer=topids[abs(radius[topids]-radius[topids].max())<.00001]
        assert np.array_equal(outer,labels)
        assert mag(by_node[labels].mean(0)-[0.,top,0.])<.00001
        if assembly is not None:
            instance=assembly.instances[name]
            ns=assembly.nodeSets[ring]
            assert list(ns.instanceNames)==[name]
            assert np.array_equal(sorted(nd.label for nd in ns.nodes[0]),labels)
            coords=np.array([by_node[node.label]-np.asarray(node.coordinates) for node in instance.nodes])
            assert mag(coords)<.0001,(name,mag(coords))
            els=sorted(instance.elements,key=lambda e:e.label)
            assert [e.label for e in els]==list(range(1,count+1))
            assert all(e.type==kind for e in els)
            assert np.array_equal(np.asarray([e.connectivity for e in els]),conn)
        info=dict(top_m=round(top,5),ring=ring,nodes=len(labels),segment=name,
                  all_top_nodes=len(topids),element_type=kind,elements=count,points_per_element=nip)
        if concrete:
            ids,weights,geo=cut(X)
            info.update(cut=geo)
        else:
            ids,weights=None,None
        res[name]=(labels,count,nip,ids,weights)
        checks[name]=info
    assert abs(checks[PARTS[30]]['top_m']-112.)<1.e-5 and abs(checks[PARTS[-1]]['top_m']-158.)<1.e-5
    return res,checks

def field(fr,geom):
    from abaqusConstants import INTEGRATION_POINT, NODAL
    u,s=fr.fieldOutputs['U'],fr.fieldOutputs['S']
    assert tuple(u.componentLabels[:3])==('U1','U2','U3')
    assert tuple(s.componentLabels)==('S11','S22','S33','S12','S13','S23')
    nodes={};stress={}
    for block in u.bulkDataBlocks:
        if not block.instance or block.instance.name not in geom:continue
        assert block.position==NODAL
        value=np.array(block.data,dtype=float)[:,[0,2]]
        nodes.setdefault(block.instance.name,[]).append((np.array(block.nodeLabels),value))
    for block in s.bulkDataBlocks:
        if not block.instance or block.instance.name not in geom:continue
        name=block.instance.name
        assert block.position==INTEGRATION_POINT and block.localCoordSystem is None
        index=(np.array(block.elementLabels)-1)*geom[name][2]+np.array(block.integrationPoints)-1
        value=np.array(block.data,dtype=float)[:,1]*1.e-6
        stress.setdefault(name,[]).append((index,value))
    assert len(nodes)==len(stress)==35
    out={}
    for name,(labels,count,nip,_,__) in geom.items():
        labs=np.concatenate([p[0] for p in nodes[name]])
        val=np.concatenate([p[1] for p in nodes[name]])
        order=np.argsort(labs)
        sel=order[np.searchsorted(labs[order],labels)]
        assert np.array_equal(labs[sel],labels) and len(np.unique(labs))==len(labs)
        keys=np.concatenate([p[0] for p in stress[name]])
        ax=np.concatenate([p[1] for p in stress[name]])
        perm=np.argsort(keys)
        assert np.array_equal(keys[perm],np.arange(count*nip))
        assert np.isfinite(val).all() and np.isfinite(ax).all()
        out[name]=(val[sel],ax[perm])
    return out

def row(case,t,name,info,geo,U,S):
    u=U.mean(axis=0)
    _,_,nip,ids,weights=geo
    k=int(abs(S).argmax())
    r=dict(case=case,segment=name,ring=info['ring'],nodes=info['nodes'],
           phase_s=round(float(t)-30.,3),time_s=float(t),top_m=info['top_m'],
           U1_m=u[0],U3_m=u[1],U13_m=np.hypot(u[0],u[1]),dS22_abs_MPa=abs(S[k]),
           signed_dS22_MPa=S[k],el=k//nip+1,ip=k%nip+1,
           cut_m='',area_m2='',dN_MN='',dM1_MNm='',dM3_MNm='',dM_MNm='')
    if ids is not None:
        N,M1,M3=S[ids]@weights
        r.update(cut_m=info['cut']['cut_m'],area_m2=info['cut']['area_m2'],
                 dN_MN=N,dM1_MNm=M1,dM3_MNm=M3,dM_MNm=np.hypot(M1,M3))
    return r

def reduce_rows(records):
    by={}
    for r in records:
        by.setdefault((r['case'],r['segment']),[]).append(r)
    out=[]
    for case in CASES:
        for name in PARTS:
            group=by[case,name]
            assert len(group)==250 and np.array_equal([x['time_s'] for x in group],TS)
            U=max(group,key=lambda x:x['U13_m'])
            S=max(group,key=lambda x:x['dS22_abs_MPa'])
            M=max(group,key=lambda x:x['dM_MNm']) if name.startswith('C') else {}
            out.append(dict(case=case,segment=name,ring=U['ring'],nodes=U['nodes'],top_m=U['top_m'],
                U13_m=U['U13_m'],U_phase_s=U['phase_s'],U_time_s=U['time_s'],
                dS22_abs_MPa=S['dS22_abs_MPa'],signed_dS22_MPa=S['signed_dS22_MPa'],
                dS22_phase_s=S['phase_s'],dS22_time_s=S['time_s'],dS22_el=S['el'],dS22_ip=S['ip'],
                cut_m=M.get('cut_m',''),dM_MNm=M.get('dM_MNm',''),dM_phase_s=M.get('phase_s',''),dM_time_s=M.get('time_s','')))
    return out

def main(base):
    from odbAccess import openOdb
    wd=base/'H120'
    inp=wd/'cont.inp'; parent=base/'A120/run.inp'
    assert not (wd/'cont.lck').exists()
    assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (wd/'cont.sta').read_text()
    meta=json.loads((wd/'model.json').read_bytes())
    assert sha(inp)==meta['sha256'] and sha(parent)==meta['standalone_parent_sha256']
    assert meta['rings']==dict(zip(RINGS,PARTS))
    assert [v['name'] for v in meta['cases']]==['W11','D11']
    deck=inp.read_text('ascii')
    assert deck.count('*Modal Dynamic, CONTINUE=NO')==2 and '*Dload' not in deck
    w,d=[deck.split('*Step, name='+case+',')[1].split('*End Step')[0] for case in ('W11','D11')]
    assert '*Base Motion' not in w and d.count('*Base Motion')==2
    assert w==re.sub(r'(?m)^\*Base Motion,[^\n]+\n','',d)
    del deck,w,d
    heights=base/'A120/post/section_fields.npz'
    with np.load(str(heights)) as f:
        assert mag(f['E07_t']-(TS-30))<2.e-5
        # Independent EQ07-only reference, same gravity checkpoint.
        reference={name:f['E07_'+name[0]][:,:,1]*float(meta['ratio']) for name in PARTS[30:32]}
    errors={name:0. for name in reference}
    db=openOdb(path=str(wd/'cont.odb'),readOnly=True)
    records=[]
    try:
        geom,checks=geometry(parent,db.rootAssembly)
        W,D=(db.steps[k] for k in ('W11','D11'))
        assert len(W.frames)==len(D.frames)==280
        first=[field(q.frames[29],geom) for q in (W,D)]
        pre=[max(mag(first[0][name][i]-first[1][name][i]) for name in PARTS) for i in (0,1)]
        assert pre[0]<1.e-5 and pre[1]<.002
        for idx,t in enumerate(TS):
            data=[]
            for st in (W,D):
                frame=st.frames[idx+30]
                assert abs(frame.frameValue-t)<2.e-5
                data.append(field(frame,geom))
            for name in PARTS:
                uw,sw=data[0][name]
                ud,sd=data[1][name]
                ue,se=ud-uw,sd-sw
                if name in reference:
                    errors[name]=max(errors[name],mag(se-reference[name][idx]))
                for case,(uu,ss) in zip(CASES,[(uw,sw),(ue,se),(ud,sd)]):
                    records.append(row(case,t,name,checks[name],geom[name],uu,ss))
            if (idx+1)%50==0:print('profile frames paired',idx+1,flush=True)
    finally:
        db.close()
    assert len(records)==26250 and max(errors.values())<.002,errors
    peaks=reduce_rows(records)
    assert len(peaks)==105
    OUT.mkdir(exist_ok=True)
    write_table('profile_frames.csv',records)
    write_table('profile_peaks.csv',peaks)
    info=dict(verified=True,model='IR120',cases=CASES,
        reconstructed='D11-W11 at matching times, nodes and integration points before means and norms',
        coordinate_units='m',stress_units='MPa',moment_units='MN m',step_window_s=[30.,278.995],
        fields_per_case=250,reference_earthquake='A120 E07 scaled by I7D/I7R',
        I7D_I7R=meta['ratio'],max_error_dS22_MPa=errors,prequake_29s_U_m_S_MPa=pre,
        input_sha256=meta['sha256'],parent_sha256=meta['standalone_parent_sha256'],
        reference_sections_sha256=sha(heights),odb_sha256=sha(wd/'cont.odb'),
        frame_sha256=sha(OUT/'profile_frames.csv'),peaks_sha256=sha(OUT/'profile_peaks.csv'),
        geometry=checks)
    (OUT/'profile_check.json').write_text(json.dumps(info,indent=2,allow_nan=False)+'\n',encoding='utf8')
    print('Verified',errors,flush=True)

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Keep assertions enabled')
    main(P(sys.argv[1]).resolve())

