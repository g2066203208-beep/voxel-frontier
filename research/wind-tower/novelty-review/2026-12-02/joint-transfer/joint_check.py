"""Run after extracting both joint native result files. Same arguments as study_local.py."""
from pathlib import Path
import runpy
s=runpy.run_path(str(Path(__file__).with_name('study_local.py')))
import numpy as np,pandas as pd
o=s['out'];q=s['q'];dt=s['dt'];J=np.load(o/'joint_modes.npz');B=J['B'];p0=J['p0'];weights=J['weights'];E=37000.
def pressures(Q,n,j):
 return np.maximum(0,p0.ravel()-E*(Q[:,:n]@B[:n,j].reshape(n,-1)))
def area(p):return ((p>0)*weights.ravel()).sum(axis=-1)
validation=[]
for i in range(2):
 d=np.load(o/f'joint_native_{i}.npz');t,ix=np.unique(d['time'],return_index=True)
 Q=np.column_stack([np.interp(t,np.arange(len(q['NTM']))*dt,v) for v in q['NTM'].T])
 truth=d['pressure'][ix].reshape(len(t),144);opening=d['opening'][ix].reshape(len(t),144)
 for j,h in enumerate([.91,1.82]):
  for method,m in [('direct_ODB_displacements',np.maximum(0,d['p0']-E*d['gradient'][ix,j]).reshape(len(t),144)),('modal_displacements',pressures(Q,30,j))]:
   for a,b,p,g in zip(t,truth,m,opening):
    validation.append(dict(odb=i,time=a,method=method,half_depth_m=h,true_area_fraction=area(b),model_area_fraction=area(p),native_max_opening_mm=1000*float(g.max()),native_Pmax_MPa=b.max(),model_Pmax_MPa=p.max(),mean_abs_pressure_error_MPa=np.sum(abs(b-p)*weights.ravel()),max_pressure_error_MPa=max(abs(b-p))))
pd.DataFrame(validation).to_csv(o/'joint_validation.csv',index=False)
rows=[]
for w in s['sc']['wind']:
 for e in s['sc']['quake']:
  Q=q[w][6000:6000+len(q[e])]+q[e]
  for n in (10,20,30):
   for j,h in enumerate([.91,1.82]):
    for window,end in [('own',len(Q)),('common',16000)]:
     lowest=1.;peak=-1;ta=tp=0;node=0
     for start in range(0,end,2000):
      p=pressures(Q[start:min(end,start+2000)],n,j)
      a=area(p);ii=int(np.argmin(a))
      if a[ii]<lowest:lowest=a[ii];ta=start+ii
      k,l=np.unravel_index(p.argmax(),p.shape)
      if p[k,l]>peak:peak=p[k,l];tp=start+k;node=int(J['labels'].ravel()[l])
     rows.append(dict(wind=w,eq=e,modes=n,half_depth_m=h,window=window,min_positive_pressure_fraction=lowest,min_t_after_s=ta*dt,peak_pressure_MPa=peak,peak_t_after_s=tp*dt,node=node))
pd.DataFrame(rows).to_csv(o/'joint_cases.csv',index=False)
