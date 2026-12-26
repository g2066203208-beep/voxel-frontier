"""Matched physical cells for A100 3 vs 6 layers. Coordinates, volumes and weights from input geometry."""
from pathlib import Path as P
import re,sys,hashlib,io,json
import numpy as np, pandas as pd
base=P('../operating_20261226')
sys.path.insert(0,str(base.resolve()))
from read_operating import vm,principal_extrema,fsha
assert __debug__
info=json.loads(P('mesh_input.json').read_text())
def save(name,r):
 d=pd.DataFrame(r);assert len(d)>0
 d.to_csv('mesh_'+name+'.csv',index=False,lineterminator='\n',float_format='%.12g')
def weighted(a,w,q):
 a=a.ravel();w=w.ravel();ii=np.argsort(a)
 return a[ii[np.searchsorted(np.cumsum(w[ii]),q*w.sum())]]
corn=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
gp=corn[[0,1,3,2,4,5,7,6]]/np.sqrt(3)
N=np.prod(1+gp[:,None,:]*corn[None,:,:],axis=2)/8
D=np.stack([corn[None,:,k]*np.prod(np.delete(1+gp[:,None,:]*corn[None,:,:],k,axis=2),axis=2)/8 for k in range(3)],axis=2)
keys=['inner','outer'];plate='FLANGE_SOLID';cc='CSEG_31';ss='SSEG_01';pt='PT_36X15P2'
nn=6912
class Data:
 def __init__(self,L):
  self.L=L;self.n=L//3
  d=P('L'+str(L));self.path=d
  with np.load(d/'initial.npz') as x:self.h={k:x[k] for k in x.files}
  src=base if L==3 else P('.')
  assert fsha(src/'run.inp')==info['source_sha256' if L==3 else 'refined_sha256']
  head=(src/'run.inp').read_bytes().split(b'*Part, name=FLANGE_SOLID\n*Node\n')[1]
  nodes=np.loadtxt(io.BytesIO(head.split(b'*Element, type=')[0]),delimiter=',')
  assert np.max(abs((nodes[:,1:]+[0,112,0])-self.h['plate_xyz']))<1.e-5
  xyz=nodes[self.h['plate_conn']-1,1:]
  self.xyz=np.einsum('ia,eac->eic',N,xyz)+[0,112,0]
  self.w=np.linalg.det(np.einsum('iak,eac->eikc',D,xyz))
  self.r=np.hypot(self.xyz[:,:,0],self.xyz[:,:,2])
  assert self.w.min()>0 and abs(self.w.sum()-info['volume_m3'][self.n-1])<1.e-8
  self.masks=[self.r<2.35,self.r>=2.35]
  self.W=self.w.reshape(self.n,nn,8).sum((0,2))
  if L==3:assert np.max(abs(self.r-np.load('../NEW21_I8R_R05_A100/geometry/geometry.npz')['FLANGE_IP_RADIUS']))<2.e-6
  self.tensors={}
  for v in [plate,ss,cc,'CSEG_17']:
   self.tensors[v]=np.load((d if L==6 else base/'WE_114_D05')/(v+'_dS.npy'),mmap_mode='r')
   assert len(self.tensors[v])==541
 def avg(self,a):
  return np.einsum('xnic,xni->nc',a.reshape(self.n,nn,8,6),self.w.reshape(self.n,nn,8))/self.W[:,None]
 def point(self,g,ix):
  i,j=np.unravel_index(ix,g.shape)
  x,y,z=self.xyz[i,j]
  return dict(element=i+1,ip=j+1,parent=i%nn+1,r_m=self.r[i,j],y_m=y,deg=np.degrees(np.arctan2(z,x))%360)
 def stress(self,k,i):
  return (self.h['Gravity_'+k]+self.tensors[k][i])/1e6
 def stats(self,S,stage):
  a=vm(S);d=[]
  for zone,mask in zip(keys,self.masks):
   vals=a[mask];wt=self.w[mask];ix=int(np.where(mask,a,-1).argmax())
   d.append(dict(layers=self.L,state=stage,zone=zone,peak_MPa=a.flat[ix],mean_MPa=np.average(vals,weights=wt),q99_MPa=weighted(vals,wt,.99),q999_MPa=weighted(vals,wt,.999),vol_m3=wt.sum(),**self.point(a,ix)))
  return d
 def static(self,step):
  h=self.h;v=h[step+'_PEEQ_'+plate][:,:,0];u=h[step+'_plate_U'];wc=self.w
  return dict(layers=self.L,step=step,PT_MN=h[step+'_'+pt].sum()*.00112e-6,plate_Umax_m=np.linalg.norm(u,axis=1).max(),Y_reaction_MN=h[step+'_RF'][1]/1e6,plate_PEEQ_max=v.max(),S01_PEEQ_max=h[step+'_PEEQ_'+ss].max(),plate_PEEQ_q999=weighted(v,wc,.999),plate_PEEQ_mean=np.average(v,weights=wc),plate_vol_PEEQ_gt_1em6_pct=100*wc[v>1.e-6].sum()/wc.sum(),**self.point(v,int(v.argmax())))
 def histories(self):
  ip=np.array([list(map(int,re.search(r'\.(\d+) Int Point (\d+)',s).groups())) for s in self.h['names']])-1
  i,j=ip.T
  vals=(self.h['Gravity_'+plate][i,j,None,:]+self.h['hist'])/1.e6
  mask=np.r_[np.arange(2700)>=600,True]
  v=vm(vals);v[:,~mask]=-1
  stats=[]
  for zone,m in zip(keys,self.masks):
   q=np.where(m[i,j,None],v,-1);row,t=np.unravel_index(q.argmax(),q.shape)
   assert q.max()>0
   stats.append(dict(layers=self.L,zone=zone,peak_MPa=q.max(),time_s=min(t*.05,134.995),**self.point(m,i[row]*8+j[row])))
  return stats
if __name__=='__main__':
 data=[Data(3),Data(6)]
 a,b=data
 assert np.max(abs(a.W-b.W))<1.e-12 and np.all(a.masks[0]==b.masks[0][:nn])
 steps=['PT_BALANCE','Gravity']
 static=[x.static(s) for x in data for s in steps];save('static',static)
 for r in static:print(r['layers'],r['step'],r['PT_MN'],r['plate_Umax_m'],r['plate_PEEQ_max'],flush=True)
 save('modal',[dict(mode=i+1,L3_Hz=f,L6_Hz=g,difference_pct=100*(g/f-1)) for i,(f,g) in enumerate(zip(a.h['freq'],b.h['freq']))])
 save('history',[r for x in data for r in x.histories()])
 reference=pd.read_csv(base/'native_frames.csv');reference=reference[reference.step=='WE']
 crit=[237,240,242,374]
 stat=[];pairs=[]
 # Cell volumes and radial classification are the same for both meshes. Integrate tensors before taking invariants.
 def paired(stage,aa,bb):
  stat.extend(a.stats(aa,stage));stat.extend(b.stats(bb,stage))
  u=a.avg(aa);v=b.avg(bb)
  for name,mask in zip(keys,a.masks):
   keep=np.all(mask,axis=1)
   assert np.any(keep)
   w=a.W[keep];ua=u[keep];vb=v[keep]
   def norm(z):return np.sqrt(np.sum(w[:,None]*z**2*[1,1,1,2,2,2]))
   sa=vm(ua);sb=vm(vb)
   pairs.append(dict(state=stage,zone=name,whole_cells=int(keep.sum()),volume_m3=w.sum(),tensor_relative_L2_pct=100*norm(ua-vb)/norm(ua),L3_cell_VM_max=sa.max(),L6_cell_VM_max=sb.max(),L3_P99=weighted(sa,w,.99),L6_P99=weighted(sb,w,.99),L3_parent=int(np.flatnonzero(keep)[sa.argmax()]+1),L6_parent=int(np.flatnonzero(keep)[sb.argmax()]+1)))
 for s in steps:paired(s,*[x.h[s+'_'+plate]/1.e6 for x in data])
 for i in crit:paired('WE_%d'%i,*[x.stress(plate,i) for x in data])
 save('zones',stat);save('cells',pairs)
 # Ground motion sampled at exact integer step times, not floating-point ODB time coordinates.
 g=P('../package/inputs/NEW21_I7D_D05.inc')
 assert fsha(g)=='dc8572724c0dba8fe649eda0ef0fa66a6485afa4521765006f652c3764d5eed7'
 ground=np.column_stack([np.loadtxt(io.StringIO(s.split('\n',1)[1]),delimiter=',')[:,1] for s in g.read_text().split('*Amplitude')[1:]])
 dyn=[];detail=[]
 for x in data:
  r=x.h['response'][6000:];assert len(r)==len(ground)
  u=np.linalg.norm(r[:,:2],axis=1);acc=np.linalg.norm(r[:,2:]+ground,axis=1)
  if x.L==3:
   u158=reference.T158_U.to_numpy();ptinc=np.load(base/'WE_114_D05/extra.npz')['increment_MPa'][120:]
  else:
   ring=np.load(x.path/'critical.npz')['ring'][120:];u158=np.linalg.norm(ring[:,[0,2]],axis=1);ptinc=np.load(x.path/(pt+'_dS.npy'),mmap_mode='r')[120:,:,0,0].astype(float)/1e6
  pts=ptinc+x.h['Gravity_'+pt][:,0,0]/1e6
  hlist=[]
  for i in range(120,541):
   sm=x.stress(plate,i);s_vm=vm(sm)
   t=min(i*.25,134.995)
   loc=[int(np.where(mask,s_vm,-1).argmax()) for mask in x.masks]
   f=vm(x.stress(ss,i));c1,c3=principal_extrema(x.stress(cc,i));c17=principal_extrema(x.stress('CSEG_17',i))[1]
   hlist.append(dict(layers=x.L,frame=i,time_s=t,U158_m=u158[i-120],inner_MPa=s_vm.flat[loc[0]],outer_MPa=s_vm.flat[loc[1]],S01_MPa=f.max(),C31_tension_MPa=c1.max(),C31_compression_MPa=c3.min(),C17_compression_MPa=c17.min(),PT_high_MPa=pts[i-120].max(),PT_low_MPa=pts[i-120].min(),PT_MN=pts[i-120].sum()*.00112))
  h0=pd.DataFrame(hlist)
  if x.L==3:
   for k,z in zip(['inner_MPa','outer_MPa','S01_MPa','C31_tension_MPa','C31_compression_MPa','C17_compression_MPa','PT_MN'],['in_VM','out_VM','S01_VM','C31_P1','C31_P3','C17_P3','PTsum']):
    assert np.max(abs(h0[k].to_numpy()-reference[z].to_numpy()))<.00001,k
  for k in list(h0.columns)[3:]:
   col=h0[k];ix=col.idxmin() if 'compression' in k or 'low' in k else col.idxmax()
   row=dict(layers=x.L,metric=k,value=col[ix],t_s=h0.time_s[ix])
   if k in ['inner_MPa','outer_MPa']:
    s=vm(x.stress(plate,int(h0.frame[ix])));mask=x.masks[int(k=='outer_MPa')]
    row.update(x.point(s,np.where(mask,s,-1).argmax()))
   dyn.append(row)
  for k,col in [('U160_m',u),('A160_abs_mps2',acc)]:dyn.append(dict(layers=x.L,metric=k,value=col.max(),t_s=30.+.005*col.argmax()))
  detail+=hlist
  print(x.L,'dynamics extracted',flush=True)
 save('frames',detail);save('peaks',dyn)
 y=pd.DataFrame(dyn);v=y.pivot(index='metric',columns='layers',values='value')
 print(pd.concat([v,100*(v[6]/v[3]-1)],axis=1).round(6))
 
 