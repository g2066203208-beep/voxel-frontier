"""A100 Tie geometric audit. Global XZ polygon intersections and node-to-surface distances."""
import csv, hashlib, re, io, json
from pathlib import Path as P
import numpy as np
src=P('../NEW21_I8R_R05_A100/run.inp')
deck=src.read_bytes()
assert __debug__ and hashlib.sha256(deck).hexdigest()=='7b8a8fc83fdaa936cc4eedb439afd2be47d4bcd53ba8641612ebb91b25ab1e9e'
b=deck.decode('ascii').replace('\r','')
assert b.split('*Amplitude',1)[0]==P('../operating_20261226/run.inp').read_bytes().decode('ascii').replace('\r','').split('*Amplitude',1)[0]
face={'S1':[0,1,2,3],'S2':[4,5,6,7],'S4':[1,2,6,5],'S6':[3,0,4,7]}
def cross(a,c):return a[...,0]*c[...,1]-a[...,1]*c[...,0]
def edges(a):return np.roll(a,-1,axis=-2)-a
def area(a):return .5*np.sum(cross(a,edges(a)),axis=-1)
def poly(part,surf):
 s=b.split('*Part, name='+part+'\n')[1].split('*End Part')[0]
 shift=b.split('*Instance, name='+part+'-1, part='+part+'\n')[1].split('*End Instance')[0]
 shift=np.fromstring(shift,sep=',');assert shift.shape==(3,)
 xyz=np.loadtxt(io.StringIO(s.split('*Node\n')[1].split('*')[0]),delimiter=',')
 ee=s.split('*Element, type=')[1].split('*')[0].split('\n',1)
 assert ee[0] in ('C3D8I','C3D8R')
 conn=np.loadtxt(io.StringIO(ee[1]),dtype=int,delimiter=',')
 assert np.array_equal(conn[:,0],np.arange(1,len(conn)+1)) and np.array_equal(xyz[:,0],np.arange(1,len(xyz)+1))
 nm,side=s.split('*Surface, type=ELEMENT, name='+surf+'\n')[1].splitlines()[0].split(', ')
 hdr,lines=s.split('*Elset, elset='+nm+', internal')[1].split('*')[0].split('\n',1)
 ids=np.array([int(x) for x in re.findall(r'\d+',lines)])
 if hdr==', generate':ids=np.arange(ids[0],ids[1]+1,ids[2])
 else:assert not hdr
 n=conn[ids-1,1:][:,face[side]]
 X=xyz[n-1,1:]+shift;Y=float(X[0,0,1])
 assert abs(X[:,:,1]-Y).max()<1e-8
 q=X[:,:,[0,2]].copy()
 q[area(q)<0]=q[area(q)<0,::-1]
 e=edges(q);assert (cross(e,np.roll(e,-1,axis=1))>0).all()
 labels=np.unique(n);nodes=xyz[labels-1][:,[1,3]]
 return dict(part=part,surf=surf,side=side,ids=ids,labels=labels,nodes=nodes,q=q,y=Y)
def clip(poly,quad):
 # Intersect one convex face with another (CCW). All lengths in m.
 v=poly.tolist()
 for j in range(4):
  if len(v)<3:return 0.
  a,b=quad[j];c,d=quad[(j+1)%4]
  def signed(p):return (c-a)*(p[1]-b)-(d-b)*(p[0]-a)
  w=[];p=v[-1];dp=signed(p)
  for r in v:
   dr=signed(r)
   if (dp>=0)!=(dr>=0):
    w.append([p[k]+(r[k]-p[k])*dp/(dp-dr) for k in range(2)])
   if dr>=0:w.append(r)
   p=r;dp=dr
  v=w
 if len(v)<3:return 0.
 return abs(sum((v[k-1][0]-v[0][0])*(v[k][1]-v[0][1])-(v[k][0]-v[0][0])*(v[k-1][1]-v[0][1]) for k in range(2,len(v))))/2
def stats(tie,role,x):
 q=x['q'];a=area(q);e=edges(q);L=np.linalg.norm(e,axis=2)
 r=np.linalg.norm(x['nodes'],axis=1)
 h=np.sqrt(a)*1000
 return dict(tie=tie,role=role,part=x['part'],surface=x['surf'],side=x['side'],facets=len(a),nodes=len(r),Y_m=x['y'],r_min_m=r.min(),r_max_m=r.max(),area_m2=a.sum(),h_min_mm=h.min(),h_median_mm=np.median(h),h_max_mm=h.max(),edge_min_mm=L.min()*1000,edge_max_mm=L.max()*1000,edge_ratio_max=np.max(L.max(1)/L.min(1)))
def compare(tie,s,m):
 q=m['q'];low=q.min(axis=1);high=q.max(axis=1);e=edges(q)
 A=area(s['q']);B=area(q);hit=np.zeros(len(A));used=np.zeros(len(B));local=[]
 for i,x in enumerate(s['q']):
  ii=np.flatnonzero(np.all((low<=x.max(0))&(high>=x.min(0)),axis=1))
  for j in ii:
   a=clip(x,q[j])
   if a<1e-15:continue
   hit[i]+=a;used[j]+=a
   local.append((np.sqrt(A[i]/B[j]),a))
 assert abs(used.sum()-hit.sum())<1e-10 and np.all(hit<=A+1.e-10) and np.all(used<=B+1.e-10)
 h,wt=np.array(local).T
 ygap=abs(s['y']-m['y']);d=[]
 for lab,x in zip(s['labels'],s['nodes']):
  rel=x-q
  inside=(cross(e,rel)>=-1e-14).all(axis=1)
  u=np.clip((rel*e).sum(-1)/(e*e).sum(-1),0.,1.)
  min_d=0. if inside.any() else np.linalg.norm(rel-u[:,:,None]*e,axis=2).min()
  d.append(np.hypot(ygap,min_d))
  node_rows.append(dict(tie=tie,node=lab,x_m=x[0],z_m=x[1],plane_gap_mm=1000*ygap,projection_miss_mm=1000*min_d,distance_mm=1000*d[-1],within_tol=int(d[-1]<=.0001)))
 d=np.array(d)
 return dict(tie=tie,plane_gap_mm=1000*ygap,secondary_nodes=len(d),within_0p1_mm=int((d<=.0001).sum()),max_dist_mm=1000*d.max(),overlap_m2=hit.sum(),secondary_covered_pct=100*hit.sum()/A.sum(),min_secondary_facet_covered_pct=100*np.min(hit/A),main_used_pct=100*used.sum()/B.sum(),overlapping_main_facets=(used>0).sum(),h_ratio_local_min=h.min(),h_ratio_area_weighted_mean=np.average(h,weights=wt),h_ratio_local_max=h.max(),area_secondary_coarser_pct=100*wt[h>1].sum()/wt.sum())
def write(name,rows):
 with open('tie_'+name+'.csv','w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,list(rows[0].keys()),lineterminator='\n');w.writeheader()
  for r in rows:w.writerow({k:(format(v,'.11g') if isinstance(v,float) else v) for k,v in r.items()})
node_rows=[];summary=[];faces=[]
for tag in ['C31','S01']:
 tie='TIE_'+tag+'_FLANGE-1';cmd=b.split('*Tie, name='+tie+', ')[1].splitlines()
 assert cmd[0]=='adjust=no, position tolerance=0.0001'
 s,m=[poly(*name.split('-1.')) for name in cmd[1].split(', ')]
 faces += [stats(tag,'secondary',s),stats(tag,'main',m)]
 summary.append(compare(tag,s,m))
write('faces',faces);write('pairs',summary);write('nodes',node_rows)
print(P('tie_faces.csv').read_text());print(P('tie_pairs.csv').read_text())
