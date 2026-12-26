# -*- coding: utf-8 -*-
"""Read-only Abaqus ODB extraction, all tower regions, ring motions and reference cuts.
Run with the installed Abaqus Python (2024+ Python 3), not external Python. No solver.
Native ODB is retained on D:. This script never deletes or modifies it.
The pure numerical functions can be tested with normal Python: --self-test.
"""
from __future__ import print_function
import os,sys,csv,json,hashlib,math
from pathlib import Path as P
import numpy as np

S_LABELS=('S11','S22','S33','S12','S13','S23')
E_LABELS=('E11','E22','E33','E12','E13','E23')

def fsha(p):
    h=hashlib.sha256()
    with P(p).open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
    return h.hexdigest()
def dump(p,x):P(p).write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
def writer(out,name,headers,files):
    f=(out/name).open('x',encoding='utf-8',newline='');files.append(f);w=csv.writer(f,lineterminator='\n');w.writerow(headers);return w

def vm(a):
    x,y,z,u,v,w=np.moveaxis(a,-1,0)
    return np.sqrt(.5*((x-y)**2+(y-z)**2+(x-z)**2)+3*(u*u+v*v+w*w))
def principal_extrema(a):
    # Analytic eigenvalues of symmetric tensor, avoiding per-IP Python loops.
    x,y,z,u,v,w=np.moveaxis(a,-1,0);q=(x+y+z)/3;X=x-q;Y=y-q;Z=z-q
    p=np.sqrt((X*X+Y*Y+Z*Z+2*(u*u+v*v+w*w))/6)
    good=p>1e-14;den=np.where(good,p**3,1.)
    det=(X*Y*Z+2*u*v*w-X*w*w-Y*v*v-Z*u*u)/den
    ang=np.arccos(np.clip(det/2,-1,1))/3
    return np.where(good,q+2*p*np.cos(ang),q),np.where(good,q+2*p*np.cos(ang+2*np.pi/3),q)
def fit_ring(xyz,u):
    X=xyz-xyz.mean(0);H=np.c_[np.ones(len(X)),X[:,0],X[:,2]]
    c=np.linalg.lstsq(H,u[:,1],rcond=None)[0];res=u[:,1]-H@c
    return u.mean(0),np.array([-c[2],c[1]]),float(np.sqrt(np.mean(res*res)))
def resultant(stress,area,r,pt_sigma,pt_dir_area,pt_r):
    # Global +Y cut normal, SI. Each solid element uses mean IP stress. PT is included only if crossing the cut.
    t=stress[:,[3,1,5]]*area[:,None]
    p=pt_sigma[:,None]*pt_dir_area
    fs=t.sum(0);ms=np.cross(r,t).sum(0);fp=p.sum(0);mp=np.cross(pt_r,p).sum(0)
    return np.r_[fs,ms,fp,mp,fs+fp,ms+mp]

def selftest():
    rng=np.random.RandomState(52);a=rng.normal(size=(1000,6));m=a[:,[0,3,4,3,1,5,4,5,2]].reshape(-1,3,3);ev=np.linalg.eigvalsh(m);s1,s3=principal_extrema(a)
    assert np.max(abs(s1-ev[:,-1]))<1e-10 and np.max(abs(s3-ev[:,0]))<1e-10
    h=np.arange(48)*2*np.pi/48;xyz=np.c_[2*np.cos(h),np.ones(48)*112,2*np.sin(h)];u=np.tile([1.,.2,.3],(48,1));u[:,1]+=.005*xyz[:,0]-.003*xyz[:,2];mean,rot,res=fit_ring(xyz,u)
    assert np.allclose(mean,[1,.2,.3]) and np.allclose(rot,[.003,.005]) and res<1e-12
    r=resultant(np.array([[0,10,0,2,0,3.]]),np.array([2.]),np.array([[1.,0,0]]),np.array([100.]),np.array([[0,.01,0]]),np.array([[0,0,1.]]))
    assert np.allclose(r[-6:],[4,21,6,-1,-6,20])
    print('Numerical self-test PASS: principal stresses, small-rotation fit, solid+PT signed force/moment')

def value_data(v):
    try:return v.data
    except Exception:return v.dataDouble

def read_field(frame,key,required,kind):
    """Collect the actual ODB values by instance; reject partial regions and duplicate keys."""
    from abaqusConstants import INTEGRATION_POINT,NODAL
    if key not in frame.fieldOutputs:raise RuntimeError('Missing field %s at %s'%(key,frame.frameValue))
    fo=frame.fieldOutputs[key];chunks={};pos=INTEGRATION_POINT if kind=='element' else NODAL
    try:
        for b in fo.bulkDataBlocks:
            if b.instance is None or b.instance.name.upper() not in required or b.position!=pos:continue
            inst=b.instance.name.upper();v=np.asarray(b.data,dtype=float)
            if v.ndim==1:v=v[:,None]
            ids=np.asarray(b.elementLabels if kind=='element' else b.nodeLabels,int)
            ip=np.asarray(b.integrationPoints,int) if kind=='element' else np.zeros(len(ids),int)
            assert len(v)==len(ids)==len(ip)
            chunks.setdefault(inst,[]).append((np.c_[ids,ip],v))
    except Exception:
        # Some native releases refuse bulk data for double-precision ODBs. Use field values instead.
        chunks={}
        for v in fo.values:
            if v.instance is None or v.instance.name.upper() not in required or v.position!=pos:continue
            k=v.instance.name.upper();ids=np.array([[v.elementLabel,v.integrationPoint] if kind=='element' else [v.nodeLabel,0]],int)
            chunks.setdefault(k,[]).append((ids,np.asarray(value_data(v),float).reshape(1,-1)))
    d={}
    for inst,cc in chunks.items():
        ids=np.concatenate([x[0] for x in cc]);v=np.concatenate([x[1] for x in cc]);ii=np.lexsort((ids[:,1],ids[:,0]));ids=ids[ii];v=v[ii]
        assert np.isfinite(v).all()
        if len(ids)>1 and np.any(np.all(ids[1:]==ids[:-1],axis=1)):raise RuntimeError('Duplicate %s IDs for %s'%(key,inst))
        d[inst]=(ids,v)
    if set(d)!=set(required):raise RuntimeError('%s region mismatch: missing %s'%(key,sorted(set(required)-set(d))))
    return d

def at_nodes(data,inst,ids):
    index,a=data[inst];j=np.searchsorted(index[:,0],ids);assert np.all(j<len(index)) and np.array_equal(index[j,0],ids)
    return a[j,:3]

def element_array(d,region,labels):
    inst=region['instance'];ids,v=d[inst];n=region['elements'];ip=region['ip_per_element']
    assert len(ids)==n*ip and np.array_equal(ids[:,0].reshape(n,ip)[:,0],labels)
    assert np.array_equal(ids[:,0],np.repeat(labels,ip)) and np.array_equal(ids[:,1],np.tile(np.arange(1,ip+1),n))
    values=v.reshape(n,ip,-1)
    if inst=='PT_36X15P2-1':
        assert values.shape[-1] in (1,3)
        return values[:,:,:1]
    return values

def hist_rna(st,out,ground,onset=0.):
    match=[(n,h.historyOutputs) for n,h in st.historyRegions.items() if all(k in h.historyOutputs for k in ('U1','U3','A1','A3'))]
    prefer=[m for m in match if m[0].upper()=='NODE ASSEMBLY.1'];match=prefer or match
    assert len(match)==1,('ambiguous RNA',len(match));name,h=match[0]
    data=[np.asarray(h[k].data,float) for k in ('U1','U3','A1','A3')];t=data[0][:,0]
    assert all(len(v)==len(t) and np.max(abs(v[:,0]-t))<1e-6 for v in data)
    ax=np.interp(t,ground[:,0],ground[:,1]);az=np.interp(t,ground[:,0],ground[:,2]);u1,u3,a1,a3=[v[:,1] for v in data]
    x=np.c_[t,u1,u3,a1,a3,ax,az,a1+ax,a3+az,np.hypot(u1,u3),np.hypot(a1+ax,a3+az)]
    np.savetxt(out/'RNA_reference.csv',x,delimiter=',',fmt='%.10g',header='t_s,U1_rel_m,U3_rel_m,A1_rel,A3_rel,ground_AX,ground_AZ,A1_abs,A3_abs,U_horizontal_m,A_horizontal_abs',comments='')
    event=t>=onset-1e-8;assert event.any()
    return dict(history_region=name,samples=len(t),last_s=float(t[-1]),U_peak_m=float(x[:,9].max()),A_peak_mps2=float(x[:,10].max()),U_peak_s=float(t[x[:,9].argmax()]),A_peak_s=float(t[x[:,10].argmax()]),event_onset_s=onset,event_U_peak_m=float(x[event,9].max()),event_A_peak_mps2=float(x[event,10].max()))

def extract(odb,jobdir,out,rec,ground):
    from odbAccess import openOdb
    jobdir=P(jobdir);out=P(out);assert fsha('run.inp')==rec['deck_sha256']
    geo=json.loads((jobdir/'geometry/geometry.json').read_text(encoding='utf8'));assert geo['model']==rec['model']
    with np.load(jobdir/'geometry/geometry.npz',allow_pickle=False) as p:g={k:p[k] for k in p.files}
    regs=geo['regions'];rparts=set(r['instance'] for r in regs.values());strain_parts=set(r['instance'] for p,r in regs.items() if p!='FLANGE_SOLID');ringinst=set(r['instance'] for r in geo['rings'].values());supports=set(r['instance'] for r in geo['supports'].values())
    assert np.isfinite(ground).all() and abs(ground[-1,0]-rec['duration_s'])<1e-6
    out.mkdir(parents=True,exist_ok=False);files=[];db=openOdb(path=str(odb),readOnly=True)
    try:
        gr=db.steps['Gravity'].frames[-1];st=db.steps[rec['step']];freq=[float(fr.frequency) for fr in db.steps['MODAL_30'].frames if getattr(fr,'mode',0)>0];assert len(freq)==30
        # Readback against actual instance coordinates, set labels and element types.
        for p,r in regs.items():
            inst=db.rootAssembly.instances[r['instance']];els=sorted(inst.elements,key=lambda e:e.label)
            assert len(els)==r['elements'] and all(e.type.upper()==r['type'] for e in els) and np.array_equal([e.label for e in els],g[p+'_elements'])
        for k,r in geo['rings'].items():
            inst=db.rootAssembly.instances[r['instance']];nodes={n.label:n.coordinates for n in inst.nodes};xyz=np.array([nodes[int(i)] for i in g[k+'_ids']]);assert np.max(abs(xyz-g[k+'_xyz']))<2e-5
        S0=read_field(gr,'S',rparts,'element');s0={p:element_array(S0,r,g[p+'_elements']) for p,r in regs.items()}
        for p,s in s0.items():assert s.shape[2]==(1 if p=='PT_36X15P2' else 6)
        RF0=read_field(gr,'RF',supports,'node')
        def reactions(rf):
            val=[]
            for j,rr in geo['supports'].items():
                k='SUP'+j;v=at_nodes(rf,rr['instance'],g[k+'_ids']);val.append(np.r_[v.sum(0),np.cross(g[k+'_xyz'],v).sum(0)])
            return np.array(val)
        r0=reactions(RF0);init=dict(modal_frequencies_Hz=freq,gravity_reactions_N_Nm=r0.tolist(),total_gravity_reactions_N_Nm=r0.sum(0).tolist(),initial_PT_force_MN=float(s0['PT_36X15P2'][:,:,0].sum()*.00112/1e6))
        dump(out/'initial.json',init)
        hr=hist_rna(st,out,ground,float(rec.get('event_onset_s',0.)));assert abs(hr['last_s']-rec['duration_s'])<1e-3
        # Cache numerical cut weights once; no repeated geometry parsing or full tensor duplication.
        cuts=[];pte=g['PT_36X15P2_elements']
        for c in geo['cuts']:
            k=c['key'];ee=g[c['part']+'_elements'];ix=np.searchsorted(ee,g[k+'_element_ids']);ip=np.searchsorted(pte,g[k+'_pt_ids']);assert np.array_equal(ee[ix],g[k+'_element_ids']) and np.array_equal(pte[ip],g[k+'_pt_ids'])
            cuts.append((c,ix,g[k+'_area'],g[k+'_r'],ip,g[k+'_pt_dir_area'],g[k+'_pt_r']))
        vecnames=['Fx_N','Fy_N','Fz_N','Mx_Nm','My_Nm','Mz_Nm'];result_header=[p+'_'+k for p in ('solid','PT','sum') for k in vecnames]
        W=writer(out,'section_resultants.csv',['frame','t_s','cut','part','height_m']+result_header+['delta_'+k for k in vecnames],files)
        R=writer(out,'ring_history.csv',['frame','t_s','ring','height_m','U1_rel_m','U2_rel_m','U3_rel_m','A1_abs','A2_abs','A3_abs','theta_X_rad','theta_Z_rad','fit_RMS_m'],files)
        J=writer(out,'joint_ring_differences.csv',['frame','t_s','pair','dU1_m','dU2_m','dU3_m','dtheta_X_rad','dtheta_Z_rad'],files)
        B=writer(out,'base_reactions.csv',['frame','t_s','support_group']+['total_'+k for k in vecnames]+['delta_'+k for k in vecnames],files)
        H=writer(out,'region_stress_frames.csv',['frame','t_s','region','VM_max_MPa','S1_max_MPa','S3_min_MPa','S22_max_MPa','S22_min_MPa','E22_increment_absmax'],files)
        PTH=writer(out,'PT_stress_frames.csv',['frame','t_s','min_total_MPa','max_total_MPa','max_increment_MPa','min_increment_MPa','sum_axial_force_MN'],files)
        peaks={};frames=0;last=None;rf_missing=[];strain_missing=[]
        def track(region,metric,a,mode,frame,time,labels=None,ip=None):
            flat=np.asarray(a).ravel();j=int(flat.argmax() if mode=='max' else flat.argmin());val=float(flat[j]);k=(region,metric)
            old=peaks.get(k)
            if old is None or (val>old[2] if mode=='max' else val<old[2]):
                peaks[k]=(region,metric,val,frame,time,int(labels[j]) if labels is not None else '',int(ip[j]) if ip is not None else '')
            return val
        pt_rows=[]
        def check_pt(frame):
            blocks=[b for b in frame.fieldOutputs['S'].bulkDataBlocks if b.instance and b.instance.name=='PT_36X15P2-1']
            assert len(blocks)==1 and blocks[0].componentLabels[0]=='S11'
        check_pt(gr)
        active=['FLANGE_SOLID','CSEG_31','CSEG_17','SSEG_01']
        cache={}
        nt=len(st.frames)
        assert nt==rec['frames']
        for p in active:
            np.save(out/(p+'_G.npy'),s0[p])
            cache[p]=np.lib.format.open_memmap(str(out/(p+'_dS.npy')),mode='w+',dtype='<f4',shape=(nt,)+s0[p].shape)
            cache[p+'u']=np.lib.format.open_memmap(str(out/(p+'_dU.npy')),mode='w+',dtype='<f4',shape=(nt,regs[p]['nodes'],3))
        for fi,fr in enumerate(st.frames):
            check_pt(fr)
            t=float(fr.frameValue);assert last is None or t>last;last=t;frames+=1
            d=read_field(fr,'S',rparts,'element');ds={p:element_array(d,r,g[p+'_elements']) for p,r in regs.items()};total={p:s0[p]+ds[p] for p in regs}
            assert abs(t-min(fi*.25,rec['duration_s']))<1e-5
            for p in active:cache[p][fi]=ds[p]
            if fi==0 and abs(t)<1e-7:assert max(float(abs(x).max()) for x in ds.values())<100.,'nonzero initial modal stress increment (Pa)'
            try:ed=read_field(fr,'E',strain_parts,'element')
            except Exception as e:ed={};strain_missing.append([fi,t,str(e)])
            for p in regs:
                labels=g[p+'_elements'];ip=regs[p]['ip_per_element'];s=total[p].reshape(-1,total[p].shape[-1])/1e6
                el=np.repeat(labels,ip);ii=np.tile(np.arange(1,ip+1),len(labels))
                if p=='PT_36X15P2':
                    ss=s[:,0];dd=ds[p][:,:,0].ravel()/1e6
                    pt_rows.append(dd.copy());PTH.writerow([fi,t,ss.min(),ss.max(),dd.max(),dd.min(),ss.sum()*.00112]);track(p,'S11_total_max_MPa',ss,'max',fi,t,el,ii);track(p,'S11_total_min_MPa',ss,'min',fi,t,el,ii);continue
                assert s.shape[1]==6
                v=vm(s);p1,p3=principal_extrema(s);e22=''
                if p!='FLANGE_SOLID' and ed:
                    e=element_array(ed,regs[p],labels);assert e.shape[-1]==6;e22=float(abs(e[:,:,1]).max())
                H.writerow([fi,t,p,track(p,'VM_max_MPa',v,'max',fi,t,el,ii),track(p,'S1_max_MPa',p1,'max',fi,t,el,ii),track(p,'S3_min_MPa',p3,'min',fi,t,el,ii),track(p,'S22_max_MPa',s[:,1],'max',fi,t,el,ii),track(p,'S22_min_MPa',s[:,1],'min',fi,t,el,ii),e22])
                if p=='FLANGE_SOLID':
                    rad=g['FLANGE_IP_RADIUS'].ravel();assert len(rad)==len(v)
                    for label,mask in [('FLANGE_R_LT_2P35',rad<2.35),('FLANGE_R_GE_2P35',rad>=2.35)]:
                        assert mask.any();track(label,'VM_max_MPa',v[mask],'max',fi,t,el[mask],ii[mask]);track(label,'S1_max_MPa',p1[mask],'max',fi,t,el[mask],ii[mask]);track(label,'S3_min_MPa',p3[mask],'min',fi,t,el[mask],ii[mask])
            stress={p:s.mean(1) for p,s in total.items()};delta={p:s.mean(1) for p,s in ds.items()}
            for c,ix,ar,xyz,ip,pa,pr in cuts:
                p=c['part'];tt=resultant(stress[p][ix],ar,xyz,stress['PT_36X15P2'][ip,0],pa,pr);dd=resultant(delta[p][ix],ar,xyz,delta['PT_36X15P2'][ip,0],pa,pr)
                W.writerow([fi,t,c['key'],p,c['height_m']]+tt.tolist()+dd[-6:].tolist())
            u=read_field(fr,'U',ringinst,'node');a=read_field(fr,'A',ringinst,'node');ag=np.array([np.interp(t,ground[:,0],ground[:,1]),0.,np.interp(t,ground[:,0],ground[:,2])]);rings={}
            for p in active:
                ids,uv=u[regs[p]['instance']]
                if not fi:np.save(out/(p+'_nodes.npy'),ids[:,0])
                cache[p+'u'][fi]=uv[:,:3]
            for k,r in geo['rings'].items():
                z=g[k+'_xyz'];ids=g[k+'_ids'];mean,rot,rr=fit_ring(z,at_nodes(u,r['instance'],ids));av=at_nodes(a,r['instance'],ids).mean(0)+ag
                R.writerow([fi,t,k,r['y_m']]+mean.tolist()+av.tolist()+rot.tolist()+[rr]);rings[k]=np.r_[mean,rot]
            for label,lo,hi in [('C31U_to_FL_L','R46_31_U','R46_32_L'),('FL_U_to_S01L','R46_32_U','R46_33_L')]:J.writerow([fi,t,label]+(rings[hi]-rings[lo]).tolist())
            try:
                rf=read_field(fr,'RF',supports,'node');rx=reactions(rf)
                for j in range(2):B.writerow([fi,t,j]+(r0[j]+rx[j]).tolist()+rx[j].tolist())
                B.writerow([fi,t,'ALL']+(r0+rx).sum(0).tolist()+rx.sum(0).tolist())
            except Exception as e:rf_missing.append([fi,t,str(e)])
            if fi%100==0:print('frame',fi,'time',t,flush=True)
        assert last is not None and abs(last-rec['duration_s'])<1e-3
        K=writer(out,'critical_stress_peaks.csv',['region','metric','value_MPa','frame','t_s','element','ip'],files)
        for k in sorted(peaks):K.writerow(peaks[k])
        summary=dict(status='EXTRACTED' if not rf_missing and not strain_missing else 'INCOMPLETE_NATIVE_OUTPUT',case_id=rec['case_id'],model=rec['model'],step=rec['step'],field_frames=frames,field_last_s=last,expected_field_interval_s=rec['field_interval_s'],ring_count=len(geo['rings']),region_count=len(regs),reference_cut_count=len(cuts),RNA=hr,missing_RF_frames=len(rf_missing),missing_strain_frames=len(strain_missing),missing_RF_examples=rf_missing[:5],missing_strain_examples=strain_missing[:5],initial=init,source_deck_sha256=rec['deck_sha256'],scope='Native perturbation stress plus gravity tensor once; peak over saved frames; reference section solid mean IP traction + crossing PT, not exact equilibrium. Ring differences across tied sampled regions are not crack/slip. No damage or collapse assertion. Keep original ODB for contour snapshots.')
        base_pt=s0['PT_36X15P2'][:,0,0]/1e6
        data=dict(element=pte,base_MPa=base_pt,increment_MPa=pt_rows,time_s=[fr.frameValue for fr in st.frames],total_kN=(np.array(pt_rows)+base_pt)*1.12)
        keys=["S11","S22","S33","S12","S13","S23"]
        names=[];h=[]
        for name in sorted(st.historyRegions.keys()):
            q=st.historyRegions[name].historyOutputs
            if not all(k in q for k in keys):continue
            a=np.array([q[k].data for k in keys])
            if not h: data["stress_time_s"]=a[0,:,0]
            assert np.all(a[:,:,0]==data["stress_time_s"]) and np.isfinite(a).all()
            names.append(name);h.append(a[:,:,1].T)
        print("stress histories",len(names),names[:2])
        data.update(history_region=names,components=keys,history_raw_Pa=h)
        assert not (out/"extra.npz").exists()
        np.savez_compressed(out/"extra.npz",**data)
        dump(out/'summary.json',summary);print(json.dumps(summary,indent=2))
        if rf_missing or strain_missing:raise RuntimeError('Required RF or E output missing; see summary.json. Do not count as complete extraction.')
    finally:
        for f in files:f.close()
        db.close()


if __name__=='__main__':
    import io
    assert __debug__ and P.cwd().drive.upper()=='D:'
    selftest()
    meta=json.loads(P('input_review.json').read_text())
    assert not P('run.lck').exists() and 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in P('run.sta').read_text()
    assert 'Abaqus JOB run COMPLETED' in P('solve.log').read_text(encoding='utf8',errors='ignore')
    assert meta['run_sha256']=='5b650a41fc013712024e51d50e030fb96a6232293e33d6ffcb366c7e9cabebf7'
    inc=P('../package/inputs/NEW21_I7D_D05.inc')
    assert fsha(inc)==meta['ground_sha256']
    x,z=[np.loadtxt(io.StringIO(a.split('\n',1)[1]),delimiter=',') for a in inc.read_text().split('*Amplitude')[1:]]
    assert np.array_equal(x[:,0],z[:,0])
    i=int(sys.argv[1]);assert 0<=i<3
    step=meta['steps'][i]
    end=meta['end_s'][i]
    nt=round(end/.005)+1
    t=np.arange(nt)*.005
    ground=np.zeros((nt,3))
    ground[:,0]=t
    if i!=1:ground[-len(x):,1:]=np.c_[x[:,1],z[:,1]]
    rec=dict(step=step,model='A100',case_id=step,duration_s=end,deck_sha256=meta['run_sha256'],field_interval_s=.25,frames=(nt-1+49)//50+1,event_onset_s=30. if i else 0.)
    extract('run.odb','../NEW21_I8R_R05_A100',step,rec,ground)
