"""Re-evaluate scalar demands only after combining material stress tensors at identical sites and times."""
import numpy as np,pandas as pd,json,re,io
from pathlib import Path as P
from read_operating import vm,principal_extrema,fsha
assert __debug__
m=json.loads(P('input_review.json').read_text())
dirs=list(map(P,m['steps']))
v=pd.read_csv('native_events.csv')
assert fsha('run.inp')==m['run_sha256']
head=P('run.inp').read_bytes().split(b'*Amplitude',1)[0].decode('ascii')
part=head.split('*Part, name=CSEG_17\n*Node\n')[1].split('*Nset')[0]
node,el=part.split('*Element, type=C3D8R\n')
trans=np.fromstring(head.split('*Instance, name=CSEG_17-1, part=CSEG_17\n')[1].split('*End Instance')[0],sep=',')
assert trans.shape==(3,)
nodes={int(n[0]):n[1:] for n in np.loadtxt(io.StringIO(node),delimiter=',')}
con={int(e[0]):e[1:] for e in np.loadtxt(io.StringIO(el),delimiter=',',dtype=int)}
assert len(con)==384
j=np.load('../NEW21_I8R_R05_A100/joint_v1/joint.npz')
g=np.load('../NEW21_I8R_R05_A100/geometry/geometry.npz')
def loc(p,elem,ix,ip):
 if p=='CSEG_17':return np.mean([nodes[k] for k in con[elem]],0)+trans
 return j[p+'_ip_xyz_m'][ix,ip]
def scalar(key,S):
 if 'VM' in key:return float(vm(S))
 return float(principal_extrema(S)[int(key.endswith('P3'))])
out=[];tensor=[]
for r in v[(v.step=='WE')&v.element.notna()].itertuples():
 p=r.part;e=int(r.element);ip=int(r.ip)-1;k=np.searchsorted(g[p+'_elements'],e);assert g[p+'_elements'][k]==e
 ids=[r.frame-120,r.frame,r.frame]
 if p.startswith('PT'):
  z=[np.load(d/'extra.npz') for d in dirs];base=z[0]['base_MPa'][k]
  a,b,c=[x['increment_MPa'][i,k] for x,i in zip(z,ids)]
  values=[base,base+a,base+b,base+c]
  deg=j['PT_angle_deg'][k];radius=y=None
 else:
  x,y,z=loc(p,e,k,ip);deg=np.degrees(np.arctan2(z,x))%360;radius=np.hypot(x,z)
  base=np.load(dirs[0]/(p+'_G.npy'),mmap_mode='r')[k,ip]/1e6
  a,b,c=[np.load(d/(p+'_dS.npy'),mmap_mode='r')[i,k,ip].astype(float)/1e6 for d,i in zip(dirs,ids)]
  values=[scalar(r.key,val) for val in [base,base+a,base+b,base+c]]
  for name,vals in zip(['G','dE','dW','dWE'],[base,a,b,c]):
   tensor.append(dict(metric=r.key,state=name,global_s=r.global_s,element=e,ip=ip+1,**dict(zip('S11 S22 S33 S12 S13 S23'.split(),vals))))
 err=np.max(np.abs(c-a-b))
 assert err<.00002 and abs(values[-1]-r.value)<.000001
 out.append(dict(metric=r.key,global_s=r.global_s,part=p,element=e,ip=ip+1,r_m=radius,y_m=y,angle_deg=deg,G=values[0],E=values[1],W=values[2],WE=values[3],WE_minus_W=values[3]-values[2],component_resid_MPa=err))
q=pd.DataFrame(out)
q.to_csv('native_sites.csv',index=False,float_format='%.12g',lineterminator='\n')
pd.DataFrame(tensor).to_csv('native_tensors.csv',index=False,float_format='%.12g',lineterminator='\n')
print(q[['metric','global_s','y_m','angle_deg','G','E','W','WE','WE_minus_W']].round(4).to_string(index=False))
# Uniform frame comparison for all regions. Identify whether the joint contains the largest section extrema.
r=[]
for t,d,o in zip(['E','W','WE'],dirs,[0,120,120]):
 a=pd.read_csv(d/'region_stress_frames.csv')
 b=a[a.frame>=o]
 for p,df in b.groupby('region'):
  for metric,mode in [('VM_max_MPa','idxmax'),('S1_max_MPa','idxmax'),('S3_min_MPa','idxmin')]:
   row=df.loc[getattr(df[metric],mode)()]
   r.append(dict(step=t,region=p,metric=metric,value=row[metric],global_s=row.t_s+(30 if o==0 else 0)))
r=pd.DataFrame(r)
r.to_csv('native_regions.csv',index=False,float_format='%.11g',lineterminator='\n')
for pattern,metric in [('CSEG','S1_max_MPa'),('CSEG','S3_min_MPa'),('SSEG','VM_max_MPa')]:
 sub=r[(r.step=='WE')&(r.metric==metric)&r.region.str.startswith(pattern)]
 print(sub.loc[sub.value.abs().nlargest(3).index].round(3).to_string(index=False))
