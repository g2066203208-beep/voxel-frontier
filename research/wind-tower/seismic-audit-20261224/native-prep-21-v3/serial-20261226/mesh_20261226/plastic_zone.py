"""Reference patches are the same physical volumes in both discretizations. No dynamics plasticity is inferred."""
from compare_mesh import Data,base,save,nn,plate
import numpy as np,re
from scipy.spatial import cKDTree
rows=[]
b=(base/'run.inp').read_bytes().split(b'*Amplitude')[0].decode('ascii')
links=re.findall(r'\*Nset, nset=(FL_A\d+_\d+), instance=FLANGE_SOLID-1\n\s*(\d+),',b)
assert len(links)==144
for name,_ in links:assert all(re.search(r'^'+name+r', '+str(k)+r', -',b,flags=re.M) for k in (1,2,3))
ids=np.array([int(n) for _,n in links])
for n in [3,6]:
 x=Data(n);nodes=x.h['plate_xyz'][ids-1].astype(float);nodes[:,1]=112.1
 tree=cKDTree(nodes)
 assert np.min(nodes[:,1])==112.1
 for step in ['PT_BALANCE','Gravity']:
  ep=x.h[step+'_PEEQ_'+plate][:,:,0]
  u,v=np.unravel_index(ep.argmax(),ep.shape)
  d,ix=tree.query(x.xyz[u,v])
  elem=u%nn+1
  # Use the parent top face to define the same near-load area for either mesh.
  if n==3:
   top=x.h['plate_conn'][-2304:,4:]
   near=np.isin(top,ids).any(axis=1)
   parent_top=x.h['plate_conn'][:nn] if step=='PT_BALANCE' else parent_top
  else:assert np.array_equal(top,x.h['plate_conn'][-2304:,4:])
  masks={'parent4849':np.arange(nn)==4848,'top_third_near':np.r_[np.zeros(4608,bool),near],'all_depth_near':np.tile(near,3),'all_depth_other':~np.tile(near,3),'total':np.ones(nn,bool)}
  assert elem==4849 and near[(elem-1)%2304]
  assert ids[ix] in parent_top[elem-1]
  for name,mask in masks.items():
   m=np.tile(mask,x.n);w=x.w[m];val=ep[m]
   rows.append(dict(layers=n,state=step,region=name,volume_m3=w.sum(),PEEQ_peak=val.max(),PEEQ_mean=np.average(val,weights=w),integral_m3=(w*val).sum(),fraction_of_PEEQ_integral_pct=100*(w*val).sum()/(x.w*ep).sum(),peak_nearest_transfer_node=int(ids[ix]) if name=='total' else '',peak_node_set=links[ix][0] if name=='total' else '',peak_distance_mm=d*1000 if name=='total' else '',peak_distance_to_top_mm=(112.1-x.xyz[u,v,1])*1000 if name=='total' else ''))
for s in ['PT_BALANCE','Gravity']:
 for region in masks:
  a,c=[r for r in rows if r['region']==region and r['state']==s]
  assert abs(a['volume_m3']-c['volume_m3'])<1.e-12
save('patch',rows)
