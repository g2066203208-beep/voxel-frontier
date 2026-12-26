"""Read-only numerical compatibility checks and direct polarity benchmark; no hazard combinations implied."""
from stats7 import *
import re
W=P('../../../W98')
E=[P('../NEW21_I8R_R%02d_A100'%i) for i in range(1,8)]
wind=sorted(list((W/'screen').glob('U[45]0_*_A100')))
assert len(wind)==15
dt=.005
def C(d):
 b=(d/'run.inp').read_bytes();j=js(d/'job.json');s=js(d/'verified/summary.json')
 assert hashlib.sha256(b).hexdigest()==s['source_deck_sha256']==j['deck_sha256'] and s['status']=='EXTRACTED' and s['model']=='A100'
 part=b[:b.index(b'*Amplitude')]+b[b.index(b'*Step, name=PT_BALANCE'):b.index(b'*Step, name=',b.index(b'*Step, name=MODAL_30')+12)]
 assert b'*Modal Dynamic, CONTINUE=NO' in b and b'0.005,' in b[b.rindex(b'*Modal Dynamic'):][:90]
 return hashlib.sha256(part).hexdigest(),s,j,js(d/'verified/initial.json')
def read(d):
 r=pd.read_csv(d/'verified/RNA_reference.csv').to_numpy()
 assert np.max(abs(r[:,0]-np.arange(len(r))*dt))<4e-5 and np.isfinite(r).all() and np.max(abs(r[:,7:9]-r[:,3:5]-r[:,5:7]))<1e-5
 return r[:,[1,2,7,8]].T
def peak4(a):
 ret=[]
 for k in [0,2]:
  sq=a[k]**2+a[k+1]**2;j=int(sq.argmax());ret+=[np.sqrt(sq[j]),j*dt]
 return ret
def energy(d):
 ag=pd.read_csv(d/'base_motion.csv').to_numpy()[:,1:]
 la,vec=np.linalg.eigh(ag.T@ag)
 v=vec[:,-1];return np.degrees(np.arctan2(v[1],v[0]))%180,la[1]/la.sum()
def wsource(w,j):
 src=W/('17735906936' if w.name.startswith('U50') else '17734864929')
 p=src/'inputs'/(j['case_id']+'.npz')
 assert sha(p)==j['source_input_sha256']
 z=np.load(p);nn=z['names'];a=z['values']
 assert len(nn)==150 and nn[-6]=='R55_RNA_FX' and nn[-4]=='R55_RNA_FZ'
 assert all(k.endswith('_D1') for k in nn[:144:2]) and all(k.endswith('_D3') for k in nn[1:144:2])
 mapping=js(src/'core/mapping.json')
 assert all(int(mapping[k].split(',')[1])==3 and float(mapping[k].split(',')[2])>0 for k in nn[:144:2])
 assert all(int(mapping[k].split(',')[1])==1 and float(mapping[k].split(',')[2])<0 for k in nn[1:144:2])
 # Direction proxy only. Use mapped total wind load, not yaw or a claimed recorded geographic wind bearing.
 fx=a[-6]-a[1:144:2].sum(axis=0);fz=a[-4]+a[:144:2].sum(axis=0)
 return np.degrees(np.arctan2(fz.mean(),fx.mean()))%360,fx.mean(),fz.mean()
def mainpair():
 ref,_,_,st=C(E[0]);meta=[];direct=[];windpeaks=[]
 for d in E+wind:
  h,s,j,b=C(d)
  assert h==ref and np.allclose(st['modal_frequencies_Hz'],b['modal_frequencies_Hz'],rtol=0,atol=1e-7)
  assert abs(st['initial_PT_force_MN']-b['initial_PT_force_MN'])<1e-5 and np.max(abs(np.array(st['total_gravity_reactions_N_Nm'])-b['total_gravity_reactions_N_Nm']))<.1
  x=dict(case=d.name,common=h,inp=s['source_deck_sha256'],input_sha=j['source_input_sha256'],rna_sha=sha(d/'verified/RNA_reference.csv'))
  if d in E:
   x['energy_axis_deg'],x['major_fraction']=energy(d)
  else:
   angle,mx,mz=wsource(d,j);x.update(mean_force_axis_deg=angle,Fx_mean_N=mx,Fz_mean_N=mz)
   y=read(d);u,ut,a,at=peak4(y);windpeaks.append(dict(case=d.name,U_m=u,tu_s=ut,A_mps2=a,ta_s=at))
  meta.append(x)
 save(meta,'pairs22.csv');save(windpeaks,'wind15.csv')
 for d in E:
  y=read(d);e=peak4(y)
  for wd in wind:
   w=read(wd)
   for onset in [30,40,50]:
    i=int(onset/dt);q=w[:,i:i+y.shape[1]];v=peak4(q)
    for a,sign in [(0,1),(180,-1)]:
     u,ut,b,bt=peak4(q+sign*y)
     direct.append(dict(eq=d.name[10:13],wind=wd.name,angle_deg=a,onset_s=onset,window_s=(y.shape[1]-1)*dt,U_eq_m=e[0],A_eq_mps2=e[2],U_w_m=v[0],A_w_mps2=v[2],U_m=u,tU_after_s=ut,A_mps2=b,tA_after_s=bt))
 save(direct,'polarity.csv')
 print(ref,len(direct),len(meta))
if __name__=='__main__':mainpair()