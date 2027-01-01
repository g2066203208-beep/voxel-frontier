"""Threshold sensitivity. A hit based on the increase over the gravity envelope
is stricter than one based on the total positive peak. Derive it only on
the already verified intersection and never treat an ineligible test as a hit.
"""
from synchronous90 import *
import pandas as pd
def test(model,gp):
 c=model.code;name=c+'_'+gp;rows=readcsv(name+'_joint_ticks.csv')if P(name+'_joint_ticks.csv').exists()else []
 ov={r['key']:r for r in readcsv(name+'_overlap.csv')}
 pool=Inputs([c],False)
 ref=np.array([sp.base[ids].max()for sp,ids in (model.sets[k]for k in targets)])
 data=[];frames=[];start=time.perf_counter()
 for i,key in enumerate(keys(gp)):
  met=definition(key);ticks=[];pt=ov[key]
  for r in rows:
   if r['key']==key:ticks.extend(range(int(r['start']),int(r['end'])+1))
  assert len(ticks)==int(pt['n_all'])==len(set(ticks))
  p=selection(c,key)[1][:,0]
  gain=p-ref
  cur=dict(case=c,key=key,eligible=bool(min(gain)>.0001),min_gain_MPa=min(gain))
  for j,k in enumerate(targets):
   cur[k+'_peak']=p[j];cur[k+'_gravity']=ref[j];cur[k+'_gain']=gain[j]
  top0=np.nan;top1=np.nan
  if len(ticks):
   eq,_=pool.get(met);Q=eq[c][0]
   x=np.ascontiguousarray(Q[:,ticks].T)
   actual=[]
   for j,k in enumerate(targets):
    sp,ids=model.sets[k];lim=sp.base+sp.c@np.max(abs(x),axis=0)
    use=ids[lim[ids]+GUARD>=p[j]*.99]
    y=values(sp,use,x)
    assert y.min()>=p[j]*.99-1e-7
    actual.append(y)
   a=np.stack(actual,axis=1)
   miss=1-a/p
   top0=float(np.min(miss.max(1)))
   top1=float(np.min(((p-a)/gain).max(1)))if cur['eligible']else np.nan
   for tick,line in zip(ticks,a):
    frames.append(dict(case=c,key=key,tick=tick,t_s=met['start_s']+.005*tick,**dict(zip(targets,line))))
  cur.update(total_deficit_if_le1=top0,gain_deficit_on_total_intersection=top1,hit_01=bool(top0<=.001),hit_05=bool(top0<=.005),hit_10=bool(len(ticks)),hit_gain01=bool(top1<=.001),hit_gain05=bool(top1<=.005),hit_gain10=bool(top1<=.01))
  data.append(cur)
  if i%12==0:print(c,gp,i+1,'elapsed',round(time.perf_counter()-start,2),flush=True)
 pdf=pd.DataFrame(data)
 pdf.to_csv(name+'_range.csv',index=False,lineterminator='\n');csvout(name+'_simultaneous.csv',frames)
 print(c,gp,'OK',len(data),len(frames),pdf[['eligible','hit_01','hit_05','hit_10','hit_gain01','hit_gain05','hit_gain10']].sum().to_list(),flush=True)
if __name__=='__main__':
 model=Target(sys.argv[1])
 for gp in sys.argv[2:]:test(model,gp)
