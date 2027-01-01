"""Dense, spatially complete time series for the illustrative intervals."""
from synchronous90 import *
def chart_data(code,ranges):
 model=Target(code);pool=Inputs([code],False)
 for key,lo,hi in ranges:
  meta=definition(key);a=meta['start_s']
  dest=P(code+'_'+key+'_curves.csv')
  times=np.arange(round((lo-a)*200),round((hi-a)*200)+1)
  if dest.exists():
   assert len(readcsv(dest))==len(times)
   print('exists',dest,flush=True);continue
  eq,_=pool.get(meta);q=eq[code][0][:,times];h=np.ascontiguousarray(q.T)
  maxv=selection(code,key)[1][:,0]
  arr=[]
  for j,k in enumerate(targets):
   sp,ids=model.sets[k]
   # Lower bound from fixed high-demand points followed by conservative full-interval bound.
   peaks=selection(code,key)[1]
   seed=np.unique(np.r_[int(peaks[j,2]),ids[np.argsort(-sp.base[ids])[:25]]])
   lo=values(sp,seed,h)
   hi=sp.base+sp.c@np.max(abs(h),axis=0)
   kept=ids[hi[ids]+GUARD>=lo.min()]
   val=values(sp,kept,h)
   assert np.all(val<=maxv[j]+3e-6)
   ref=sp.base[ids].max()
   arr.append((val,maxv[j],ref))
   print(key,k,len(kept),len(times),flush=True)
  P90=np.load(code+'_operators.npz')
  top=np.linalg.norm(P90['U'][:,-1,:].T@q,axis=0)
  moment=np.linalg.norm(P90['M'][:,146,1:].T@q,axis=0)
  out=[]
  for i,t in enumerate(times):
   row=dict(model=code,key=key,time_s=a+t*.005,tick=t,top_U_m=top[i],MF_MNm=moment[i])
   for k,(vec,v,g)in zip(targets,arr):
    row[k+'_MPa']=vec[i];row[k+'_total']=vec[i]/v
    row[k+'_gain']=(vec[i]-g)/(v-g) if v>g+.0001 else np.nan
   out.append(row)
  csvout(dest,out)
  print('saved',dest,flush=True)
if __name__=='__main__':chart_data('A90',[('E_8R02',63.6,64.5),('E_8R06',24.0,27.1)])
