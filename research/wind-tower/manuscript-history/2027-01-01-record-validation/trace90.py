"""Independent exact region-by-time audit on one combined case, 5 ms grid.
Load the same pointwise stresses used in the screening, recover every
stress tensor at every tick with no interval bounds, and also follow the
location that controls the whole window. No additional FE solver call.
"""
from check90 import scan
from batch90 import *
from sections90 import stress_positions
def trace(c,key):
 p=c+'_'+key+'_whole'
 meta=definition(key);assert meta['category']=='WE'
 pool=Inputs([c],False);data,_=pool.get(meta);Q=np.ascontiguousarray(data[c][0].T)
 T=len(Q);stamp=time.perf_counter()
 target=Target(c)
 xx=stress_positions(c,target.geom)[0]
 ans={};loc={}
 for k,names in [('S01',['S']),('F',['Fi','Fo'])]:
  sp=target.x[k,0];N=len(sp.g)
  ix=np.full(N,-1,np.int32)
  for i,name in enumerate(names):ix[target.sets[name][1]]=i
  assert ix.min()>=0 and sum(len(target.sets[x][1])for x in names)==N
  best=np.zeros((T,len(names),3,3),dtype='d');best[:,:,:,0]=-1
  assert best.flags.c_contiguous
  rowbytes=best.strides[0]
  for b in range(0,N,512):
   j=slice(b,b+512);a=sp.a[j];g=sp.g[j];grp=ix[j]
   hc=np.ascontiguousarray(a.reshape(-1,90).T)
   pg,pgrp=addr(g,grp)
   for t in range(0,T,1024):
    f=min(T,t+1024)
    s=Q[t:f]@hc
    assert s.flags.c_contiguous
    start=s.ctypes.data;out=best.ctypes.data+t*rowbytes;stride=s.strides[0]
    # One-row call. The one-step scan updates all three strides identically.
    for offset in range(f-t):scan.fullscan(0,1,1,len(g),b,pg,start+offset*stride,pgrp,out+offset*rowbytes)
   if b%16384==0:print(k,b,N,round(time.perf_counter()-stamp,1),flush=True)
  assert np.all(best[:,:,0,0]>=0) and np.array_equal(best[:,:,0,:],best[:,:,2,:])
  for i,name in enumerate(names):
   ans[name]=np.sqrt(best[:,i,0,0]);loc[name]=best[:,i,0,2].astype(int)
 sp=target.x['C31',1]
 store=[]
 for b in range(0,T,512):
  a=(Q[b:b+512]@sp.a.reshape(-1,90).T).reshape(-1,len(sp.a),6)+sp.g
  eig=np.linalg.eigvalsh(a[...,[0,3,4,3,1,5,4,5,2]].reshape(len(a),-1,3,3))
  store.append(eig[:,:,2])
 pp=np.concatenate(store)
 loc['Ct']=np.argmax(pp,axis=1);ans['Ct']=np.max(pp,axis=1);del pp,store
 old=next(r for r in readcsv(c+'_all_cases.csv') if r['key']==key)
 overlap=next(r for r in readcsv(c+'_'+meta['wind']+'_overlap.csv')if r['key']==key)
 frame={};times=meta['start_s']+.005*np.arange(T)
 ratio=0.;base=np.load(c+'_operators.npz')
 frame['moment']=np.linalg.norm(Q@base['M'][:,146,1:],axis=1)
 frame['Utop']=np.linalg.norm(Q@base['U'][:,-1],axis=1)
 proof=[];ratio=np.zeros(T)
 for name,k in [('S','S01'),('Ct','C31'),('Fi','F'),('Fo','F')]:
  sp,ids=target.sets[name]
  va=ans[name];j=np.argmax(va);i=loc[name][j];ipn=1 if k=='C31'else 8
  assert abs(va[j]-float(old[name]))<2.e-5 and abs(times[j]-float(old[name+'_s']))<1.e-5
  assert int(old[name+'_ip0'])==i
  fixed=measure(sp.g[i]+Q@sp.a[i].T,sp.kind)
  assert np.max(fixed-va)<2.e-5
  ratio=np.maximum(ratio,1-va/va[j])
  frame[name]=va;frame[name+'_ip0']=loc[name];frame[name+'_fixed']=fixed
  for at in ('S','Fi','Ct','Fo','M_F'):
   ref=round((float(old[at+'_s'])-meta['start_s'])*200)
   q=loc[name][ref];x,y,z=xx[k][q]
   proof.append(dict(model=c,key=key,at=at,region=name,t=times[ref],peak=va[j],peak_time=times[j],same_time=va[ref],
      fixed=frame[name+'_fixed'][ref],element=q//ipn+1,ip=q%ipn+1,azimuth=np.degrees(np.arctan2(z,x))%360,height=y,
      radius=np.hypot(x,z),deficit_pct=100*(1-va[ref]/va[j])))
 assert int((ratio<=.01).sum())==int(overlap['n_all'])
 joint=np.argmin(ratio)
 frame['worst_loss_pct']=100*ratio
 np.savez_compressed(p+'.npz',time_s=times,**frame)
 csvout(p+'_ticks.csv',proof)
 import gzip
 with P(p+'.csv.gz').open('wb')as fp,gzip.GzipFile(fileobj=fp,mode='wb',mtime=0)as f:
  arr=np.column_stack([times,*frame.values()])
  np.savetxt(f,arr,delimiter=',',header=','.join(['time_s',*frame]),comments='',fmt='%.12g')
 dump(p+'.json',dict(model=c,key=key,ticks=T,loc='region maximum at every tick plus complete trace at controlling point',
  Rna_excluded=True,points=sum(len(target.sets[v][1])for v in ans),n_four_within_one_pct=int((ratio<=.01).sum()),
  first_best_t=float(times[joint]),minimum_worst_loss_pct=float(100*ratio[joint]),loss_at_best={k:100*float(1-u[joint]/u.max())for k,u in ans.items()},
  peak_checks='time, location and regional maxima',sha256={n:filehash(p+n)for n in ['.csv.gz','.npz','_ticks.csv']}))
 print(c,key,T,'ticks',times[joint],100*ratio[joint],time.perf_counter()-stamp,flush=True)
if __name__=='__main__':trace(*sys.argv[1:])