"""Read-only Abaqus 2025 Python ODB extractor. Plain MPa in result files."""
import os,sys,csv,json,re
import numpy as np
from pathlib import Path as P
from odbAccess import openOdb
from abaqusConstants import INTEGRATION_POINT
F='FLANGE_SOLID-1';C='CSEG_31-1';S='SSEG_01-1';T='PT_36X15P2-1'
keys=['S11','S22','S33','S12','S13','S23']
def fields(frame,var='S'):
    d={}
    for b in frame.fieldOutputs[var].bulkDataBlocks:
        if not b.instance or b.instance.name not in [F,C,S,T]:continue
        n=b.instance.name
        assert n not in d and b.position==INTEGRATION_POINT
        if n!=T and var=='S':assert b.localCoordSystem is None
        el=np.asarray(b.elementLabels);ip=np.asarray(b.integrationPoints)
        x=np.asarray(b.data,dtype=float)
        assert np.isfinite(x).all()
        if n==F:assert x.shape[0]==6912*8
        if not np.all((ip-1)+(el-1)*(len(el)//el.max())==np.arange(len(el))):
            ix=np.lexsort((ip,el));x=x[ix];el=el[ix];ip=ip[ix]
        assert np.all((ip-1)+(el-1)*(len(el)//el.max())==np.arange(len(el)))
        if var=='S' and n!=T:assert x.shape[1]==6
        d[n]=x*1e-6 if var=='S' else x
    return d
def loc(q):
    xyz={n.label:n.coordinates for n in q.nodes}
    conn={e.label:e.connectivity for e in q.elements}
    assert sorted(conn)==list(range(1,6913))
    X=np.asarray([[xyz[j] for j in conn[i]]for i in sorted(conn)],dtype=float)
    node=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])
    ip=node[[0,1,3,2,4,5,7,6]]/np.sqrt(3.)
    wt=np.prod(1+ip[:,None,:]*node[None,:,:],axis=2)/8
    return (wt@X).reshape(-1,3)
def vm(q):
    a,b,c,u,v,w=q.T
    return np.sqrt(.5*((a-b)**2+(b-c)**2+(a-c)**2)+3*(u*u+v*v+w*w))
def site(i):return str(i//8+1)+'/IP'+str(i%8+1)
def save(file,arr):
    with file.open('w',encoding='utf8',newline='') as f:
        wr=csv.DictWriter(f,list(arr[0].keys()),lineterminator='\n')
        wr.writeheader();wr.writerows(arr)
def initial(db):
    gr=db.steps['Gravity'].frames[-1]
    assert abs(gr.frameValue-1)<1.e-6
    g=fields(gr);p=fields(gr,'PEEQ')[F].reshape(-1)
    assert g[T].shape[0]==36
    xyz=loc(db.rootAssembly.instances[F])
    record=dict(PT_MN=float(g[T][:,0].sum()*.00112),PEEQ=float(p.max()),PEEQ_site=site(int(p.argmax())),gravity_MPa=float(vm(g[F]).max()))
    return g,xyz,record
def histories(db,key,out,g,verify):
    st=db.steps[key];r=st.historyRegions['Node ASSEMBLY.1'].historyOutputs
    a=np.asarray(r['U1'].data)
    t=a[:,0];assert abs(t[0])<1e-6 and np.max(abs(t-.005*np.arange(len(t))))<2e-5
    x=np.column_stack([np.asarray(r[kk].data)[:,1] for kk in ['U1','U3','A1','A3']])
    assert np.isfinite(x).all()
    np.savez_compressed(str(out/(key+'_reference.npz')),t=t,rel=x)
    if verify:return
    hist=[]
    for name in st.historyRegions.keys():
        m=re.match(r'Element FLANGE_SOLID-1\.(\d+) Int Point (\d+)',name)
        if not m:continue
        el,ip=map(int,m.groups());h=st.historyRegions[name].historyOutputs
        hq=np.asarray([h[s].data for s in keys])
        assert np.isfinite(hq).all()
        hist.append(((el-1)*8+ip-1,hq))
    if len(hist)!=48:
        print('history mismatch',len(hist),list(st.historyRegions.keys())[:2]);return
    hist.sort(key=lambda x:x[0]);ts=hist[0][1][0,:,0]
    assert all(np.max(abs(r[1][:,:,0]-ts))<1.e-6 for r in hist)
    ids=np.asarray([i for i,q in hist])
    np.savez_compressed(str(out/(key+'_hist.npz')),t=ts,ip_index=ids,s0=g[F][ids],ds=np.stack([z[:,:,1].T for i,z in hist])*1e-6)
def report(wd,out,verify,onlyinitial,prior_step=None):
    out.mkdir(exist_ok=True,parents=True)
    base=openOdb(path=str(wd/'run.odb'),readOnly=True)
    g,xyz,info=initial(base)
    print('base',info,flush=True)
    np.savez_compressed(str(out/'gravity.npz'),xyz=xyz,**g)
    (out/'initial.json').write_text(json.dumps(info,indent=2))
    if onlyinitial:base.close();return
    if verify:
        db=base;tags=['R4_EQ05_ONLY']
    else:
        base.close()
        label='cont' if (wd/'cont.odb').exists() else 'run'
        assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (wd/(label+'.sta')).read_text(errors='replace')
        db=openOdb(path=str(wd/(label+'.odb')),readOnly=True)
        tags=[r['name'] for r in json.loads((wd/'model.json').read_text())['cases']]
    assert np.max(abs(loc(db.rootAssembly.instances[F])-xyz))<1.e-6
    info['modes_Hz']=[float(fr.frequency) for fr in list(db.steps['MODAL_30'].frames)[1:]]
    assert len(info['modes_Hz'])==30
    (out/'initial.json').write_text(json.dumps(info,indent=2))
    r=np.hypot(xyz[:,0],xyz[:,2])
    masks={'plate':np.arange(len(r)),'bore':np.where(r<=2.15)[0],'anchor':np.where(abs(r-1.75)<=.05)[0],'outer':np.where(r>=2.35)[0]}
    probes=np.array([(k-1)*8+j for k in (4849,4992,6082,6114,6546,6756) for j in range(8)])
    pack={'g_C':g[C],'g_S':g[S],'g_T':g[T][:,:1]}
    inherited=None
    if prior_step is not None:
        assert tags==['C11'] and prior_step==wd/'savedF'/'cont.odb'
        inherited=openOdb(path=str(prior_step),readOnly=True)
        assert np.max(abs(loc(inherited.rootAssembly.instances[F])-xyz))<1.e-6
        freq=np.array([float(fr.frequency) for fr in list(inherited.steps['MODAL_30'].frames)[1:]])
        assert len(freq)==30 and np.allclose(freq, info['modes_Hz'],atol=1.e-6,rtol=1.e-6)
        tags=['F11']+tags
    for key in tags:
        active=inherited if key=='F11' and inherited is not None else db
        st=active.steps[key]; histories(active,key,out,g,verify)
        rows=[];top=[];probed=[];section=[]
        for fr in st.frames:
            time_s=float(fr.frameValue);diff=fields(fr)
            if time_s==0:assert np.max(abs(diff[F]))<1e-5
            q=diff[F]+g[F];mi=vm(q)
            rec=dict(case=key,t_s=time_s,frame=int(fr.frameId))
            for name,ix in masks.items():
                j=ix[np.argmax(mi[ix])]
                rec[name+'_MPa']=float(mi[j]);rec[name+'_site']=site(int(j));rec[name+'_r_m']=float(r[j])
            j=int(mi.argmax())
            top.append([time_s,j]+list(g[F][j])+list(diff[F][j]))
            rec['disturbance_vm_MPa']=float(vm(diff[F]).max())
            for part,name in [(C,'c31'),(S,'s01')]:
                v=diff[part][:,1];rec[name+'_dS22_MPa']=float(v[np.argmax(abs(v))])
            rec['s01_vm_MPa']=float(vm(g[S]+diff[S]).max())
            c=g[C]+diff[C]
            ce=np.linalg.eigvalsh(c[:,[0,3,4,3,1,5,4,5,2]].reshape(-1,3,3))
            rec['c31_Smax_MPa']=float(ce.max());rec['c31_Smin_MPa']=float(ce.min())
            rec['pt_dS11_max_MPa']=float(diff[T][:,0].max())
            rec['pt_dS11_min_MPa']=float(diff[T][:,0].min())
            rec['pt_force_MN']=float((g[T][:,0]+diff[T][:,0]).sum()*.00112)
            section.append((time_s,diff[C],diff[S],diff[T][:,:1]))
            rows.append(rec);probed.append(diff[F][probes])
        for ki,mark in enumerate(('t','C','S','T')):
            pack[key+'_'+mark]=np.asarray([r[ki] for r in section])
        save(out/(key+'_frames.csv'),rows)
        np.savez_compressed(str(out/(key+'_points.npz')),top=np.asarray(top),probes=probes,ds=np.stack(probed))
        print('step',key,len(rows),max(rows,key=lambda x:x['plate_MPa'])['plate_MPa'],flush=True)
        np.savez_compressed(str(out/'section_fields.npz'),**pack)
    if inherited is not None:inherited.close()
    db.close()
if __name__=='__main__':
    report(P(sys.argv[1]).resolve(),P(sys.argv[2]).resolve(),'--check' in sys.argv,'--initial' in sys.argv)
