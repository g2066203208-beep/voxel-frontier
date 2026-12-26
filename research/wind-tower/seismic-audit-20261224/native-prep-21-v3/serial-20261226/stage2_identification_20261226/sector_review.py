"""Same steel-side sectors and matching Gauss points at selected native snapshots.
The six-layer flange geometry and connectivity are fixed. No full transient or solver is used.
"""
from pathlib import Path as P
import csv,hashlib,io,json
import numpy as np
assert __debug__
p=P('../mesh_20261226')
q=P('../stage1_synthesis_20261226')
def sha(path):
 with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def wt(v,w,f):
 i=np.argsort(v,kind='stable')
 return v[i[np.searchsorted(np.cumsum(w[i]),f*w.sum())]]
def save(name,rows):
 with P('sector_'+name+'.csv').open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
  w.writeheader()
  for r in rows:w.writerow({k:(f'{z:.12g}' if isinstance(z,(float,np.floating)) else z) for k,z in r.items()})
def vm(z):
 a,b,c,d,e,f=np.moveaxis(z,-1,0)
 return np.sqrt(((a-b)**2+(a-c)**2+(b-c)**2)/2+3*(d*d+e*e+f*f))
def method(h,N,i):
 # Spatial maximum and integrated distribution at matched physical regions.
 m=N==i if i>=0 else np.ones(len(N),bool)
 a=h[m];w=vol[m];j=np.where(m,h,-1).argmax()
 return dict(volume_m3=w.sum(),n_elem=m.sum()//8,peak_MPa=a.max(),peak_element=el[j],ip=ip[j],
  deg=theta[j],r_m=rad[j],y_m=xyz[j,1],mean_MPa=np.average(a,weights=w),p95_MPa=wt(a,w,.95),p99_MPa=wt(a,w,.99))
F='FLANGE_SOLID'
ids=[237,242,374]
G={};S={};checks=[]
for n,base,d,meta in [(24,p,'L6','mesh_evidence.json'),(48,q,'C48','circ_evidence.json')]:
 hashes=json.loads((base/meta).read_text())['hashes']
 for file in [d+'/initial.npz',d+'/critical.npz','run.inp']:
  assert sha(base/file)==hashes[file]
  checks.append(dict(steel_sectors=n,file=file,sha256=hashes[file]))
 with np.load(base/d/'initial.npz') as g,np.load(base/d/'critical.npz') as z:
  if n==24:conn=g['plate_conn'];nc=g['plate_xyz']
  assert np.array_equal(conn,g['plate_conn']) and np.array_equal(nc,g['plate_xyz'])
  G[n]=g['Gravity_'+F].astype(float)
  for i in ids:S[n,i]=z[F+'_'+str(i)+'_dS_Pa'].astype(float)
 b=(base/'run.inp').read_bytes().split(b'*Part, name=FLANGE_SOLID\n*Node\n')[1].split(b'*Elset')[0]
 if n==24:raw=b
 assert raw==b
save('inputs',checks)
nd,con=raw.split(b'*Element, type=C3D8I\n')
x=np.loadtxt(io.BytesIO(nd),delimiter=',')
ce=np.loadtxt(io.BytesIO(con),delimiter=',',dtype=int)
assert np.array_equal(ce[:,0],np.arange(1,len(ce)+1)) and np.array_equal(ce[:,1:],conn)
assert np.array_equal(x[:,0],np.arange(1,len(x)+1)) and np.max(abs(nc-(x[:,1:]+[0,112,0])))<1.e-5
node=x[conn-1,1:]
corn=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
xi=corn[[0,1,3,2,4,5,7,6]]/np.sqrt(3)
h=1+xi[:,None,:]*corn[None,:,:]
xyz=np.einsum('ia,eac->eic',np.prod(h,axis=2)/8,node)+[0,112,0]
D=np.stack([corn[None,:,k]*np.prod(np.delete(h,k,axis=2),axis=2)/8 for k in range(3)],axis=2)
vol=np.linalg.det(np.einsum('iak,eac->eikc',D,node))
assert vol.min()>0
rad=np.hypot(xyz[:,:,0],xyz[:,:,2]);mask=rad>=2.35
assert np.all(mask==mask[:,:1])
el,ip=[v+1 for v in np.where(mask)]
xyz=xyz[mask];vol=vol[mask];rad=rad[mask]
theta=np.degrees(np.arctan2(xyz[:,2],xyz[:,0]))%360
assert len(theta)==2592*8 and abs(vol.sum()-.219166532921)<1.e-10
ref=list(csv.DictReader((q/'circ_zones.csv').open()))
peaks=[];summary=[];distribution=[];rankings=[]
for i in ids:
 rr=next(t for t in ref if int(t['frame'])==i and t['region']=='outer')
 V={n:vm((G[n][mask]+S[n,i][mask])/1e6) for n in (24,48)}
 for n in (24,48):
  z=method(V[n],theta,-1);peaks.append(dict(frame=i,t_s=i/4,sectors=n,**z))
  for k,c in [('peak_MPa','peak'),('mean_MPa','meanVM'),('p99_MPa','q99')]:
   assert abs(z[k]-float(rr[c+'_'+str(n) if c=='q99' else c+str(n)]))<1e-6
 for nr in (24,48):
  width=360/nr;N=np.floor(theta/width).astype(int)
  assert np.all(np.ptp(N.reshape(-1,8),axis=1)==0) and np.unique(N).size==nr
  sets={n:[] for n in V}
  for k in range(nr):
   line={'frame':i,'t_s':i/4,'width_deg':width,'start_deg':width*k,'end_deg':width*(k+1)}
   for n,y in V.items():
    d=method(y,N,k);sets[n].append(d)
    line.update({t+'_'+str(n):a for t,a in d.items()})
   distribution.append(line)
  highest={}
  for n,z in sets.items():
   for metric in ['peak_MPa','p99_MPa','mean_MPa']:
    u=np.array([d[metric] for d in z]);idx=u.argsort()[::-1]
    highest[n,metric]=u
    for j in range(3):
     kk=idx[j];rankings.append(dict(t_s=i/4,width_deg=width,steel_sectors=n,metric=metric,rank=j+1,start_deg=width*kk,end_deg=width*(kk+1),MPa=u[kk]))
  a,b=V.values()
  tail=[v>=wt(v,vol,.99) for v in [a,b]]
  common=vol[tail[0]&tail[1]].sum()/vol[tail[0]|tail[1]].sum()
  topel=np.unique([el[v.argmax()] for v in V.values()])
  maxbins=np.unique([N[v.argmax()] for v in V.values()])
  others=~np.isin(el,topel);remote=~np.isin(N,maxbins)
  f=lambda v:100*(v[1]/v[0]-1)
  peak_diff=100*(highest[48,'peak_MPa']/highest[24,'peak_MPa']-1)
  summary.append(dict(t_s=i/4,width_deg=width,IP_tail_Jaccard=common,
   high_volume_elements24=len(np.unique(el[tail[0]])),high_volume_elements48=len(np.unique(el[tail[1]])),
   high_volume_bins24=len(np.unique(N[tail[0]])),high_volume_bins48=len(np.unique(N[tail[1]])),
   peak_drop_count=int((peak_diff<0).sum()),peak_diff_median_pct=np.median(peak_diff),peak_diff_min_pct=peak_diff.min(),peak_diff_max_pct=peak_diff.max(),
   omit_both_peak_elems24=a[others].max(),omit_both_peak_elems48=b[others].max(),omit_elem_change_pct=f([a[others].max(),b[others].max()]),
   omit_both_peak_bins24=a[remote].max(),omit_both_peak_bins48=b[remote].max(),omit_bin_change_pct=f([a[remote].max(),b[remote].max()]),
   vm_pointwise_weighted_RMS_MPa=np.sqrt(np.average((a-b)**2,weights=vol))))
save('global',peaks);save('summary',summary);save('ranks',rankings)
for w in [15,7.5]:save('bins'+str(int(10*w)),[d for d in distribution if d['width_deg']==w])
print('Verified',len(peaks),'population summaries,',len(distribution),'paired sectors,',len(rankings),'sector ranks')
