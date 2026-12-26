"""Retain full tower response for control frames and separate base-state review."""
from pathlib import Path as P
import sys, json, csv, numpy as np
sys.path.insert(0,str(P.cwd()))
from read_operating import read_field,element_array,fsha,principal_extrema
from odbAccess import openOdb
assert __debug__ and P.cwd().drive.upper()=='D:' and not P('run.lck').exists()
info=json.loads(P('input_review.json').read_text())
assert fsha('run.inp')==info['run_sha256'] and not P('whole_frames.npz').exists()
p=P('../NEW21_I8R_R05_A100/geometry')
g=np.load(p/'geometry.npz')
reg=json.loads((p/'geometry.json').read_text())['regions']
names={r['instance'] for r in reg.values()}
db=openOdb('run.odb',readOnly=True)
res={};details=[];state={}
try:
 assert len(reg)==37
 for part,r in reg.items():
  obj=db.rootAssembly.instances[r['instance']]
  res[part+'_elements']=g[part+'_elements']
  res[part+'_node_ids']=np.array([n.label for n in obj.nodes],int)
  res[part+'_xyz_m']=np.array([n.coordinates for n in obj.nodes])
  res[part+'_connectivity']=np.array([e.connectivity for e in sorted(obj.elements,key=lambda e:e.label)],int)
 f0=db.steps['Gravity'].frames[-1]
 frames=[('G',f0)]
 for tag,step,off in zip(['E','W','WE'],info['steps'],[120,0,0]):
  st=db.steps[step]
  for ix in [237,240,242,374]:
   fr=st.frames[ix-off]
   assert abs(fr.frameValue-(ix-off)*.25)<1.e-6
   frames.append((tag+'_'+str(ix),fr))
 for label,f in frames:
  s=read_field(f,'S',names,'element');u=read_field(f,'U',names,'node')
  for part,r in reg.items():
   du=u[r['instance']]
   assert np.array_equal(du[0][:,0],res[part+'_node_ids'])
   A=element_array(s,r,g[part+'_elements'])
   res[part+'_'+label+'_S_Pa']=A.astype('f4')
   res[part+'_'+label+'_U_m']=du[1].astype('f4')
   if part not in ['CSEG_01','CSEG_04','CSEG_05'] or label!='G' and not label.endswith('_240'):continue
   state[part,label]=A[:,0,:]/1e6
  print(label,flush=True)
 for part in ['CSEG_01','CSEG_04','CSEG_05']:
  b,e,w,c=[state[part,k] for k in ['G','E_240','W_240','WE_240']]
  assert abs(c-e-w).max()<.00002
  s3=[principal_extrema(v)[1] for v in (b,b+e,b+w,b+c)]
  ii=s3[-1].argmin();el=int(res[part+'_elements'][ii])
  if part=='CSEG_01':assert el==307 and abs(s3[-1][ii]+32.3461372974)<.000001
  nr=res[part+'_node_ids'];con=res[part+'_connectivity'][ii]
  xyz=res[part+'_xyz_m'][np.searchsorted(nr,con)].mean(0)
  details.append([part,el,1,60.,xyz[1],np.hypot(xyz[0],xyz[2]),np.degrees(np.arctan2(xyz[2],xyz[0]))%360]+[a[ii] for a in s3])
finally:db.close()
with open('native_base.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow('part element ip global_s y_m r_m deg G_S3_MPa E_S3_MPa W_S3_MPa WE_S3_MPa'.split());w.writerows(details)
np.savez_compressed('whole_frames.npz',**res)
print('saved',len(res),flush=True)
