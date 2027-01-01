"""Summarise deterministic windows, preserving shared event, waveform and model identifiers.
Primary comparisons are between paired responses, not statistical estimates of design probability.
"""
import numpy as np,pandas as pd,sys
from pathlib import Path as P
from pack90 import archive
def read(c):return pd.read_csv(str(c)+'.csv',keep_default_na=False)
def write(data,dest):
 df=pd.DataFrame(data)
 df.to_csv(dest+'.csv',index=False,lineterminator='\n',float_format='%.12g')
 return df
def cases(c):
 x=read(c+'_all_cases');assert x.key.is_unique and len(x)==576
 return x.set_index('key',drop=False).rename_axis(None)
def caseset(a,more=True):
 e=a[a.category=='E'];w=a[a.category=='W'];b=a[a.category=='WE']
 assert (len(e),len(w),len(b))==(63,3,378)
 assert b.event.nunique()==14 and b.record.nunique()==21
 for tag,y in [('all_WE',b),('8E',e[e.deg==8]),('all_E',e),('wind',w)]:yield tag,y
 for gp,sub in b.groupby('wind'):yield gp+'_WE',sub
 if not more:return
 for deg in [6,7,8]:yield str(deg)+'_WE',b[b.deg==deg]
 for scen,group in b.groupby('scenario'):yield str(scen)+'_WE',group
 for count,group in b.groupby('shift_s'):yield str(count)+'s_WE',group
 for tag,y in [('all_WE',b),('8E',e[e.deg==8])]:
  d=y[y.record=='D05'].iloc[0].event
  assert set(y[y.event==d].record)=={'D05','F06','R04'}
  yield tag+'_no_D05_event',y[y.event!=d]
  yield tag+'_no_R05',y[y.record!='R05']
  for j,evt in enumerate(y.event.unique()):yield tag+'_drop_event_'+str(evt),y[y.event!=evt]
def study(prefix,models):
 a=cases('A90')
 combos=list(caseset(a))
 rows=[];rot=[];signs=[];rank=[];ex=[]
 for code in models:
  other=cases(code)
  assert set(a.index)==set(other.index)
  angle=pd.concat([read(code+'_'+g+'_angle')for g in ('E','W11','W25','W50')]).set_index('key')
  r=pd.concat([read(code+'_'+g+'_rotation')for g in ('E','W11','W25','W50')])
  x=read(prefix+'_effects')
  if code!='A90':
   effects=x[x['case']==code].set_index(['key','metric'])
   assert len(effects)==576*4
   for k in ['S','Ct','Fi','Fo']:
    assert np.max(abs(effects.xs(k,level='metric').delta_peak-(other[k]-a[k])))<1.e-6
  for label,group in combos:
   idx=group.index
   near=angle.loc[angle.index.intersection(idx)]
   if len(near) and len(near)==len(idx):
    for ind in ['top_time','ring_time','M_time','ring_fixed']:
     z=r[(r.indicator==ind)&r.key.isin(idx)].copy()
     assert z.key.nunique()==len(idx)==len(z)
     v=pd.to_numeric(z.amplitude_error_pct,errors='coerce').abs()
     L=z[[k+'_loss_pct'for k in ['S','Ct','Fi','Fo']]]
     row=dict(model=code,group=label,indicator=ind,n=len(z),under1_M=(z.loss_pct<=1).sum(),under1_all=z.four_within_1pct.sum(),median_miss_M=z.loss_pct.median(),max_miss_M=z.loss_pct.max(),max_miss_four=L.max().max(),one_tick=(abs(z.lag_s)<=.005001).sum(),max_lag=abs(z.lag_s).max(),median_fixed_abs=v.median()if v.count()else '',max_fixed_abs=v.max()if v.count()else '',
     median_outer_beam_pct=100*near.outer_beam_relative_L2.median(),median_area_beam_pct=100*near.area_beam_relative_L2.median(),outer_worse=(near.area_beam_relative_L2<near.outer_beam_relative_L2).sum(),max_area_miss_M=near.area_M_miss_pct.max(),max_outer_miss_M=near.outer_M_miss_pct.max())
     assert (L.max(axis=1)<=1.0000001).sum()==row['under1_all']
     rot.append(row)
   if code=='A90':continue
   row=dict(model=code,group=label,n=len(idx),events=len(set(group.event)-{''}),records=len(set(group.record)-{''}))
   for k in ['Ct','S','Fi','Fo','PT_MN','top_U_m','M_F','M_0455','Amax_mps2']:
    d=(other.loc[idx,k]-a.loc[idx,k]);rel=100*d/a.loc[idx,k]
    rows.append(dict(**row,quantity=k,below_zero=int((d<0).sum()),down_0001=(d<-.0001).sum(),up_0001=(d>.0001).sum(),down_01=(d<-.1).sum(),up_01=(d>.1).sum(),delta_min=d.min(),delta_median=d.median(),delta_max=d.max(),key_min=d.idxmin(),key_max=d.idxmax(),relmin_pct=rel.min(),relmed_pct=rel.median(),relmax_pct=rel.max()))
   z=effects.xs('Fo',level='metric').loc[idx].copy()
   z['vol_dmean']=pd.to_numeric(z['vol_dmean'],errors='raise')
   u=effects.xs('Ct',level='metric').loc[idx]
   for tol in [0.,1.e-4,.1]:
    opp=(z.vol_dmean< -tol)&(z.delta_peak>tol)
    neg=u.delta_peak< -tol
    rev=((z.delta_fixed< -tol)&(z.delta_peak>tol))|((z.delta_fixed>tol)&(z.delta_peak< -tol))
    signs.append(dict(**row,deadband_MPa=tol,mean_down=(z.vol_dmean< -tol).sum(),outer_up=(z.delta_peak>tol).sum(),mean_down_peak_up=opp.sum(),ct_down=neg.sum(),down_ct_up_outer=(neg&(z.delta_peak>tol)).sum(),three= (neg&opp).sum(),fixed_reverse=rev.sum(),up_event_count=len(set(group.loc[z.delta_peak>tol,'event'])-{''}),down_event_count=len(set(group.loc[z.delta_peak< -tol,'event'])-{''})))
   if label in ['wind','8E','all_WE']:
    for k in ['S','Ct','Fo','Fi']:
     q=a.loc[idx,k];q1=other.loc[idx,k]
     rank.append(dict(**row,metric=k,orig_max=q.max(),orig_key=q.idxmax(),variant_max=q1.max(),variant_key=q1.idxmax(),delta_envelope=q1.max()-q.max(),delta_envelope_pct=(q1.max()/q.max()-1)*100))
  if code=='A90':continue
  sig=read(prefix+'_sign')
  tables={b:read(b+'_all_peaks')for b in ['A90',code]}
  for it in sig[(sig.design==code)&(sig.category.isin(['E','WE','W']))&(sig['sample']=='time')&(sig.large_reversal==1)].itertuples():
   group={}
   for state,label in [('A90','before'),(code,'after')]:
    peak=tables[state]
    v=peak[(peak.key==it.key)&(peak.quantity==it.metric)]
    for dt in (it.dt_s,.005):
     q=v[v.dt_s==dt].iloc[0]
     assert abs(q.peak_MPa-getattr(it,('base'if label=='before'else 'variant')+('_read'if dt>.0051 else '')))<1e-5
     ex.append(dict(model=code,key=it.key,metric=it.metric,test_step=it.dt_s,geometry=label,dt=dt,peak=q.peak_MPa,t_s=q.absolute_s,ip=q.ip,element=q.element,delta=it.delta if dt==.005 else it.read_delta,below_1=it.both_le_1))
 for ext,table in [('paired',rows),('joint',signs),('rotation',rot),('envelope',rank),('sign_examples',ex)]:
  if len(table):write(table,prefix+'_review_'+ext)
 print(prefix,len(rows),len(signs),len(rot),len(rank),len(ex))
if __name__=='__main__':study(sys.argv[1],sys.argv[2:])
