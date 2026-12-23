# -*- coding: utf-8 -*-
from __future__ import print_function
import os,sys,json,re,csv,hashlib
import numpy as np
from odbAccess import openOdb
from abaqusConstants import INTEGRATION_POINT
F='FLANGE_SOLID-1'; C='CSEG_31-1'; S='SSEG_01-1'; T='PT_36X15P2-1'
STEP='E_TCU068_I7R'
KEYS=['S11','S22','S33','S12','S13','S23']
def write_csv(path,header,rows):
    import io
    with io.open(path,'w',encoding='ascii',newline='') as f:
        f.write(u','.join(header)+u'\n')
        for row in rows:f.write(u','.join(unicode_or_str(v) for v in row)+u'\n')
def unicode_or_str(x):
    try:return unicode(x)
    except NameError:return str(x)
def write_json(path,d):
    with open(path,'w') as f:json.dump(d,f,indent=2)
def fields(frame):
    d={};keys={}
    for b in frame.fieldOutputs['S'].bulkDataBlocks:
        if not b.instance or b.instance.name not in (F,C,S,T):continue
        n=b.instance.name
        if b.position!=INTEGRATION_POINT:continue
        a=np.asarray(b.data,dtype=float)*1e-6
        el=np.asarray(b.elementLabels);ip=np.asarray(b.integrationPoints)
        if n in d:raise RuntimeError('Multiple blocks for '+n+'; native ODB retained for manual extraction')
        ix=np.lexsort((ip,el));d[n]=a[ix];keys[n]=np.c_[el[ix],ip[ix]]
        if not np.isfinite(a).all():raise RuntimeError('Nonfinite stress')
    if set(d)!=set((F,C,S,T)):raise RuntimeError('Required stress outputs not available')
    return d,keys
def vm(a):
    x,y,z,u,v,w=a.T
    return np.sqrt(.5*((x-y)**2+(y-z)**2+(x-z)**2)+3*(u*u+v*v+w*w))
def principal(a):
    return np.linalg.eigvalsh(a[:,[0,3,4,3,1,5,4,5,2]].reshape((-1,3,3)))
def flange_coords(inst):
    xyz={n.label:n.coordinates for n in inst.nodes}
    es=sorted(inst.elements,key=lambda e:e.label)
    X=np.asarray([[xyz[j] for j in e.connectivity] for e in es],dtype=float)
    N=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])
    ip=N[[0,1,3,2,4,5,7,6]]/np.sqrt(3.)
    wt=np.prod(1+ip[:,None,:]*N[None,:,:],axis=2)/8.
    return np.matmul(wt,X).reshape(-1,3)
def main():
    odb,root,out=sys.argv[1:4]
    if not os.path.isdir(out):os.makedirs(out)
    ag=np.loadtxt(os.path.join(root,'base_motion_mps2.csv'),delimiter=',',skiprows=1)
    rec=json.load(open(os.path.join(root,'preflight.json')))
    db=openOdb(path=odb,readOnly=True)
    try:
        gr=db.steps['Gravity'].frames[-1];g,ids=fields(gr)
        freq=[float(fr.frequency) for fr in db.steps['MODAL_30'].frames if getattr(fr,'mode',0)>0]
        init=dict(gravity_end=float(gr.frameValue),PT_MN=float(g[T][:,0].sum()*.00112),flange_VM_MPa=float(vm(g[F]).max()),modal_frequencies_Hz=freq)
        if 'PEEQ' in gr.fieldOutputs:
            q=[np.asarray(b.data,dtype=float).max() for b in gr.fieldOutputs['PEEQ'].bulkDataBlocks if b.instance and b.instance.name==F]
            if q:init['flange_PEEQ_max']=float(max(q))
        write_json(os.path.join(out,'initial.json'),init)
        st=db.steps[STEP]
        # U/A for modal base motion are relative. Add the actual signed ground acceleration once.
        matches=[(n,h.historyOutputs) for n,h in st.historyRegions.items() if all(k in h.historyOutputs for k in ['U1','U3','A1','A3'])]
        preferred=[v for v in matches if v[0].upper()=='NODE ASSEMBLY.1']
        if preferred:matches=preferred
        if len(matches)!=1:raise RuntimeError('Ambiguous RNA RP history: '+str([m[0] for m in matches]))
        history_name,h=matches[0]; u=np.asarray(h['U1'].data); t=u[:,0]; v=[]
        for k in ('U1','U3','A1','A3'):
            q=np.asarray(h[k].data);assert len(q)==len(t) and np.max(abs(q[:,0]-t))<1e-6;v.append(q[:,1])
        ax=np.interp(t,ag[:,0],ag[:,1]);az=np.interp(t,ag[:,0],ag[:,2]);absx=v[2]+ax;absz=v[3]+az
        rp=np.c_[t,v[0],v[1],v[2],v[3],ax,az,absx,absz,np.hypot(v[0],v[1]),np.hypot(absx,absz)]
        write_csv(os.path.join(out,'RNA_reference.csv'),['t_s','U1_rel_m','U3_rel_m','A1_rel','A3_rel','ground_AX','ground_AZ','A1_abs','A3_abs','U_horizontal_m','A_horizontal_abs'],rp)
        xyz=flange_coords(db.rootAssembly.instances[F]); assert len(xyz)==len(g[F])
        radii=np.hypot(xyz[:,0],xyz[:,2]);outer=np.flatnonzero(radii>=2.35);rows=[];ts=[];cc=[];ss=[];tt=[];ringrows=[]
        rings=rec.get('ring_output_sets',[])
        for fr in st.frames:
            d,di=fields(fr);time=float(fr.frameValue)
            for n in g:assert np.array_equal(ids[n],di[n])
            if abs(time)<1e-9:assert max(np.max(abs(x)) for x in d.values())<1e-4
            ff=vm(g[F]+d[F]);j=int(ff.argmax());jj=int(outer[ff[outer].argmax()]);cp=principal(g[C]+d[C]);sv=vm(g[S]+d[S]);
            rows.append([time,ff[j],int(ids[F][j,0]),int(ids[F][j,1]),radii[j],ff[jj],int(ids[F][jj,0]),int(ids[F][jj,1]),float(cp.max()),float(cp.min()),float(sv.max()),float(d[T][:,0].max()),float(d[T][:,0].min()),float((g[T][:,0]+d[T][:,0]).sum()*.00112)])
            ts.append(time);cc.append(d[C]);ss.append(d[S]);tt.append(d[T][:,:1])
            for name in rings:
                try:
                    region=db.rootAssembly.nodeSets[name.upper()]
                    u=fr.fieldOutputs['U'].getSubset(region=region).values
                    a=fr.fieldOutputs['A'].getSubset(region=region).values
                    uv=np.mean([x.data for x in u],axis=0);av=np.mean([x.data for x in a],axis=0)
                    ringrows.append([name,time,len(u),uv[0],uv[2],av[0]+np.interp(time,ag[:,0],ag[:,1]),av[2]+np.interp(time,ag[:,0],ag[:,2])])
                except Exception as e: print('Ring output unavailable:',name,str(e));rings=[];break
        write_csv(os.path.join(out,'joint_frames.csv'),['t_s','flange_total_VM_MPa','flange_element','flange_ip','flange_radius_m','outer_total_VM_MPa','outer_element','outer_ip','concrete_S1_MPa','concrete_S3_MPa','steel_VM_MPa','PT_delta_max_MPa','PT_delta_min_MPa','PT_total_MN'],rows)
        np.savez_compressed(os.path.join(out,'section_fields.npz'),g_C=g[C],g_S=g[S],g_T=g[T][:,:1],t=np.asarray(ts),C=np.asarray(cc),S=np.asarray(ss),T=np.asarray(tt),C_ids=ids[C],S_ids=ids[S],T_ids=ids[T])
        if ringrows:write_csv(os.path.join(out,'ring_outputs.csv'),['set','t_s','node_count','U1_rel','U3_rel','A1_abs','A3_abs'],ringrows)
        summary=dict(status='EXTRACTED',step=STEP,history_region=history_name,history_samples=len(t),history_last_s=float(t[-1]),field_frames=len(rows),field_last_s=float(ts[-1]),top_U_horizontal_peak_m=float(rp[:,9].max()),top_A_absolute_horizontal_peak_mps2=float(rp[:,10].max()),initial=init,ring_output_complete=bool(rings and ringrows),scope='Linear modal perturbation stresses added to gravity/prestress tensor once. No physical failure prediction.')
        assert abs(t[-1]-94.995)<1e-3 and abs(ts[-1]-94.995)<1e-3
        write_json(os.path.join(out,'summary.json'),summary);print(json.dumps(summary,indent=2))
    finally:db.close()
if __name__=='__main__':main()

