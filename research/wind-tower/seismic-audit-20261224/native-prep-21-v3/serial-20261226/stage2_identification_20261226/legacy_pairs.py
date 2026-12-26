"""Offline FE21 and I7R paired re-analysis. Run python -B legacy_pairs.py from this folder, or pass WT52 root as argv[1]."""
from pathlib import Path as P
import sys, json, io, re, hashlib
import numpy as np
import pandas as pd
w=P(sys.argv[1] if len(sys.argv)>1 else '../../..').resolve()
f=w/'FE21';q=w/'I7R6'
ch={}; meta={}; initial=[]; pair=[]; checks=[]
def read(p):
    b=p.read_bytes()
    ch[p.relative_to(w).as_posix()]=hashlib.sha256(b).hexdigest()
    return b
def sha(p):
    k=p.relative_to(w).as_posix()
    if k not in ch:read(p)
    return ch[k]
def save(key,data):pd.DataFrame(data).to_csv('legacy_'+key+'.csv',index=False,encoding='utf-8-sig',float_format='%.11g')
def amp(b,k):
    return np.loadtxt(io.BytesIO(b.split(b'*Amplitude, name='+k.encode()+b', time=STEP TIME\n')[1].split(b'*')[0]),delimiter=',')
def near(a,b,eps=1e-6):
    assert a.shape==b.shape and np.isfinite(a).all() and np.isfinite(b).all()
    diff=np.max(np.abs(a-b)); assert diff<eps,(diff,eps)
    return diff
def geom(p):
    x=p.split(b'*Part, name=FLANGE_SOLID\n*Node\n')[1]
    a=np.loadtxt(io.BytesIO(x.split(b'*Element')[0]),delimiter=',')
    assert np.array_equal(a[:,0],np.arange(1,10369))
    n=a[:,1:]
    c=np.loadtxt(io.BytesIO(x.split(b'*Element, type=C3D8I\n')[1].split(b'*Elset')[0]),delimiter=',',dtype=int)[:,1:]-1
    assert c.shape==(6912,8)
    signs=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
    z=1+signs[:,None,:]*signs[None,:,:]/np.sqrt(3)
    d=np.stack([signs[None,:,k]*np.prod(np.delete(z,k,axis=2),axis=2)/8 for k in range(3)],axis=2)
    dv=np.linalg.det(np.einsum('iak,eac->eikc',d,n[c])); assert np.min(dv)>0
    t=np.loadtxt(io.BytesIO(p.split(b'*Part, name=PT_36X15P2\n*Node\n')[1].split(b'*Element')[0]),delimiter=',')[:,1:]
    return n,t,dv.sum()
prefix={}; ground={}; tasks={'A':['E07','W09','W19','C09','C19'],'B':['W15','C15','W24','C24'],'R':['C11']}
for k in tasks:
    cont=[]; loads=[]
    for ext in ['', '120']:
        d=f/(k+ext)
        m=json.loads(read(d/'model.json'))
        ct=read(d/'cont.inp')
        assert b'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in read(d/'cont.sta')
        assert re.search(rb'^\s*0  ERROR MESSAGES\s*$',read(d/'cont.msg'),re.M)
        assert b'*Restart, read, step=2' in ct
        for cid in tasks[k]:
            step=ct.split(b'*Step, name='+cid.encode()+b',')[1].split(b'*End Step')[0]
            assert b'*Modal Dynamic, CONTINUE=NO' in step
        if k=='R':
            assert m['sha256'].lower()==sha(d/'cont.inp') and m['standalone_parent_sha256'].lower()==sha(f/('A'+ext)/'run.inp')
            assert m['source_files']['run.res'].lower()==sha(f/('A'+ext)/'run.res')
            cont.append([ct.split(b'*Step,')[0],ct.split(b'*Step, name=C11')[1]])
        else:
            cont.append(ct)
            p=read(d/'run.inp')
            assert m['sha256'].lower()==sha(d/'run.inp')
            a,b=p.split(b'*Amplitude',1)
            loads.append(hashlib.sha256(b).hexdigest())
            if k=='A':
                prefix[ext]=a
                for h in ('X','Z'):
                    u=amp(p,'PE_'+h);c=amp(p,'CE_'+h)
                    assert len(u)==49800 and len(c)==49802
                    near(u,c[2:]-[30,0])
                    ground[h]=u
                n,t,v=geom(a)
                ini=json.loads(read(d/'post'/'initial.json'))
                initial.append(dict(model='IR120' if ext else 'A100',volume_m3=v,mass_kg=v*7850,fy_MPa=float(a.splitlines()[61132].split(b',')[0])/1e6,
                                    PT_MN=ini['PT_MN'],PEEQ=ini['PEEQ'],site=ini['PEEQ_site'],VM_MPa=ini['gravity_MPa'],f1_Hz=ini['modes_Hz'][0]))
                if not ext:n0=n;t0=t
                else:
                    near(n[:,[0,2]],n0[:,[0,2]]);near(t[:,[0,2]],t0[:,[0,2]])
                    dy=n[:,1]-n0[:,1]; dy_t=t[:,1]-t0[:,1]
                    assert (np.abs(dy)>1e-7).sum()==6480 and np.isclose(dy_t,.02).sum()==36 and np.isclose(dy_t,0).sum()==36
                    top=dy[-2592:]; assert np.isclose(top,.02).sum()==1728 and np.isclose(top,0).sum()==432
                    diff=[i for i,(r,s) in enumerate(zip(prefix[''].splitlines(),a.splitlines())) if r!=s]
                    assert len(diff)==6519 and diff[6480]==53513 and diff[-2:]==[61125,61132]
            else:
                assert a==prefix[ext] and sha(d/'run.res')==sha(f/('A'+ext)/'run.res')
                for h in ('X','Z'):near(amp(p,'CE_'+h)[2:]-[30,0],ground[h])
            del p,b
        meta[d.name]=m
    assert cont[0]==cont[1] and (not loads or loads[0]==loads[1])
    print('audited',k)
save('initial',initial)
def vm(s):
    a,b,c,x,y,z=np.moveaxis(s,-1,0)
    return np.sqrt(.5*((a-b)**2+(b-c)**2+(c-a)**2)+3*(x*x+y*y+z*z))
def extract(k,ext,cid):
    d=f/(k+ext)/'post'
    with np.load(io.BytesIO(read(d/'section_fields.npz'))) as z:
        t=z[cid+'_t'].astype(float)
        C,S,T=[z['g_'+i].astype(float)+z[cid+'_'+i] for i in 'CST']
    a=pd.read_csv(io.BytesIO(read(d/(cid+'_frames.csv'))))
    near(t,a.t_s.to_numpy())
    start=0 if cid=='E07' else 30
    mask=t>=start
    assert mask.sum()==250 and abs(t[-1]-start-248.995)<1e-5
    assert C.shape[1:]==(384,6) and S.shape[1:]==(768,6) and T.shape[1:]==(36,1)
    e=np.linalg.eigvalsh(C[...,[0,3,4,3,1,5,4,5,2]].reshape(len(t),384,3,3))
    rec={'s01_vm_MPa':vm(S).max(1),'c31_Smax_MPa':e[...,2].max(1),'c31_Smin_MPa':e[...,0].min(1),'pt_force_MN':T.sum((1,2))*.00112}
    err={i:near(r,a[i].to_numpy(),.001) for i,r in rec.items()}
    checks.append(dict(job=k+ext,case=cid,n_frames=len(t),**err))
    rec.update(plate_MPa=a.plate_MPa.to_numpy(),outer_MPa=a.outer_MPa.to_numpy(),pt_S11max_MPa=T.max((1,2)),pt_S11min_MPa=T.min((1,2)))
    data={}
    for i,r in rec.items():
        sites=a[i.split('_')[0]+'_site'].to_numpy() if i in ['plate_MPa','outer_MPa'] else np.full(len(t),'')
        data[i]=t[mask],r[mask],sites[mask]
    with np.load(io.BytesIO(read(d/(cid+'_reference.npz')))) as z:
        tr=z['t'].astype(float);rel=z['rel'].astype(float)
    near(tr,np.arange(len(tr))*.005,2e-5)
    m=tr>=start
    assert m.sum()==49800
    acc=rel[m,2:4].copy()
    if cid[0]!='W':acc+=np.column_stack([ground[h][:,1] for h in 'XZ'])
    for i,v in [('Urel_m',rel[m,:2]),('Aabs_mps2',acc)]:data[i]=tr[m],np.linalg.norm(v,axis=1),np.full(m.sum(),'')
    return data
for k,cases in tasks.items():
    for cid in cases:
        left,right=[extract(k,x,cid) for x in ['','120']]
        for metric,(t,l,sl) in left.items():
            tr,r,sr=right[metric]
            near(t,tr)
            assert np.isfinite(l).all() and np.isfinite(r).all()
            fn=np.argmin if metric in ('c31_Smin_MPa','pt_S11min_MPa') else np.argmax
            i=fn(l);j=fn(r)
            pair.append(dict(source=k,case=cid,metric=metric,samples=len(t),A100=l[i],IR120=r[j],delta_pct=100*(abs(r[j]/l[i])-1),
                        t_A_s=t[i],IR_at_tA=r[i],t_IR_s=t[j],A_at_tIR=l[j],A_site=sl[i],IR_site=sr[j],IR_site_at_tA=sr[i],A_site_at_tIR=sl[j]))
        print('paired',cid)
save('paired',pair);save('recheck',checks)

# Directly compare each saved integration point at paired times, isolating the difference of initial states.
spots=[];sig=[];cross=[];square=[]
for k,cases in tasks.items():
    for cid in cases:
        start=0 if cid=='E07' else 30
        for ext in ('','120'):
            d=f/(k+ext)/'post'
            with np.load(io.BytesIO(read(d/(cid+'_hist.npz')))) as z:
                ip=z['ip_index'].astype(int); t=z['t']; s0=z['s0'].astype(float); ds=z['ds'].astype(float)
            with np.load(io.BytesIO(read(d/(cid+'_points.npz')))) as z:
                near(z['probes'],ip)
                near(z['ds'],ds[:,np.r_[np.arange(0,len(t)-1,20),len(t)-1]].transpose(1,0,2),.0005)
            with np.load(io.BytesIO(read(d/'gravity.npz'))) as z:
                near(s0,z['FLANGE_SOLID-1'][ip],.0005)
                xyz=z['xyz'][ip]; r=np.hypot(xyz[:,0],xyz[:,2])
            mask=t>=start
            assert mask.sum()==4981 and len(ip)==48
            total=vm(s0[:,None,:]+ds[:,mask]); inc=vm(ds[:,mask]); base=vm(s0)
            if not ext:
                tt=t[mask];xx=xyz;ii=ip;L=total;DL=inc;BL=base;dsL=ds[:,mask];sL=s0
            else:
                near(ii,ip);near(tt,t[mask]);near(xyz[:,[0,2]],xx[:,[0,2]])
                for n,index in enumerate(ip):
                    i=np.argmax(L[n]); j=np.argmax(total[n])
                    spots.append(dict(case=cid,el=index//8+1,ip=index%8+1,r_m=r[n],A_y_m=xx[n,1],IR_y_m=xyz[n,1],
                        A0_MPa=BL[n],IR0_MPa=base[n],Amax_MPa=L[n,i],IRmax_MPa=total[n,j],delta_pct=(total[n,j]/L[n,i]-1)*100,
                        A_t_s=tt[i],IR_at_A_MPa=total[n,i],IR_t_s=tt[j],A_at_IR_MPa=L[n,j],Ainc_VM_MPa=DL[n].max(),IRinc_VM_MPa=inc[n].max()))
                for zone,m in [('all48',r>0),('outer16',r>2.35)]:
                    assert m.sum()==(48 if zone=='all48' else 16)
                    def peak(arr):
                        a,b=np.unravel_index(np.argmax(arr[m]),arr[m].shape)
                        return np.where(m)[0][a],b
                    a,i=peak(L);b,j=peak(total)
                    if zone=='outer16':
                        assert a==b and i==j
                        def bilinear(x,y):
                            return 1.5*(np.dot(x[:3],y[:3])+2*np.dot(x[3:],y[3:]))-.5*x[:3].sum()*y[:3].sum()
                        al=dsL[a,i];ar=ds[:,mask][a,i]
                        base2=base[a]**2-BL[a]**2; inc2=inc[a,i]**2-DL[a,i]**2
                        mix2=2*(bilinear(s0[a],ar)-bilinear(sL[a],al))
                        result=total[a,i]**2-L[a,i]**2
                        assert abs(base2+inc2+mix2-result)<1e-6
                        square.append(dict(case=cid,el=ip[a]//8+1,ip=ip[a]%8+1,t_s=tt[i],r_m=r[a],A0=BL[a],IR0=base[a],
                            Ainc=DL[a,i],IRinc=inc[a,i],A_total=L[a,i],IR_total=total[a,i],base_diff_MPa2=base2,
                            inc_diff_MPa2=inc2,mixed_diff_MPa2=mix2,sum_diff_MPa2=result,
                            **{label+'_'+name:v for label,x in [('A0',sL[a]),('IR0',s0[a]),('Ad',al),('IRd',ar)]
                               for name,v in zip(['S11','S22','S33','S12','S13','S23'],x)}))
                    sig.append(dict(case=cid,zone=zone,Amax_MPa=L[a,i],IRmax_MPa=total[b,j],delta_pct=(total[b,j]/L[a,i]-1)*100,
                        A_site=f'{ip[a]//8+1}/IP{ip[a]%8+1}',IR_site=f'{ip[b]//8+1}/IP{ip[b]%8+1}',A_t_s=tt[i],IR_same_ip_at_A_MPa=total[a,i],
                        IR_t_s=tt[j],A_same_ip_at_IR_MPa=L[b,j],A0max_MPa=BL[m].max(),IR0max_MPa=base[m].max(),
                        Ainc_VM_max_MPa=DL[m].max(),IRinc_VM_max_MPa=inc[m].max(),delta_inc_pct=(inc[m].max()/DL[m].max()-1)*100))
save('square',square);save('points',spots);save('zones',sig)
v=pd.read_csv(io.BytesIO(read(q/'verified.csv')))
assert len(v)==14 and v.record.nunique()==7
old=[]
for record,g in v.groupby('record'):
    g=g.set_index('model');assert sorted(g.index)==['A100','IR120']
    for model,ext in [('A100',''),('IR120','120')]:
        path={'A100':w/'A100_OneClick/A100_I7R.inp','IR120':w/'IR120_TCU068/IR120_I7R.inp'}[model] if record=='TCU068' else q/(record+'_'+model)/'run.inp'
        b=read(path)
        assert sha(path)==g.loc[model,'deck_sha256'].lower()
        assert b'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in read(path.with_suffix('.sta'))
        a,rest=b.split(b'*Amplitude',1);assert a==prefix[ext]
        if not ext:orig=rest
        else:assert orig==rest
        if record=='EQ07':
            for h in ('X','Z'):
                raw=amp(b,'EQ07_'+h);near(ground[h][:,0],raw[:,0])
                u,x=ground[h][:,1],raw[:,1]; ratio=u@x/(x@x);diff=near(u,x*ratio,1e-10)
                cross.append(dict(model=model,component=h,n=len(x),scale_FE21_over_I7R=ratio,fit_max_err_mps2=diff,FE21_peak_abs_mps2=abs(u).max(),I7R_peak_abs_mps2=abs(x).max()))
        assert np.isclose(g.loc[model,'stress_over_yield'],g.loc[model,'flange_MPa']/(295 if ext else 315))
    for var in ['U_m','A_mps2','flange_MPa','outer_MPa','stress_over_yield']:
        a,r=g.loc['A100',var],g.loc['IR120',var]
        row=dict(record=record,metric=var,A100=a,IR120=r,delta_pct=100*(r/a-1))
        if var=='flange_MPa':
            for m in g.index:
                row[m+'_t_s']=g.loc[m,'flange_s'];row[m+'_site']=f"{int(g.loc[m,'element'])}/IP{int(g.loc[m,'ip'])}"
        old.append(row)
save('I7R',old);save('EQ07_scale',cross)
save('hashes',[dict(path=k,sha256=x) for k,x in sorted(ch.items())])
print('complete',len(pair),len(spots),len(old),len(ch))
