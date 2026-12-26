"""Run with python -B in stage2_identification_20261226. C31 chord subdivision only.
Uses the 4 full flange snapshots and the two archived all-frame flange summaries.
"""
from pathlib import Path as P
import numpy as np, pandas as pd, sys, io, json, hashlib
assert __debug__
sys.path.insert(0,str(P('../operating_20261226').resolve()))
from read_operating import vm,principal_extrema
base=P('../stage1_synthesis_20261226')
info=json.loads(P('c31_input.json').read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
def save(k,d):pd.DataFrame(d).to_csv('c31_compare_'+k+'.csv',float_format='%.11g',index=False,lineterminator='\n')
C,S,F,T='CSEG_31','SSEG_01','FLANGE_SOLID','PT_36X15P2'
checks=(237,240,242,374); times=np.minimum(np.arange(541)*.25,134.995)
corn=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
gp=corn[[0,1,3,2,4,5,7,6]]/np.sqrt(3)
N=np.prod(1+gp[:,None,:]*corn[None,:,:],axis=2)/8
D=np.stack([corn[None,:,k]*np.prod(np.delete(1+gp[:,None,:]*corn[None,:,:],k,axis=2),axis=2)/8 for k in range(3)],axis=2)
def geom(h,k):
 a,b=h.split(b'*Part, name='+k.encode()+b'\n*Node\n')[1].split(b'*Element, type=',1)
 n=np.loadtxt(io.BytesIO(a),delimiter=',')
 e=np.loadtxt(io.BytesIO(b.split(b'\n',1)[1].split(b'*')[0]),delimiter=',',dtype=int)
 for v in [n,e]: assert np.array_equal(v[:,0],np.arange(1,len(v)+1))
 x=n[:,1:]+[0,{C:109.2,S:112,F:112,T:0}[k],0];conn=e[:,1:]
 z=x[conn-1]
 if k==T:return x,conn,z.mean(1,keepdims=True),None
 w=np.linalg.det(np.einsum('iak,eac->eikc',D,z));assert w.min()>0
 if k==C:return x,conn,z.mean(1,keepdims=True),w.sum(1)
 return x,conn,np.einsum('ia,eac->eic',N,z),w
def weighted(a,w,q):
 a=a.ravel();w=w.ravel();j=a.argsort()
 return a[j[np.searchsorted(np.cumsum(w[j]),w.sum()*q)]]
def point(g,k,ix):
 a,b=np.unravel_index(ix,g[k][2].shape[:2])
 x,y,z=g[k][2][a,b]
 return dict(part=k,element=a+1,ip=b+1,parent_C31=(a%384+1 if k==C else None),r_m=np.hypot(x,z),y_m=y,deg=np.degrees(np.arctan2(z,x))%360)
old=pd.read_csv(base/'circ_frames.csv').set_index('frame')
oldpeak=pd.read_csv(base/'circ_peaks.csv').set_index('metric')
inc=P('../package/inputs/NEW21_I7D_D05.inc')
ground=np.column_stack([np.loadtxt(io.StringIO(q.split('\n',1)[1]),delimiter=',')[:,1] for q in inc.read_text().split('*Amplitude')[1:]])
assert ground.shape==(21000,2)
hashes={}; hs={};rs={};ds={};gs={};stat=[];hot=[];peaks={};tensors={};zones=[];frames=[]
for n,path in [(48,base/'C48'),(96,P('C96'))]:
 b=(path.parent/'run.inp').read_bytes()
 assert sha(b)==info['source_sha256' if n==48 else 'new_sha256']
 head,tail=b.split(b'*Amplitude',1)
 assert sha(b'*Amplitude'+tail)==info['unchanged_from_first_amplitude_sha256']
 g=gs[n]={k:geom(head,k) for k in (F,T,C,S)}
 for f in [inc,base/'circ_frames.csv',base/'circ_peaks.csv',path/'initial.npz',path/'critical.npz']+[path/(k+'_dS.npy') for k in [C,S,T]]:
  hashes[f.as_posix()]=sha(f.read_bytes())
 h=hs[n]=dict(np.load(path/'initial.npz'));r=rs[n]=dict(np.load(path/'critical.npz'))
 assert np.array_equal(g[F][1],h['plate_conn']) and np.array_equal(g[S][1],h['steel_conn'])
 if n==96:
  assert np.array_equal(g[C][1],r['C31_conn']) and np.max(abs(g[C][0]-r['C31_nodes']))<1e-5
  for k in [F,T,S]:
   for j in [0,1]:assert np.array_equal(g[k][j],gs[48][k][j])
  x,e=g[C][:2];xx,ee=gs[48][C][:2]
  assert np.array_equal(x[:720],xx) and np.array_equal(e[:384,:4],ee[:,:4]) and np.array_equal(e[384:,4:],ee[:,4:])
  assert np.array_equal(e[:384,4:],e[384:,:4])
  assert np.max(abs(x[e[:384,4:]-1]-(xx[ee[:,:4]-1]+xx[ee[:,4:]-1])/2))<1.e-10
  assert np.max(abs(g[C][3].reshape(2,384).sum(0)-gs[48][C][3]))<1e-10
  assert np.array_equal(r['plate_peaks'][:,1],times)
 d=ds[n]={k:np.load(path/(k+'_dS.npy'),mmap_mode='r') for k in [C,T,S]}
 for k,v in d.items():
  assert v.shape==(541,)+h['Gravity_'+k].shape and np.isfinite(v).all()
  for i in checks:assert np.array_equal(v[i],r[f'{k}_{i}_dS_Pa'])
 for step in ['PT_BALANCE','Gravity']:
  p,q=principal_extrema(h[step+'_'+C]/1e6)
  stat.append(dict(n=n,step=step,C31_max_MPa=p.max(),C31_min_MPa=q.min(),PT_MN=h[step+'_'+T].sum()*.00112e-6,RFy_MN=h[step+'_RF'][1]*1.e-6,plate_PEEQ=h[step+'_PEEQ_'+F].max(),steel_PEEQ=h[step+'_PEEQ_'+S].max()))
 def total(k,i):return (h['Gravity_'+k]+d[k][i])/1e6
 def flange(i):return vm((h['Gravity_'+F]+r[f'{F}_{i}_dS_Pa'])/1.e6)
 inner=np.hypot(g[F][2][:,:,0],g[F][2][:,:,2])<2.35
 locs={}; w=g[C][3]; w0=gs[48][C][3]
 def store(row,k,part,a,minimum=False):
  ix=int(a.argmin() if minimum else a.argmax()); row[k]=a.flat[ix];locs[row['frame'],k]=(part,ix)
 for i in range(120,541):
  row=dict(n=n,frame=i,time_s=times[i],U158_m=np.linalg.norm(r['ring'][i,[0,2]]))
  for j,k in enumerate(['inner_MPa','outer_MPa']):
   row[k]=old.loc[i,k] if n==48 else r['plate_peaks'][i,2+j]
   if i in checks:
    v=flange(i);mask=inner if j==0 else ~inner;ix=int(np.where(mask,v,-1).argmax())
    assert np.isclose(row[k],v.flat[ix],rtol=1.e-9)
    if n==96:assert ix==r['plate_peaks'][i,4+j]
    locs[i,k]=F,ix
    zones.append(dict(n=n,frame=i,time_s=times[i],region=k.split('_')[0],peak_MPa=v.flat[ix],Q99_MPa=weighted(v[mask],g[F][3][mask],.99),mean_MPa=np.average(v[mask],weights=g[F][3][mask]),**point(g,F,ix)))
  steel=vm(total(S,i))
  store(row,'S01_MPa',S,steel)
  if i in checks:
   zones.append(dict(n=n,frame=i,time_s=times[i],region='S01',peak_MPa=steel.max(),Q99_MPa=weighted(steel,g[S][3],.99),mean_MPa=np.average(steel,weights=g[S][3]),**point(g,S,int(steel.argmax()))))
  tend=total(T,i)[:,0,0]
  store(row,'PT_high_MPa',T,tend);store(row,'PT_low_MPa',T,tend,True)
  row['PT_MN']=tend.sum()*.00112
  tc=total(C,i)[:,0,:]
  parent=(tc*w[:,None]).reshape(-1,384,6).sum(0)/w0[:,None]
  tensors[n,i]=parent
  for prefix,a,weight in [('C31_',tc,w),('parent_',parent,w0)]:
   t,c=principal_extrema(a)
   store(row,prefix+'tension_MPa',C,t);store(row,prefix+'compression_MPa',C,c,True)
   row[prefix+'Q99_MPa']=weighted(t,weight,.99);row[prefix+'Q01_MPa']=weighted(c,weight,.01)
  if n==48:
   for k in set(old.columns).intersection(row.keys()):assert np.isclose(row[k],old.loc[i,k],rtol=1e-8),(k,i,row[k],old.loc[i,k])
  frames.append(row)
 df=pd.DataFrame(frames[-421:]).set_index('frame')
 def note(k,i,v):
  peaks[n,k]=v,times[i]
  if (i,k) in locs:
   part,ix=locs[i,k];gx=gs[48] if k.startswith('parent_') else g
   hot.append(dict(n=n,metric=k,frame=i,time_s=times[i],value=v,**point(gx,part,ix)))
 for k in df.columns:
  if k in ['n','time_s']:continue
  i=df[k].idxmin() if any(x in k for x in ['compression','_low','Q01']) else df[k].idxmax()
  note(k,i,df.loc[i,k])
 i=df['PT_MN'].idxmin();note('PT_low_MN',i,df.loc[i,'PT_MN'])
 rna=h['response'][6000:]
 for k,a in [('U160_m',rna[:,:2]),('A160_abs_mps2',rna[:,2:]+ground)]:
  sig=np.linalg.norm(a,axis=1);peaks[n,k]=sig.max(),30+sig.argmax()/200
 if n==48:
  for k in oldpeak.index:
   if (48,k) in peaks:assert np.allclose(peaks[48,k],oldpeak.loc[k,['sectors48','time48']].to_numpy(dtype=float),rtol=1e-8)
def norm(t):return np.sqrt((t*t*w0[:,None]*[1,1,1,2,2,2]).sum())
for row in frames:
 i=row['frame'];a=tensors[48,i];b=tensors[96,i];row['tensor_L2_pct']=100*norm(b-a)/norm(a)
pairs=[]
for n,k in peaks:
 if n!=48:continue
 v,t=peaks[n,k];u,s=peaks[96,k]
 pairs.append(dict(metric=k,C48=v,C96=u,change_pct=100*(u/v-1),time48=t,time96=s))
save('peaks',pairs);save('locations',hot);save('zones',zones);save('static',stat)
save('frames',frames);save('keyframes',[q for q in frames if q['frame'] in (*checks,373)])
freq=[dict(mode=i+1,Hz48=v,Hz96=u,change_pct=100*(u/v-1)) for i,(v,u) in enumerate(zip(hs[48]['freq'],hs[96]['freq']))]
save('freq',freq)
P('c31_compare_hashes.json').write_text(json.dumps(dict(input=info,used=hashes),indent=2)+'\n')
print(pd.DataFrame(pairs).to_string(index=False))
print(pd.DataFrame(frames).tensor_L2_pct.agg(['min','max']))

# Compare the two competing extrema at the SAME time and SAME parent domain.
# Project S0 and dS on the TOTAL principal direction; no addition of principal values.
cross=[]
def mat(t):return t[...,np.array([[0,3,4],[3,1,5],[4,5,2]])]
for n in [48,96]:
 w=gs[n][C][3]
 init=hs[n]['Gravity_'+C][:,0,:]/1.e6
 p0=(init*w[:,None]).reshape(-1,384,6).sum(0)/w0[:,None]
 for i in [237,373]:
  sig=init+ds[n][C][i,:,0,:]/1.e6
  for mode,z,z0 in [('raw',sig,init),('parent',tensors[n,i],p0)]:
   vals,vec=np.linalg.eigh(mat(z))
   assert np.allclose(vals[:,[2,0]].T,principal_extrema(z),atol=1.e-9)
   for var,col in [('max',2),('min',0)]:
    extreme=int(vals[:,col].argmax() if col==2 else vals[:,col].argmin())
    for parent in sorted(set(([162] if col==2 else [167,143]) + [extreme%384+1])):
     ids=np.where(np.arange(len(z))%384==parent-1)[0]
     a=vals[ids,col]
     el=ids[a.argmax() if col==2 else a.argmin()]
     v=vec[el,:,col]
     s0=v@mat(z0[el])@v;dsig=v@mat(z[el]-z0[el])@v
     assert abs(s0+dsig-vals[el,col])<1e-9
     cross.append(dict(n=n,frame=i,time_s=times[i],measure=mode,principal=var,frame_global_extreme=bool(el==extreme),total_MPa=vals[el,col],init_projected_MPa=s0,dyn_projected_MPa=dsig,axis_abs_y=abs(v[1]),**point(gs[n if mode=='raw' else 48],C,el)))
save('cross',cross)
print(pd.DataFrame(cross).query('frame_global_extreme').round(5).to_string(index=False))
