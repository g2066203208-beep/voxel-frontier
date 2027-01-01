"""Cross-check full native modal history without any temporal or spatial pruning.
Compile fullscan.c as fullscan.dll or fullscan.so + interval.c as in search90.py.
"""
from search90 import *
scan=ct.CDLL(str(P('fullscan.dll'if os.name=='nt'else'fullscan.so').resolve()))
scan.fullscan.argtypes=[ct.c_int]*5+[p]*4;scan.fullscan.restype=None
def exhaustive(target,Q):
 T=len(Q);out={};stamp=time.perf_counter()
 for k,names in [('S01',['S']),('F',['Fi','Fo'])]:
  sp=target.x[k,0];N=len(sp.g)
  ix=np.full(N,-1,np.int32)
  for i,name in enumerate(names):ix[target.sets[name][1]]=i
  assert ix.min()>=0 and sum(len(target.sets[x][1])for x in names)==N
  best=np.zeros((len(names),3,3));best[:,:,0]=-1
  for b in range(0,N,512):
   j=slice(b,b+512);a=sp.a[j];g=sp.g[j];grp=ix[j]
   c=np.ascontiguousarray(a.reshape(-1,90).T)
   for t in range(0,T,1024):
    f=min(T,t+1024)
    s=Q[t:f]@c
    scan.fullscan(t,f,T,len(g),b,*addr(g,s,grp,best))
   if b%8192==0:print(k,b,N,round(time.perf_counter()-stamp,1),flush=True)
  best[:,:,0]=np.sqrt(best[:,:,0])
  for i,name in enumerate(names):out[name]=best[i]
 sp=target.x['C31',1]
 iv=target.sets['C22'][1]
 # independent eigensolver; no invariants formula used for this check.
 for b in range(0,T,512):
  xx=(Q[b:b+512]@sp.a.reshape(-1,90).T).reshape(-1,len(sp.a),6)+sp.g
  a=xx[...,[0,3,4,3,1,5,4,5,2]].reshape(len(xx),-1,3,3)
  eig=np.linalg.eigvalsh(a)
  for k,y in [('Ct',eig[...,2]),('Cc',-eig[...,0]),('C22',xx[:,iv,1])]:
   if k not in out:out[k]=np.full((3,3),-1.e20)
   t=np.arange(b,b+len(y))
   for h,z in enumerate((50,10,1)):
    m=np.flatnonzero((t%z==0)|(t==T-1))
    if len(m)==0:continue
    jt,ip=np.unravel_index(y[m].argmax(),(len(m),y.shape[1]))
    if y[m[jt],ip]>out[k][h,0]:out[k][h]=[y[m[jt],ip],t[m[jt]],iv[ip] if k=='C22' else ip]
 return out
def full(key,step):
 target=Target('A90' if key=='AW90'else key)
 d=target.d;T0=time.perf_counter()
 native=history(P(key+'_extract'),step,'GU').astype(float)
 if step=='ER02':recon=conv(d,record('8R02'))
 elif step=='W25D07':
  recon=history(P(key+'_extract'),'W25','GU')[:,:native.shape[1]].astype(float)
  if key=='AW90':
   T=np.load('AW_to_A.npy');native=T@native;recon=T@recon
  recon[:,6000:]+=conv(d,record('7D07'))
 else:raise ValueError(step)
 pred,counts=target.examine(recon)
 exact=exhaustive(target,np.ascontiguousarray(native.T))
 vals=[]
 for label,b in exact.items():
  a=pred[label]
  for h,l in enumerate([50,10,1]):
   vals.append(dict(model=key,step=step,quantity=label,stride=l,ips=len(target.sets[label][1]),frames=len(grid(native.shape[1],l)),full_MPa=b[h,0],searched_MPa=a[h,0],error_MPa=a[h,0]-b[h,0],full_tick=int(b[h,1]),search_tick=int(a[h,1]),full_ip0=int(b[h,2]),search_ip0=int(a[h,2])))
 csvout(key+'_'+step+'_exhaustive.csv',vals)
 assert max(abs(r['error_MPa'])for r in vals)<.0001
 print('independent brute force',len(vals),max(abs(r['error_MPa'])for r in vals),'different locations/ticks',sum(r['full_ip0']!=r['search_ip0']or r['full_tick']!=r['search_tick'] for r in vals),'time',round(time.perf_counter()-T0,1),flush=True)
if __name__=='__main__':full(*sys.argv[1:])
