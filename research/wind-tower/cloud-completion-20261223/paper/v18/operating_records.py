"""A100, matched 30-mode operating wind and I7D. Strict full-record windows; no padded or repeated wind."""
from pathlib import Path as P
import os,sys,json,hashlib
for k in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS']:os.environ[k]='1'
import numpy as np,pandas as pd
from factor_effects import write,components,quantities
home=P(__file__).resolve().parent;op=home.parent/'operating_20261226';old=home.parent/'stage1_20261226'
post=home.parents[2]/'FE21/A/post'
sys.path.insert(0,str(old))
os.chdir(old)
from levels_wave import Basis,Series,rows,pair,DT,K
from levels_analysis import vm
assert __debug__ and DT==.005
def digest(p):
 with p.open('rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()
sums={};rc=pd.read_csv(op/'reuse_checks.csv').set_index('check')
def src(p,name=None):
 k=name or p.name
 v=digest(p);sums[k]=v
 if k+'_SHA256' in rc.index:assert v==rc.loc[k+'_SHA256','value']
 return p
def load(h):
 m=rows(src(P('monitors.csv')));ix=h.plate
 assert [int(v['index']) for v in m]==list(range(119))
 g=[m[k] for k in ix]
 assert all(p['region']=='FLANGE_SOLID' and p['wind_shared']=='True' for p in g)
 target=np.array([(int(p['element'])-1)*8+int(p['ip'])-1 for p in g])
 names=np.array([p['element']+'/IP'+p['ip'] for p in g]);inner=np.array([float(p['r_m'])<2.35 for p in g])
 assert sum(inner)==32
 s0=h.base[ix];wind={};dt=DT
 with np.load(src(post/'gravity.npz','FE21_gravity.npz')) as q:
    assert np.max(abs(q['FLANGE_SOLID-1'][target]-s0))<1e-9
 for t in ['W09','W19']:
    with np.load(src(post/(t+'_reference.npz'))) as z:
        t1=z['t'].astype(float)
        assert abs(t1-dt*np.arange(55800)).max()<2.e-5
        w=z['rel'].T[:,6000:].astype(float)
    with np.load(src(post/(t+'_hist.npz'))) as z:
        pi=list(z['ip_index']);sel=[pi.index(i) for i in target]
        assert np.max(abs(z['s0'][sel]-s0))<1.e-9
        assert abs(z['t'].astype(float)-np.r_[np.arange(5580)/20,278.995]).max()<2.e-5
        ws=z['ds'][sel,600:-1,:].astype(float)
    assert ws.shape==(48,4980,6) and w.shape==(4,49800)
    wind[t]=w,ws
 z=dict(np.load(src(op/'history_exact.npz')))
 assert np.array_equal(target,(z['ids'][:,0]-1)*8+z['ids'][:,1]-1)
 assert np.max(abs(z['plate48'][0,0]-s0))<1.e-9
 assert np.max(abs(z['plate_t']-np.arange(2100)/20))<1.e-9 and np.max(abs(z['t']-np.arange(21000)*dt))<1.e-9
 wind['W11']=np.c_[z['U'][1],z['A_abs'][1]].T,z['plate48'][1].transpose(1,0,2)-s0[:,None,:]
 return names,inner,s0,wind,z
def main():
 for q in ['rna_X.npy','rna_Z.npy','stress_X.npy','stress_Z.npy','stress_R05.npz','pulse_history.json','levels_wave.py']:src(P(q))
 r=[v for v in rows(src(K/'input_manifest63.csv')) if v['scenario']=='I7D']
 assert len(r)==7 and len(set(x['source_record'].split('.')[0] for x in r))==7
 speeds={'W09':9.343881,'W11':11.4,'W19':19.20214}
 h=Basis();names,inner,s0,wind,b=load(h);events=[];masks=[];qc={}
 le=pd.read_csv(src(op/'reuse_summary.csv')).set_index(['wind','metric'])
 for a in r:
    rec=a['record_id'];g=pair(a);n=len(g)
    assert not g[0].any() and a['coordinate']=='X east; Z south; Y vertical not loaded'
    sums[a['case_id']]=a['input_sha256']
    q=Series(h,g);j=np.arange(0,n,10)
    sig=np.concatenate([q.stress(h.plate[i:i+4])[:,j,:] for i in range(0,48,4)])
    e=q.rna
    assert e.shape==(4,n) and sig.shape==(48,len(j),6)
    for tag,speed in speeds.items():
        w,x=wind[tag];ok=n<=w.shape[1] and len(j)<=x.shape[1]
        masks.append(dict(record=rec,wind=tag,speed_mps=speed,eq_end_s=(n-1)*DT,wind_after_start_s=(w.shape[1]-1)*DT,complete=ok))
        if not ok:continue
        w=w[:,:n];x=x[:,:len(j)]
        if rec=='D05' and tag=='W11':
           for k,arr in [('U',w[:2]+e[:2]),('A_abs',w[2:]+e[2:]),('plate48',(s0[:,None,:]+x+sig).reshape(48,-1))]:
               actual=b[k][2].T if k!='plate48' else b[k][2].transpose(1,0,2).reshape(48,-1)
               err=abs(actual-arr).max()
               qc[k+'_max_abs']=err;qc[k+'_relative_Linf']=err/abs(actual).max()
               assert qc[k+'_relative_Linf']<1.e-5
        def event(k,unit,series,ids,dt,vec=None):
           a0,a1,a2=series
           assert a0.shape==a1.shape==a2.shape
           i,tt=np.unravel_index(a2.argmax(),a2.shape)
           m1,m2,m3=a0.max(),a1.max(),a2.max()
           g=100*(m3/max(m1,m2)-1)
           # The angle applies to signed horizontal kinematics only.
           spec=dict(wind=tag,speed_mps=speed,record=rec,metric=k,unit=unit,n_time=a2.shape[1],end_s=(n-1)*DT,
              W=m1,E=m2,WE=m3,gain_pct=g,control='WE' if g>0 else ('W' if m1>=m2 else 'E'),t_W_s=np.unravel_index(a0.argmax(),a0.shape)[1]*dt,
              t_E_s=np.unravel_index(a1.argmax(),a1.shape)[1]*dt,t_WE_s=tt*dt,t_global_s=30+tt*dt,site=ids[i],W_at_WE=a0[i,tt],E_at_WE=a1[i,tt])
           if vec is not None:
              va,vb=vec[0][:,tt],vec[1][:,tt]
              assert abs(m3*m3-a0[i,tt]**2-a1[i,tt]**2-2*va@vb)<1.e-8
              scale=np.linalg.norm(va)*np.linalg.norm(vb)
              spec.update(W_X=va[0],W_Z=va[1],E_X=vb[0],E_Z=vb[1],twice_dot=2*va@vb,
                       theta_deg=np.rad2deg(np.arccos(np.clip(va@vb/scale,-1,1))) if scale>0 else '')
           if rec=='D05' and tag!='W11':
              v=le.loc[(tag,k)];err=max(abs(v[aa]-bb) for aa,bb in zip(['W','E','WE'],(m1,m2,m3)))
              assert err<1e-6;qc[tag+'_'+k]=err
           events.append(spec)
        for k,unit,idx in [('U_m','m',slice(0,2)),('A_abs_mps2','m/s2',slice(2,4))]:
            event(k,unit,[np.hypot(*v[idx])[None] for v in (w,e,w+e)],['RNA'],DT,(w[idx],e[idx]))
        tensors=[vm(s0[:,None,:]+d) for d in (x,sig,x+sig)]
        for k,mask in [('plate48',np.ones(48,dtype=bool)),('inner',inner),('outer',~inner)]:
            event(k+'_VM_MPa','MPa',[y[mask] for y in tensors],names[mask],.05)
 df=pd.DataFrame(events);m0=pd.DataFrame(masks)
 assert len(events)==18*5 and len(masks)==21 and len(qc)==16
 bad=m0[~m0.complete]
 assert set(bad.record)=={'D01','D03','D04'} and set(bad.wind)=={'W11'}
 keep=sorted(set(df.record)-set(bad.record))
 stats=[]
 for label,table in [('3winds4records',df[df.record.isin(keep)]),('2winds7records',df[df.wind!='W11'])]:
    for k,sub in table.groupby('metric'):
        y=sub.pivot(index='record',columns='wind',values='WE').to_numpy();assert np.isfinite(y).all()
        vs,vq,_,_=components(y);t=list(quantities(y))
        stats.append(dict(design=label,metric=k,n=y.size,EQ_main_pct=t[0][0],wind_main_pct=t[1][0],interaction_pct=100*vs[(0,1)]/vq,
              wind_rms_pct=t[1][-1],eq_rms_pct=t[0][-1],larger_n=sum(sub.gain_pct>0),gain_min=sub.gain_pct.min(),
              gain_median=sub.gain_pct.median(),gain_max=sub.gain_pct.max()))
 os.chdir(home)
 cols=['W_X','W_Z','E_X','E_Z','twice_dot','theta_deg']
 write('operating_peaks',df.drop(columns=cols));write('operating_pairs',df[df.metric.isin(['U_m','A_abs_mps2'])])
 write('operating_mask',masks);write('operating_factors',stats)
 P('operating_index.json').write_text(json.dumps(dict(source_hashes=sums,validation=qc,records3=keep,records2=sorted(set(df.record)),scope='30-mode signed replay. Whole I7D, original pairs, 30 s onset. All times relative to EQ onset except global.'),indent=2)+'\n')
 print(qc);print(pd.DataFrame(stats).round(2).to_string(index=False))
if __name__=='__main__':main()
