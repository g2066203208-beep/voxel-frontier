"""Full signed series comparisons. For the critical times also keep matched native stresses."""
from pathlib import Path as P
import numpy as np,sys,os,re,pandas as pd
assert __debug__ and P.cwd().drive.upper()=='D:'
root=P.cwd();m=P('../mesh_20261226').resolve()
sys.path.insert(0,str(m));os.chdir(m)
from compare_mesh import Data,vm,principal_extrema,weighted,plate,ss,cc,pt
ref=Data(6);orig=Data(3);os.chdir(root)
src=P('../stage1_synthesis_20261226');base=src/'C48'
rows=[];parts=[cc,ss,pt];peeq=[];frames={};t=[237,240,242,373,374]
def cmp(job,k,u,v,unit):
 assert u.shape==v.shape and np.isfinite(u).all() and np.isfinite(v).all()
 scale=np.max(abs(u));diff=np.max(abs(u.astype(float)-v.astype(float)))
 rows.append(dict(job=job,series=k,unit=unit,n=u.size,ref_scale=scale,max_abs_diff=diff,relative_to_abs_max=diff/scale if scale else np.nan))
for job,folder,mesh in [('L3',m/'L3',orig),('L6',m/'L6',ref),('C96',P('C96'),ref),('P100',base,ref),('P99',P('P99'),ref),('P101',P('P101'),ref)]:
 with np.load(folder/'initial.npz') as h:
  g=h['Gravity_PEEQ_'+plate][...,0].astype(float)
  assert np.array_equal(mesh.h['plate_conn'],h['plate_conn']) and np.array_equal(mesh.h['plate_xyz'],h['plate_xyz'])
  q=h['PT_BALANCE_PEEQ_'+plate][...,0].astype(float)
  peeq.append(dict(model=job,peak=g.max(),mean=np.average(g,weights=mesh.w),Q99=weighted(g,mesh.w,.99),vol_gt_1e_6_pct=100*mesh.w[g>1e-6].sum()/mesh.w.sum(),Gravity_max_abs_change=np.max(abs(g-q)),peak_rad_m=mesh.r.flat[g.argmax()],peak_y_m=mesh.xyz.reshape(-1,3)[g.argmax(),1]))
  if job in ['P99','P101']:
   with np.load(base/'initial.npz') as h0:
    for key,unit in [('freq','Hz'),('hist','Pa')]:cmp(job,key,h0[key],h[key],unit)
    for j,k in enumerate(('U1','U3','A1','A3')):cmp(job,k,h0['response'][:,j],h['response'][:,j],'m' if j<2 else 'm/s2')
   with np.load(folder/'local.npz') as loc:
    cmp(job,'U158_ring',np.load(base/'critical.npz')['ring'],loc['ring'],'m')
    for part in parts:
     cmp(job,part,np.load(base/(part+'_dS.npy'),mmap_mode='r'),loc[part+'_dS'],'Pa')
  if job in ['P100','C96','P99','P101']:
   for part in parts:
    if job in ['P100','C96']:delta=np.load(folder/(part+'_dS.npy'),mmap_mode='r')[t]
    else:delta=np.load(folder/'local.npz')[part+'_dS'][t]
    frames[job+'_'+part+'_dS_Pa']=delta
    frames[job+'_'+part+'_Gravity_Pa']=h['Gravity_'+part]
pd.DataFrame(rows).to_csv('pt_trace.csv',index=False,lineterminator='\n',float_format='%.12g')
pd.DataFrame(peeq).to_csv('pt_mesh.csv',index=False,lineterminator='\n',float_format='%.12g')
np.savez_compressed('pt_common.npz',frame=np.array(t),t_s=np.array(t)*.25,**frames)
