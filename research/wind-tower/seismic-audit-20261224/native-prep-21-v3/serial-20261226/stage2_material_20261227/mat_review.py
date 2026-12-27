"""Independent numerical checks for the material comparison; no new solver job."""
from pathlib import Path as P
import json,numpy as np,pandas as pd,hashlib,re,sys
old=P('../operating_20261226')
sys.path.insert(0,str(old.resolve()))
from read_operating import vm,fsha
meta=json.loads(P('mat_evidence.json').read_text())
assert __debug__ and P.cwd().drive.upper()=='D:'
assert all(fsha(x)==sig for x,sig in meta['hashes'].items())
assert len(meta['warning_headers_normalized'])==14 and meta['analysis_warnings']==meta['errors']==0
assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in P('run.sta').read_text() and 'Abaqus JOB run COMPLETED' in P('solve.log').read_text()
assert all('THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in x.read_text() for x in [old/'run.sta'])
fold=list(meta['frames_by_step'])
assert fold==['E_D05','W_114','WE_114_D05']
r={}
ab=['A100','N100']
rows=[];xfer=[];natives=[];times=[]
d=np.load('initial.npz')
b=np.load('../mesh_20261226/L3/initial.npz')
h=pd.read_csv('mat_peaks.csv')
def check_vector(job,src,s,label,unit):
 D,W,C=src;off=len(W)-len(D)
 assert off>=0 and C.shape==W.shape and C[off:].shape==D.shape
 pre=float(np.max(abs(C[:off]-W[:off])))
 res=C[off:].astype(float)-W[off:].astype(float)-D.astype(float)
 g=np.max(abs(C));assert g>0
 rows.append(dict(model=job,series=label,unit=unit,n=res.size,pre_abs=pre,simultaneous_max_abs=np.max(abs(res)),relative_to_peak=np.max(abs(res))/g))
for k,model in enumerate(ab):
 fields=[];timelines=[];subset=[];ref=[]
 ini=[b,d][k]
 for step in fold:
  c=old/step; orig=np.load(c/'extra.npz')
  num=0 if step=='E_D05' else 30
  z=np.load(step+'.npz')
  if model=='A100':
   hist=orig['history_raw_Pa'];RNA=pd.read_csv(c/'RNA_reference.csv')[['U1_rel_m','U3_rel_m','A1_rel','A3_rel']].values
   x=np.load(c/'FLANGE_SOLID_dS.npy',mmap_mode='r')[::5]
  else:
   names=z['names'].tolist();hist=z['hist'][[names.index(key) for key in orig['history_region']]];RNA=z['RNA']
   x=np.load(step+'_dS.npy',mmap_mode='r')
  assert len(x)==meta['frames_by_step'][step]
  fields.append(x);timelines.append(RNA);subset.append(hist.transpose(1,0,2))
  ids=np.array([list(map(int,re.search(r'\.(\d+) Int Point (\d+)',x).groups())) for x in orig['history_region']])-1
  if not ref:ref=ids.tolist()
  assert np.array_equal(ref,ids)
  e,ip=ids.T
  g=ini['Gravity_FLANGE_SOLID'][e,ip].astype(float)/1e6
  dv=hist[:,num*20:].astype(float)/1e6
  vs=vm(g[:,None]+dv)
  mask=np.load('../NEW21_I8R_R05_A100/geometry/geometry.npz')['FLANGE_IP_RADIUS'][e,ip]<2.35
  for side,m in [('inner',mask),('outer',~mask)]:
   ii,it=np.unravel_index(np.argmax(np.where(m[:,None],vs,-1)),vs.shape)
   site=str(e[ii]+1)+'/IP'+str(ip[ii]+1)
   rec=h[(h.step==step)&(h.metric=='hist48_'+side+'_MPa')].iloc[0]
   assert abs(rec[model]-vs[ii,it])<1e-5 and site==rec['site_'+model[0]]
   fy=(315.,360.)[k];v=vs[ii,it]
   natives.append(dict(step=step,model=model,zone=side,n_IP=int(m.sum()),point=site,t_s=num+it*.05,init_MPa=vm(g[ii]),increment_MPa=vm(dv[ii,it]),total_MPa=v,fy_MPa=fy,ratio=v/fy,above_model_fy_samples=int(((vs>fy)&m[:,None]).sum())))
 check_vector(model,subset,0,'common48','Pa')
 for i,label in enumerate(('U1','U3','A1','A3')):check_vector(model,[t[:,i] for t in timelines],0,label,'m' if i<2 else 'm/s2')
 # Thinned native 1.25 s fields use 24 frames of wind before the earthquake.
 # Identical end frames 104.995 and 134.995 are included. Stream to limit RAM.
 pre=mx=scale=0
 for i in range(len(fields[2])):
  x=fields[2][i].astype(float);y=fields[1][i].astype(float);gap=x-y
  if i<24:pre=max(pre,np.max(abs(gap)))
  else:mx=max(mx,np.max(abs(gap-fields[0][i-24])))
  scale=max(scale,np.max(abs(x)))
 rows.append(dict(model=model,series='all_plate',unit='Pa',n=fields[0].size,pre_abs=pre,simultaneous_max_abs=mx,relative_to_peak=mx/scale))
 for side in ['inner','outer']:
  # Compare the same zone and IP coverage for single actions and combination.
  mm=mask if side=='inner' else ~mask
  v=[]
  for j,t in enumerate(subset):
   t0=t[0 if j==0 else 600:].astype(float)/1e6
   v.append(vm(t0+g))
  for selector in (0,1,2):
   u,i=np.unravel_index(np.argmax(np.where(mm[None,:],v[selector],-1)),v[selector].shape)
   xfer.append(dict(model=model,zone=side,selected_by=fold[selector],point=str(e[i]+1)+'/IP'+str(ip[i]+1),t_rel_s=min(u*.05,104.995),t_WE_s=30+min(u*.05,104.995),E_MPa=v[0][u,i],W_MPa=v[1][u,i],WE_MPa=v[2][u,i],delta_WE_W_MPa=v[2][u,i]-v[1][u,i]))
for name,ls in [('ratios',natives),('alignment',rows),('coincident',xfer)]:
 pd.DataFrame(ls).to_csv('mat_'+name+'.csv',index=False,float_format='%.12g',lineterminator='\n')
result={'sha_verified':len(meta['hashes']),'stepIDs':fold,'max_relative_gap':float(max(q['relative_to_peak'] for q in rows)),'peak_identity_verified':len(natives),'n_ip_six_component_pairs':303*64*6}
print(result)
P('mat_audit.json').write_text(json.dumps(result,indent=2))
