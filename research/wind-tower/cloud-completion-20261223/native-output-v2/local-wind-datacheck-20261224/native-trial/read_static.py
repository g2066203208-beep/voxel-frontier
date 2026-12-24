# -*- coding: utf-8 -*-
"""Read-only Abaqus ODB extractor for the four independent static perturbations.
Run via Abaqus Python, not system Python. No solver invocation or original ODB modification.
Reference coordinates, SI (N,m,Pa); CSV stress converted to MPa.
"""
from __future__ import print_function
import csv,io,json,os,sys
import numpy as np
from odbAccess import openOdb
from abaqusConstants import INTEGRATION_POINT

SOLIDS=['CSEG_%02d-1'%i for i in range(1,32)]+['FLANGE_SOLID-1']+['SSEG_%02d-1'%i for i in range(1,5)]
PT='PT_36X15P2-1'
TARGETS=SOLIDS+[PT]
STEPS=['S70_M_CONTROL','S70_F_CONTROL','S56_M_CONTROL','S56_F_CONTROL']
COMP=('S11','S22','S33','S12','S13','S23')
def writecsv(path,rows):
    if not rows:raise RuntimeError('Missing rows: '+path)
    keys=list(rows[0])
    with io.open(path,'w',encoding='ascii',newline='') as f:
        f.write(u','.join(keys)+u'\n')
        for row in rows:f.write(u','.join(u'%s'%row[k] for k in keys)+u'\n')
def writej(path,x):
    with open(path,'w') as f:json.dump(x,f,indent=2,allow_nan=False)
def blocks(frame):
    obj=frame.fieldOutputs['S'];assert tuple(obj.componentLabels)==COMP
    out={}
    for b in obj.bulkDataBlocks:
        if not b.instance or b.instance.name not in TARGETS:continue
        n=b.instance.name
        assert b.position==INTEGRATION_POINT
        if n in SOLIDS:assert b.localCoordSystem is None
        el=np.array(b.elementLabels);ip=np.array(b.integrationPoints)
        a=np.array(b.data,dtype=float)
        assert a.ndim==2 and len(a)==len(el)==len(ip) and np.isfinite(a).all()
        ix=np.lexsort((ip,el))
        if n in out:
            assert np.array_equal(out[n][0],np.c_[el[ix],ip[ix]]) and np.array_equal(out[n][1],a[ix]*1e-6),n
        out[n]=(np.c_[el[ix],ip[ix]],a[ix]*1e-6)
    assert set(out)==set(TARGETS),('missing target stress instances',sorted(set(TARGETS)-set(out)))
    return out
def vm(s):
    assert s.shape[1]==6
    return np.sqrt(.5*((s[:,0]-s[:,1])**2+(s[:,1]-s[:,2])**2+(s[:,2]-s[:,0])**2)+3*np.sum(s[:,3:]**2,axis=1))
def principal(s):
    return np.linalg.eigvalsh(s[:,[0,3,4,3,1,5,4,5,2]].reshape((-1,3,3)))
def field_vector(v):
    try:a=np.array(v.data,dtype=float)
    except Exception:a=np.array(v.dataDouble,dtype=float)
    assert np.isfinite(a).all()
    return a[:3]
def mean_u(frame,region):
    vals=frame.fieldOutputs['U'].getSubset(region=region).values
    assert len(vals)>0
    return len(vals),np.mean([field_vector(v) for v in vals],axis=0)
def support_reaction(frame,root):
    # The archived global/extract_ir120.py established these 180 physical supports.
    wanted={}
    for n,count in [('CSEG_01-1',144),(PT,36)]:
        inst=root.instances[n]
        nodes={node.label:np.array(node.coordinates,dtype=float) for node in inst.nodes if abs(node.coordinates[1])<1e-5}
        assert len(nodes)==count,(n,len(nodes))
        wanted[n]=nodes
    total=np.zeros(3);moment=np.zeros(3);rows=0
    for v in frame.fieldOutputs['RF'].values:
        if not v.instance:continue
        n=v.instance.name
        if n in wanted and v.nodeLabel in wanted[n]:
            f=field_vector(v)
            total+=f;moment+=np.cross(wanted[n].pop(v.nodeLabel),f);rows+=1
    assert rows==180 and all(not x for x in wanted.values())
    return total,moment
def flange_radii(inst,keys):
    # C3D8 full integration ordering, exactly as archived A100_TCU068/extract.py.
    xyz={n.label:n.coordinates for n in inst.nodes}
    es=sorted(inst.elements,key=lambda e:e.label)
    X=np.array([[xyz[j] for j in e.connectivity] for e in es],dtype=float)
    assert X.shape[1:]==(8,3)
    N=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])
    ip=N[[0,1,3,2,4,5,7,6]]/np.sqrt(3.)
    wt=np.prod(1+ip[:,None,:]*N[None,:,:],axis=2)/8.
    pos=np.matmul(wt,X).reshape(-1,3)
    expected=np.c_[np.repeat([e.label for e in es],8),np.tile(np.arange(1,9),len(es))]
    assert np.array_equal(expected,keys)
    return np.hypot(pos[:,0],pos[:,2])
def concrete_cut(inst):
    # Lowest C3D8R layer midpoint; concrete-only nominal reference section.
    xyz={n.label:np.array(n.coordinates,dtype=float) for n in inst.nodes}
    el=sorted(inst.elements,key=lambda e:e.label)
    assert all(e.type=='C3D8R' for e in el)
    xx=np.array([[xyz[k] for k in e.connectivity] for e in el])
    assert np.all(np.ptp(xx[:,[0,3,4,7],1],axis=1)<.0001)
    assert np.all(np.ptp(xx[:,[1,2,5,6],1],axis=1)<.0001)
    mid=.5*(xx[:,[0,3,7,4]]+xx[:,[1,2,6,5]])
    x,z=mid[:,:,0],mid[:,:,2]
    area=.5*abs((x*np.roll(z,-1,axis=1)-z*np.roll(x,-1,axis=1)).sum(axis=1))
    assert np.min(area)>0
    coords=mid.mean(axis=1);mask=abs(coords[:,1]-coords[:,1].min())<.0001
    assert int(mask.sum())==96
    return np.array([e.label for e in el]),mask,area[mask],coords[mask]
def cut_actions(s,mask,area,coords):
    tr=s[mask][:,[3,1,5]]*area[:,None]
    origin=np.array([0.,coords[:,1].mean(),0.])
    return tr.sum(axis=0),np.cross(coords-origin,tr).sum(axis=0)
def main():
    odb,out=sys.argv[1:3]
    if os.path.exists(out):raise RuntimeError('Extraction directory already exists')
    os.makedirs(out)
    db=openOdb(path=odb,readOnly=True)
    try:
        root=db.rootAssembly
        assert list(db.steps.keys())==['PT_BALANCE','Gravity']+STEPS
        assert abs(db.steps['PT_BALANCE'].frames[-1].frameValue-1.)<1e-6
        gr=db.steps['Gravity'].frames[-1];assert abs(gr.frameValue-1.)<1e-6
        g=blocks(gr);R0,M0=support_reaction(gr,root)
        flange='FLANGE_SOLID-1';rr=flange_radii(root.instances[flange],g[flange][0])
        outer=np.flatnonzero(rr>=2.35);assert len(outer)>0
        geom={n:concrete_cut(root.instances[n]) for n in SOLIDS if n.startswith('CSEG_')}
        rings=['R46_%02d_U'%i for i in range(1,37)]
        initial=dict(PT_total_MN=float(g[PT][1][:,0].sum()*.00112),flange_VM_MPa=float(vm(g[flange][1]).max()),support_F_N=R0.tolist(),support_M_Nm=M0.tolist())
        writej(os.path.join(out,'initial.json'),initial)
        regions=[];profiles=[];cuts=[];summary=[];arrays={}
        for step in STEPS:
            fr=db.steps[step].frames[-1]
            d=blocks(fr);R,M=support_reaction(fr,root)
            total={}
            for n in TARGETS:
                assert np.array_equal(g[n][0],d[n][0]) and g[n][1].shape==d[n][1].shape
                x=g[n][1]+d[n][1];total[n]=x
                if n in SOLIDS:
                    p=principal(x);v=vm(x);i=int(v.argmax())
                    regions.append(dict(step=step,instance=n,VM_total_max_MPa=float(v[i]),element=int(g[n][0][i,0]),ip=int(g[n][0][i,1]),S1_total_max_MPa=float(p[:,-1].max()),S3_total_min_MPa=float(p[:,0].min()),S22_delta_abs_max_MPa=float(abs(d[n][1][:,1]).max())))
                    if n in geom:
                        el,mask,area,coords=geom[n];assert np.array_equal(el,g[n][0][:,0]) and np.all(g[n][0][:,1]==1)
                        df,dm=cut_actions(d[n][1],mask,area,coords);tf,tm=cut_actions(x,mask,area,coords)
                        cuts.append(dict(step=step,instance=n,y_m=float(coords[:,1].mean()),area_m2=float(area.sum()),delta_N_MN=float(df[1]),delta_VX_MN=float(df[0]),delta_VZ_MN=float(df[2]),delta_MX_MNm=float(dm[0]),delta_MZ_MNm=float(dm[2]),total_N_MN=float(tf[1]),total_VX_MN=float(tf[0]),total_VZ_MN=float(tf[2]),total_MX_MNm=float(tm[0]),total_MZ_MNm=float(tm[2])))
                arrays[step+'_'+n+'_delta_S_MPa']=d[n][1]
            v=vm(total[flange]);i=int(v.argmax());j=int(outer[v[outer].argmax()])
            _,ub=mean_u(gr,root.nodeSets['SET_RNA_RP']);_,du=mean_u(fr,root.nodeSets['SET_RNA_RP'])
            for n in rings:
                ns=root.nodeSets[n];nb,b=mean_u(gr,ns);nd,x=mean_u(fr,ns);assert nb==nd
                profiles.append(dict(step=step,ring=n,node_count=nb,delta_UX_m=float(x[0]),delta_UY_m=float(x[1]),delta_UZ_m=float(x[2]),total_UX_m=float((b+x)[0]),total_UY_m=float((b+x)[1]),total_UZ_m=float((b+x)[2]),total_horizontal_m=float(np.hypot((b+x)[0],(b+x)[2]))))
            summary.append(dict(step=step,RNA_delta_horizontal_m=float(np.hypot(du[0],du[2])),RNA_total_horizontal_m=float(np.hypot((ub+du)[0],(ub+du)[2])),flange_VM_total_MPa=float(v[i]),flange_el=int(g[flange][0][i,0]),flange_ip=int(g[flange][0][i,1]),flange_r_m=float(rr[i]),outer_VM_total_MPa=float(v[j]),concrete_top_S1_total_MPa=float(principal(total['CSEG_31-1'])[:,-1].max()),steel_bottom_VM_total_MPa=float(vm(total['SSEG_01-1']).max()),PT_delta_max_MPa=float(d[PT][1][:,0].max()),RF_X_N=float(R[0]),RF_Y_N=float(R[1]),RF_Z_N=float(R[2]),M_X_Nm=float(M[0]),M_Y_Nm=float(M[1]),M_Z_Nm=float(M[2])))
        for n in TARGETS:
            arrays[n+'_element_ip']=g[n][0];arrays[n+'_base_S_MPa']=g[n][1]
        writecsv(os.path.join(out,'case_summary.csv'),summary);writecsv(os.path.join(out,'solid_regions.csv'),regions)
        writecsv(os.path.join(out,'ring_displacement.csv'),profiles);writecsv(os.path.join(out,'concrete_reference_cuts.csv'),cuts)
        np.savez_compressed(os.path.join(out,'stress_base_and_increment.npz'),**arrays)
        writej(os.path.join(out,'extraction.json'),dict(status='EXTRACTED_NATIVE_ODB',cases=STEPS,region_rows=len(regions),ring_rows=len(profiles),cut_rows=len(cuts),initial=initial,scope='Linear static perturbation plus Gravity tensors once; concrete reference cuts exclude reinforcement and PT. Support reactions are increments; compare with actual load projection including lever arms. No acceleration or nonlinear failure inference.'))
    finally:db.close()
if __name__=='__main__':main()

