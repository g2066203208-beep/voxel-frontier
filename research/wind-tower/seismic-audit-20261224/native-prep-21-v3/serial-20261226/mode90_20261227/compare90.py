"""Compare A100 30 vs 90 modes on identical windows; compare 0.25 s vs 0.005 s inside 90 separately."""
from pathlib import Path as P
import numpy as np,pandas as pd,sys,json,re,hashlib,io
ref=P('../operating_20261226');st=P('../stage1_20261226');audit=P('../advisory_audit_20261227')
sys.path[:0]=[str(ref.resolve()),str(audit.resolve())]
from read_operating import principal_extrema,vm
from mode_review import read_modes,sha
assert __debug__ and P.cwd().drive.upper()=='D:'
r=json.loads(P('mode_review.json').read_text())
assert r['solve_complete'] and 'READ_OK_90' in P('extract90.log').read_text()
for n in ['run.dat','run.sta','run.msg','run.inp']:assert sha(n)==r['sha256'][n]
a=np.load('initial90.npz')
mass,e,m=read_modes('run.dat',90);m0,e0,v=read_modes(ref/'run.dat',30)
assert mass==m0 and np.max(abs(e[:30,2]-e0[:,2]))<1e-4
w=pd.read_csv(st/'monitors.csv'); w=w[w.wind_shared].set_index(['element','ip'])
ids=[tuple(map(int,x.split('.'))) for x in a['el_ip']]
radius=np.array([w.loc[k,'r_m'] for k in ids])
assert len(ids)==48
ring=list(a['rings']);high=list(a['high']);assert len(high)==3
cases=['E_D05','W_114','WE_114_D05'];rows=[];samples=[];checks=[];profiles=[];signals={}
def save(f,data):pd.DataFrame(data).to_csv(f+'.csv',float_format='%.11g',lineterminator='\n',index=False)
def qc(name,x,y,unit):
 assert x.shape==y.shape
 diff=abs(x-y).max();norm=diff/max(abs(x).max(),1.e-12)
 checks.append(dict(test=name,unit=unit,n=x.size,max_abs_error=diff,relative_Linf=norm))
 return diff
def levels(x):return np.hypot(x[...,0],x[...,1])
def compare(name,unit,x,y,time,sites=None,detail=False):
 assert x.shape==y.shape and len(time)==len(x) and np.isfinite(x).all() and np.isfinite(y).all(),(name,x.shape,y.shape)
 x=x.reshape(len(time),-1);y=y.reshape(len(time),-1)
 i,k=np.unravel_index(x.argmax(),x.shape);j,h=np.unravel_index(y.argmax(),y.shape)
 assert x[i,k]>0 and y[j,h]>0
 sites=[name] if sites is None else sites
 assert len(sites)==x.shape[1]
 row=dict(step=step,metric=name,unit=unit,locations=len(sites),t0_eq_s=time[0],end_eq_s=time[-1],peak30=x[i,k],peak90=y[j,h],pct_90_over_30=100*(y[j,h]/x[i,k]-1),t30_eq_s=time[i],t90_eq_s=time[j],site30=sites[k],site90=sites[h],at30_90=y[i,k],at90_30=x[j,h],relative_L2=np.linalg.norm(y-x)/np.linalg.norm(x))
 (profiles if detail else rows).append(row)
def sample_cmp(name,unit,y):
 assert len(y)==21000 and y.ndim==1
 i=y.argmax(); j=grid[y[grid].argmax()]
 samples.append(dict(step=step,metric=name,unit=unit,n_fine=len(y),peak_5ms=y[i],peak_250ms_plus_end=y[j],miss_pct=100*(1-y[j]/y[i]),t5_eq_s=i/200,t250_eq_s=j/200))
dt=.005;grid=np.r_[np.arange(0,21000,50),20999];tf=grid*dt;t=np.arange(21000)*dt;th=np.r_[np.arange(2100)/20,104.995]
ag=P('../package/inputs/NEW21_I7D_D05.inc')
assert sha(ag)==json.loads((ref/'input_review.json').read_text())['ground_sha256']
ground=np.stack([np.loadtxt(io.StringIO(raw.split('\n',1)[1]),delimiter=',')[:,1] for raw in ag.read_text().split('*Amplitude')[1:]],axis=1)
assert ground.shape==(21000,2)
s0=a['Gravity_FLANGE_SOLID']/1e6
fields={'CSEG_31':'C31','SSEG_01':'S01'}
g0={}
for p in [*fields,'FLANGE_SOLID']:
 base=np.load(ref/cases[0]/(p+'_G.npy'))
 if p=='FLANGE_SOLID':base=base[tuple((np.array(ids)-1).T)]
 g0[p]=base/1e6
 assert qc('gravity_'+p,base,a['Gravity_'+p],'Pa')<2
for step in cases:
 off=0 if step==cases[0] else 6000;o=off//50;tag=step.split('_')[0]
 path=ref/step;b=np.load(step+'.npz')
 aa=pd.read_csv(path/'RNA_reference.csv')
 assert np.max(abs(aa.t_s.to_numpy()[off:]-off*.005-t))<1.5e-5
 g=ground if tag!='W' else np.zeros_like(ground)
 assert qc(tag+'_float_odb_t_interpolation',g,aa[['ground_AX','ground_AZ']].to_numpy()[off:],'m/s2')<3e-4
 assert np.max(abs(b['t'][o:]-off/200-tf))<1.5e-5
 u=aa[['U1_rel_m','U3_rel_m']].to_numpy()[off:]
 acc=aa[['A1_rel','A3_rel']].to_numpy()[off:]+g
 y=b['RNA'][off:]
 signals[tag]=dict(RNA=b['RNA'],plate=b['plate48'].transpose(1,0,2).astype(float),RF=b['RF'],U=b['U'],A=b['A'])
 for k in high:signals[tag][k]=b[k]
 compare('RNA_U','m',levels(u),levels(y[:,:2]),t)
 compare('RNA_Aabs','m/s2',levels(acc),levels(y[:,2:]+g),t)
 sample_cmp('RNA_U','m',levels(y[:,:2]));sample_cmp('RNA_Aabs','m/s2',levels(y[:,2:]+g))
 z=pd.read_csv(path/'ring_history.csv');z=z[z.frame>=o].sort_values(['frame','ring'])
 assert np.array_equal(z.ring.to_numpy().reshape(len(tf),72)[0],a['rings'])
 for key,lab,unit,cols in [('U','U','m',['U1_rel_m','U3_rel_m']),('A','Aabs','m/s2',['A1_abs','A3_abs'])]:
  va=z[cols].to_numpy().reshape(len(tf),72,2)
  vb=b[key][o:][:,:,[0,2]].copy()
  if key=='A':vb+=g[grid,None,:]
  for j,rg in enumerate(ring):
   if max(abs(va[:,j]).max(),abs(vb[:,j]).max())<1.e-8:continue
   compare(rg+'_'+lab,unit,levels(va[:,j]),levels(vb[:,j]),tf,detail=True)
  compare('rings72_'+lab,unit,levels(va),levels(vb),tf,ring)
  for rg in high:
   j=ring.index(rg);v=b[rg][off:]
   fine=v[:,:2] if key=='U' else v[:,2:]+g
   assert qc(tag+'_'+rg+'_'+lab+'_field_history',vb[:,j],fine[grid],unit)<1.e-4
   compare(rg+'_'+lab,unit,levels(va[:,j]),levels(vb[:,j]),tf)
   sample_cmp(rg+'_'+lab,unit,levels(fine))
 base=pd.read_csv(path/'base_reactions.csv');base=base[base.support_group=='ALL']
 for j,k,unit in [(0,'F','MN'),(3,'M','MN m')]:
  v0=base[['delta_'+k+'x_N'+('m' if j else ''),'delta_'+k+'z_N'+('m' if j else '')]].to_numpy()[o:]
  compare('base_d'+k,unit,levels(v0)/1e6,levels(b['RF'][o:][:,[j,j+2]])/1e6,tf)
 extra=np.load(path/'extra.npz')
 assert np.array_equal(extra['element'],np.arange(1,37))
 pt0=extra['base_MPa'];pt1=a['Gravity_PT_36X15P2'].flatten()/1e6
 assert qc(tag+'_PT0',pt0,pt1,'MPa')<.001
 pt=extra['increment_MPa'][o:];pt9=b['PT_36X15P2_dS'][o:,:,0,0].astype(float)/1e6
 compare('PT_max','MPa',pt+pt0,pt9+pt1,tf,np.arange(1,37))
 compare('PT_max_abs_delta','MPa',abs(pt),abs(pt9),tf,np.arange(1,37))
 compare('PT_sum_max','MN',(pt+pt0).sum(1)*.00112,(pt9+pt1).sum(1)*.00112,tf)
 compare('PT_sum_delta_abs','MN',abs(pt.sum(1))*.00112,abs(pt9.sum(1))*.00112,tf)
 keys=[tuple(map(int,re.search(r'\.(\d+) Int Point (\d+)',s).groups())) for s in extra['history_region']]
 hs=extra['history_raw_Pa'][[keys.index(k) for k in ids],off//10:].transpose(1,0,2)/1e6
 hn=signals[tag]['plate'][off//10:]/1e6
 assert hs.shape==hn.shape==(len(th),48,6)
 for mask,region in [(radius<2.35,'inner'),(radius>=2.35,'outer')]:
  loc=a['el_ip'][mask]
  compare('plate_'+region+'_VM','MPa',vm((hs+g0['FLANGE_SOLID'])[:,mask]),vm((hn+s0)[:,mask]),th,loc)
  compare('plate_'+region+'_dVMtensor','MPa',vm(hs[:,mask]),vm(hn[:,mask]),th,loc)
 for p,abbr in fields.items():
  dv=np.load(path/(p+'_dS.npy'),mmap_mode='r')[o:].astype(float)/1e6
  dn=b[p+'_dS'][o:].astype(float)/1e6
  v=dv+g0[p];n=dn+a['Gravity_'+p]/1e6
  idsip=['%d.%d'%(i+1,j+1) for i in range(v.shape[1]) for j in range(v.shape[2])]
  compare(abbr+'_abs_S22','MPa',abs(v[...,1]),abs(n[...,1]),tf,idsip)
  if abbr=='C31':
   p1,p3=principal_extrema(v);q1,q3=principal_extrema(n)
   compare('C31_tension','MPa',p1,q1,tf,idsip)
   compare('C31_compression','MPa',-p3,-q3,tf,idsip)
  else:compare('S01_VM','MPa',vm(v),vm(n),tf,idsip)
 print(step,'loaded and compared',flush=True)
for name,off in [('RNA',6000),('plate',600),('U',120),('A',120),('RF',120)]+[(k,6000) for k in high]:
 x,y,z=[signals[k][name] for k in ['E','W','WE']]
 qc(name+'_pre',z[:off],y[:off],'SI')
 qc(name+'_during',z[off:],x+y[off:],'SI')
 assert max(q['relative_Linf'] for q in checks[-2:])<1e-4
save('compare90',rows);save('sample90',samples);save('checks90',checks);save('profile90',profiles)
save('mass90',[dict(mode=i+1,f_Hz=e[i,2],X_kg=m[i,0],Z_kg=m[i,2],cumulative_X_pct=100*m[:i+1,0].sum()/mass,cumulative_Z_pct=100*m[:i+1,2].sum()/mass) for i in range(90)])
print(pd.DataFrame(rows).pivot(index='metric',columns='step',values='pct_90_over_30').round(4).to_string())
print(pd.DataFrame(samples).pivot(index='metric',columns='step',values='miss_pct').round(4).to_string())
