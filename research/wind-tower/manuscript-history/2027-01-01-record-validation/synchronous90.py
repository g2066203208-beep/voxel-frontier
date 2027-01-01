"""Independent maximum at each target time over ALL integration points.
Find every tick where the four regional peaks coincide within 1 percent.
1 percent is a readout comparison, not an engineering safety margin.
"""
from batch90 import *
from itertools import groupby
targets=['S','Ct','Fi','Fo']
labels=['topU','topA','RNAU','Amax','Mbase','MC','MF','MS','wideRotation','localRotation',*targets]
def selection(code,key):
 with np.load(P(code+'_history')/(key+'.npz'))as z:
  regs=z['local'][[kmain.index(k)for k in targets],2]
  a=z['A'][1:];j=int(a[:,0].argmax())
  times=[z['U'][-1,1],a[-1,1],z['U'][0,1],a[j,1],*z['M'][[0,123,146,130],1],*z['R'][:,1],*regs[:,1]]
 return np.asarray(times,int),regs
def values(sp,ids,X):
 out=np.full(len(X),-1e15)
 if not len(X)or not len(ids):return out
 step=max(30,min(2048,250000//len(X)))
 for start in range(0,len(ids),step):
  b=ids[start:start+step]
  A=sp.a[b]
  z=(X@A.reshape(-1,90).T).reshape(len(X),len(b),6)+sp.g[b]
  out=np.maximum(out,measure(z,sp.kind).max(1))
 return out
def close_times(sp,ids,t,crit):
 viable=ids[sp.base[ids]+sp.c[ids]@t.maxima+GUARD>=crit]
 active=np.zeros(len(t.a)-1,bool)
 for lo in range(0,len(viable),256):
  j=viable[lo:lo+256]
  g,a,c,h=sp.coarse(j,t);v=measure(h,sp.kind)
  high=np.maximum(v[:,:-1],v[:,1:])+c@t.r50.T
  active|=np.any(high+GUARD>=crit,axis=0)
 sel=np.zeros(t.n,bool)
 for b in np.where(active)[0]:sel[t.a[b]:t.a[b+1]+1]=True
 ix=np.flatnonzero(sel)
 x=values(sp,viable,t.q[ix])
 return ix[x>=crit]
def study(model,gp):
 c=model.code;pool=Inputs([c],False)
 report=[];coincident=[];hits=[];start=time.perf_counter();num=list(keys(gp))
 name=c+'_'+gp
 for i,key in enumerate(num):
  m=definition(key)
  d,gr=pool.get(m);Q=d[c][0];tt,peak=selection(c,key)
  v,tlabel=np.unique(tt,return_inverse=True);q=np.ascontiguousarray(Q[:,v].T)
  # Actual stresses at prescribed indicator times, independently maximised in space.
  h=np.empty((len(q),4))
  for j,k in enumerate(targets):
   sp,idx=model.sets[k]
   # Evaluate the candidate control points first to give a lower bound valid
   # across these specific times. All points that can beat it remain eligible.
   trial=np.unique(np.r_[int(peak[j,2]),idx[np.argsort(-sp.base[idx])[:12]]])
   lo=values(sp,trial,q)
   hi=sp.base+sp.c@np.max(abs(q),axis=0)
   valid=idx[hi[idx]+GUARD>=lo.min()]
   h[:,j]=values(sp,valid,q)
  h=h[tlabel];crit=.99*peak[:,0];r=h/peak[:,0]
  assert np.max(r)<1.000001 and np.min(np.diag(r[-4:]))>.999999
  for label,event,stress,ratio in zip(labels,tt,h,r):
   row=dict(model=c,key=key,trigger=label,tick=int(event),time_s=m['start_s']+.005*event)
   for j,k in enumerate(targets):
    row[k+'_MPa']=stress[j];row[k+'_percent']=100*ratio[j];row[k+'_lag_s']=.005*(event-peak[j,1])
   row['simultaneous_count']=int(sum(stress>=crit))
   report.append(row)
  # For exhaustive intersection we prune by convexity on S and Ct. Thereafter
  # at each surviving time only points able to cross the 99% level matter.
  t=Time(Q)
  ok=[]
  for j,k in enumerate(targets[:2]):
   sp,idx=model.sets[k]
   ix=close_times(sp,idx,t,crit[j])
   assert int(peak[j,1])in ix
   ok.append(ix)
  same=np.intersect1d(*ok);ab=len(same)
  for j in [3,2]:
   if not len(same):break
   sp,idx=model.sets[targets[j]]
   X=t.q[same]
   hi=sp.base+sp.c@np.max(abs(X),axis=0)
   y=values(sp,idx[hi[idx]+GUARD>=crit[j]],X)
   same=same[y>=crit[j]]
  assert all(j in same for j in tt[np.all(h>=crit,axis=1)])
  groups=np.split(same,np.where(np.diff(same)>1)[0]+1) if len(same) else []
  rec=dict(model=c,key=key,n_S=len(ok[0]),n_C=len(ok[1]),n_SC=ab,n_all=len(same),components=len(groups),first_tick=int(same[0])if len(same)else -1,last_tick=int(same[-1])if len(same)else -1,max_spread_s=.005*np.ptp(peak[:,1]),equal_maximum_tick=bool(len(set(peak[:,1]))==1),M_joint=bool(np.any((r[5:8]>=.99).all(1))),U_joint=bool((r[0]>=.99).all()))
  for x in groups:
   coincident.append(dict(model=c,key=key,start=int(x[0]),end=int(x[-1]),n=len(x),start_s=m['start_s']+.005*x[0],end_s=m['start_s']+.005*x[-1]))
  hits.append(rec)
  if i%10==0:print(name,i+1,key,rec['n_all'],round(time.perf_counter()-start,2),flush=True)
 csvout(name+'_triggers.csv',report);csvout(name+'_overlap.csv',hits);csvout(name+'_joint_ticks.csv',coincident)
 print('finished',name,len(hits),sum(r['n_all']>0 for r in hits),'elapsed',round(time.perf_counter()-start,1),flush=True)
if __name__=='__main__':
 t=Target(sys.argv[1])
 for gp in sys.argv[2:]:study(t,gp)
