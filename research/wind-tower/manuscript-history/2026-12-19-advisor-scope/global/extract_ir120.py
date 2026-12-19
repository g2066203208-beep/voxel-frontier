"""Abaqus 2025 Python, read-only. No analysis step is run.

Collect W, E, C separate IR120 histories and fields on strictly matched clocks.
Units m, s, MPa, MN, MN m. X and Z horizontal, Y vertical.
"""
import csv, json, re, os
import numpy as np
from pathlib import Path
from odbAccess import openOdb
from abaqusConstants import INTEGRATION_POINT
OUT = Path('data')
OUT.mkdir(exist_ok=True)
NAMES = ['CSEG_%02d-1'%i for i in range(1,32)] + ['SSEG_%02d-1'%i for i in range(1,5)]
def save(name,rows):
    with (OUT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def history(db,d,tag,deck):
    start=0 if tag=='E' else 6000
    times=(np.arange(16000)+start)*.005
    regions=d.historyRegions
    ref=regions['Node ASSEMBLY.1'].historyOutputs
    def load(reg,key):
        arr=np.asarray(reg[key].data,dtype=float)[start:start+16000]
        assert arr.shape==(16000,2) and np.max(abs(arr[:,0]-times))<1.e-5
        return arr[:,1]
    ref_u_a=np.column_stack([load(ref,k) for k in ('U1','U3','A1','A3')])
    ground=np.zeros((16000,2))
    if tag!='W':
        for j,axis in enumerate(('X','Z')):
            amp='EQ04_'+axis
            assert '*Base Motion, dof=%s, type=ACCELERATION, amplitude=%s'%(1+j*2,amp) in deck
            block=re.search(r'(?im)^\*Amplitude, name='+amp+r',.*\n([^*]+)',deck)[1]
            a=np.fromstring(block.replace(',',' '),sep=' ').reshape(-1,2)
            assert np.allclose(a[:,0][(a[:,0]>=times[0])&(a[:,0]<=times[-1])],times,rtol=0,atol=1e-8)
            ground[:,j]=np.interp(times,a[:,0],a[:,1])
    shear=np.zeros_like(ground)
    moment=np.zeros_like(ground)
    support_c=np.zeros_like(ground)
    count=[0,0]
    for name in regions.keys():
        if not name.startswith(('Node CSEG_01-1.','Node PT_36X15P2-1.')):continue
        reg=regions[name].historyOutputs
        if 'RF1' not in reg.keys():continue
        force=np.column_stack([load(reg,'RF%d'%j) for j in (1,2,3)])
        ins,n=name[5:].split('.')
        pos=np.array(db.rootAssembly.instances[ins].getNodeFromLabel(int(n)).coordinates,dtype=float)
        assert abs(pos[1])<1.e-5
        shear+=force[:,[0,2]]
        mm=np.cross(pos,force)[:,[0,2]]
        moment+=mm
        if ins.startswith('CSEG'):support_c+=mm;count[0]+=1
        else:count[1]+=1
    assert count==[144,36]
    res=np.column_stack([times,ref_u_a,ground,ref_u_a[:,2:]+ground,shear,moment,support_c])
    assert np.isfinite(res).all()
    hdr='time_s,U1_m,U3_m,A1_ms2,A3_ms2,agX_ms2,agZ_ms2,absA1_ms2,absA3_ms2,RF1_N,RF3_N,M1_Nm,M3_Nm,concrete_support_M1_Nm,concrete_support_M3_Nm'
    np.savetxt(str(OUT/(tag+'_matched.csv.gz')),res,delimiter=',',header=hdr,comments='',fmt='%.12g')
    return count
def geometry(inst):
    # C3D8R: the two horizontal faces are normal to parent coordinate 1.
    # Mid-height cut: connect midpoints of vertical edges in natural order.
    xyz={n.label:np.asarray(n.coordinates,dtype=float) for n in inst.nodes}
    el=sorted(inst.elements,key=lambda e:e.label)
    assert all(e.type=='C3D8R' for e in el)
    xx=np.asarray([[xyz[k] for k in e.connectivity] for e in el])
    assert (np.ptp(xx[:,[0,3,4,7],1],axis=1)<.0001).all()
    assert (np.ptp(xx[:,[1,2,5,6],1],axis=1)<.0001).all()
    assert (xx[:,1,1]>xx[:,0,1]).all()
    mid=.5*(xx[:,[0,3,7,4]]+xx[:,[1,2,6,5]])
    x,z=mid[:,:,0],mid[:,:,2]
    area=.5*abs((x*np.roll(z,-1,axis=1)-z*np.roll(x,-1,axis=1)).sum(axis=1))
    assert area.min()>0
    coords=mid.mean(axis=1)
    first=coords[:,1].min()
    # For each segment, cut the lowest of its four C3D8R layers at mid-height.
    mask=abs(coords[:,1]-first)<.0001
    assert sum(mask)==96 and abs(np.sum(area[mask,None]*coords[mask][:,[0,2]],axis=0)).max()<.001
    return np.asarray([e.label for e in el]),mask,area[mask],coords[mask]
def fields(fr,k):
    obj=fr.fieldOutputs[k]
    taken={}
    if k=='S':assert tuple(obj.componentLabels)==('S11','S22','S33','S12','S13','S23')
    for x in obj.bulkDataBlocks:
        if not x.instance or x.instance.name not in NAMES:continue
        n=x.instance.name
        assert n not in taken
        if k=='S':
            assert x.localCoordSystem is None and x.position==INTEGRATION_POINT
            el=np.array(x.elementLabels); ip=np.array(x.integrationPoints)
            idx=np.lexsort((ip,el))
            taken[n]=(el[idx],ip[idx],np.array(x.data,dtype=float)[idx]*1e-6)
        else:
            lab=np.array(x.nodeLabels);idx=np.argsort(lab)
            taken[n]=(lab[idx],np.array(x.data,dtype=float)[idx])
    assert len(taken)==35
    return taken
def collect(tag):
    wd=Path('raw')/tag
    assert 'COMPLETED SUCCESSFULLY' in (wd/'run.sta').read_text()
    db=openOdb(path=str((wd/'run.odb').resolve()),readOnly=True)
    d=db.steps[list(db.steps.keys())[-1]]
    root=db.rootAssembly
    assert db.steps['PT_BALANCE'].frames[-1].frameValue==db.steps['Gravity'].frames[-1].frameValue==1
    assert abs(d.frames[-1].frameValue-(79.995 if tag=='E' else 110))<.00001
    print('Reading matched histories',tag,flush=True)
    supports=history(db,d,tag,next(wd.glob('*.inp')).read_text())
    g=fields(db.steps['Gravity'].frames[-1],'S')
    top={}; geom={}; ztop={}
    for n in NAMES:
        inst=root.instances[n]; nodes=inst.nodeSets['FACE_TOP'].nodes
        assert len(nodes)==(144 if n.startswith('C') else 48)
        top[n]=np.asarray(sorted(node.label for node in nodes))
        ht=np.array([node.coordinates[1] for node in nodes],dtype=float)
        assert np.ptp(ht)<1.e-4
        ztop[n]=round(float(ht.mean()),4)
        if n.startswith('C'):geom[n]=geometry(inst)
    first=0 if tag=='E' else 30
    assert abs(ztop['SSEG_04-1']-158)<.001
    out=[];cuts=[]
    print('Reading matched fields',tag,flush=True)
    for j in range(80):
        t=first+j
        fr=d.frames[t]
        assert fr.frameValue==t and sum(len(x.data) for x in fr.fieldOutputs['A'].bulkDataBlocks)==1
        U,S=fields(fr,'U'),fields(fr,'S')
        for n in NAMES:
            labs,vec=U[n];sel=np.searchsorted(labs,top[n])
            assert np.array_equal(labs[sel],top[n])
            u=vec[sel].mean(axis=0)
            el,ip,ds=S[n];gel,gip,gs=g[n]
            assert np.array_equal(el,gel) and np.array_equal(ip,gip)
            total=gs+ds
            ax=ds[:,1];index=np.argmax(np.abs(ax))
            row=dict(tag=tag,phase_s=j,time_s=t,segment=n,top_m=ztop[n],nodes=len(sel),U1_m=u[0],U3_m=u[2],U13_m=np.hypot(u[0],u[2]),dS22_abs_MPa=abs(ax[index]),signed_dS22_MPa=ax[index],el=el[index],ip=ip[index])
            if n.startswith('C'):
                vals=total[:,[[0,3,4],[3,1,5],[4,5,2]]]
                p1=np.linalg.eigvalsh(vals)[:,2]
                row['S1_total_max_MPa']=p1.max();row['mises_total_max_MPa']=''
                ids,mask,A,xyz=geom[n]
                assert np.array_equal(ids,el) and np.all(ip==1)
                dN=A*ax[mask]
                M1=-dN@xyz[:,2]; M3=dN@xyz[:,0]
                cuts.append(dict(tag=tag,phase_s=j,time_s=t,segment=n,cut_m=round(float(xyz[:,1].mean()),5),area_m2=A.sum(),dN_MN=dN.sum(),dM1_MNm=M1,dM3_MNm=M3,dM_MNm=np.hypot(M1,M3)))
            else:
                v=np.sqrt(.5*np.sum((total[:,:3]-total[:,[1,2,0]])**2,axis=1)+3*np.sum(total[:,3:]**2,axis=1))
                row['S1_total_max_MPa']='';row['mises_total_max_MPa']=v.max()
            out.append(row)
    save(tag+'_profiles.csv',out);save(tag+'_cuts.csv',cuts)
    summary=dict(tag=tag,step=d.name,step_end_s=d.frames[-1].frameValue,frames=len(d.frames),sample_count=16000,frame_pairs=80,supports=supports,freq_Hz=[z.frequency for z in list(db.steps['MODAL_30'].frames)[1:]],profile_rows=len(out),cut_rows=len(cuts))
    db.close()
    print(tag,'done',flush=True)
    return summary
if __name__=='__main__':
    summaries=[collect(k) for k in ('E','W','C')]
    (OUT/'readback.json').write_text(json.dumps(summaries,indent=2))
