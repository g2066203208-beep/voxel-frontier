"""Check and tabulate the finite differences in the predeclared four-wall study.
Signs, small differences and absolute window envelopes kept separate. MPa.
Run after effect90.py all A90 S90 B90 T90. No independent-event inference.
"""
from pathlib import Path as P
import csv,math,statistics as st,collections,json
import numpy as np
codes=('A90','S90','B90','T90')
metrics=('S','Fi','Fo','Ct')
def read(n):
 with P(n+'.csv').open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def save(n,rows):
 with P(n+'.csv').open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.DictWriter(f,rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
def get(f):return {r['key']:r for r in read(f)}
def cls(x,d):return 1 if x>d else -1 if x< -d else 0
def statistics(group,label,m):
 def v(k):return np.array([r[k]for r in group],float)
 assert len(set(r['key'] for r in group))==len(group)
 n=len(group)
 out={'group':label,'region':m,'n':n}
 for z in ['steel','concrete','additive','combined','interaction','fixed','spatial','timing','combined_vs_steel','combined_vs_concrete']:
  t=v(z)
  out.update({z+'_median':float(np.median(t)),z+'_mean':float(t.mean()),z+'_min':float(t.min()),z+'_max':float(t.max()),z+'_increase':int(sum(t>.0001)),z+'_decrease':int(sum(t<-.0001)),z+'_increase_tenth':int(sum(t>.1)),z+'_decrease_tenth':int(sum(t<-.1))})
 for col,d in [('tight',.0001),('tenth',.1)]:
  a=[cls(r['additive'],d) for r in group];c=[cls(r['combined'],d)for r in group]
  out[col+'_opposite']=sum(u*w<0 for u,w in zip(a,c))
  out[col+'_class_change']=sum(u!=w for u,w in zip(a,c))
  out[col+'_larger_abs_interaction']=sum(abs(r['interaction'])>d for r in group)
 yy=abs(v('interaction'))
 out['median_abs_interaction']=float(np.median(yy))
 out['p95_abs_interaction']=float(np.percentile(yy,95))
 out['max_abs_interaction']=float(yy.max())
 out['largest_key']=group[int(np.argmax(yy))]['key']
 for delta in ['steel','concrete','combined']:
  out[delta+'_peak_difference']=max(v('original')+v(delta))-max(v('original'))
  out[delta+'_control']=group[int(np.argmax(v('original')+v(delta)))]['key']
 out['original_control']=group[int(np.argmax(v('original')))]['key']
 out['original_max']=float(max(v('original')))
 return out
def main(ident='S90B90T90_all'):
 c=[get(a+'_all_cases')for a in codes]
 assert len(c[0])==576 and all(set(t)==set(c[0])for t in c)
 pair={(r['key'],r['metric']):r for r in read(ident+'_factorial')}
 contrib={(r['key'],r['metric'],r['case']):r for r in read(ident+'_effects')}
 assert len(pair)==2304 and len(contrib)==6912
 rows=[];close=0.
 for h,r in c[0].items():
  for a in c[1:]:
   assert all(a[h][x]==r[x] for x in ('wind','record','event','start_s','n','deg','category'))
  for g in metrics:
   f=lambda k:float(pair[h,g][k])
   da,ds,db,dt=[float(z[h][g])for z in c]
   s=ds-da;b=db-da;t=dt-da;delta=t-s-b
   sign=(-1,-1,1)
   compare=[contrib[h,g,k]for k in codes[1:]]
   def d(key):return sum(y*float(u[key])for y,u in zip(sign,compare))
   fixed=d('delta_fixed');space=d('space_first');time=d('time_after_space')
   time2=d('time_first');space2=d('space_after_time')
   tests=[delta-f('interaction'),dt-f('SC'),ds-f('S'),db-f('C'),t-f('joint_delta'),s+b-f('sum_delta'),delta-fixed-space-time,delta-fixed-time2-space2,fixed-f('interaction_fixed'),space-f('interaction_space'),time-f('interaction_time')]
   close=max(close,max(abs(z)for z in tests))
   assert close<8.e-6,(h,g,tests)
   if r['category']not in ('W','E','WE'):continue
   rows.append(dict(category=r['category'],region=g,key=h,event=r['event'],record=r['record'],wind=r['wind'],deg=r['deg'],shift=r['shift_s'],
     original=da,steel=s,concrete=b,additive=s+b,combined=t,interaction=delta,fixed=fixed,spatial=space,timing=time,alternate_time=time2,
     alternate_space=space2,combined_vs_steel=dt-ds,combined_vs_concrete=dt-db))
 assert len(rows)==1776
 save('factor_cases',rows)
 categories=['W','E','WE','W11_WE','W25_WE','W50_WE','without_R05','30_WE','300_WE']
 allout=[];omit=[];wins=[]
 events=sorted({r['event']for r in rows if r['event']})
 assert len(events)==14
 for g in metrics:
  gg=[r for r in rows if r['region']==g]
  we=[r for r in gg if r['category']=='WE']
  groups={cat:[r for r in gg if r['category']==cat]for cat in categories[:3]}
  for w in ('W11','W25','W50'):groups[w+'_WE']=[r for r in we if r['wind']==w]
  groups['without_R05']=[r for r in we if r['record']!='R05']
  for v in (30,300):groups[str(v)+'_WE']=[r for r in we if float(r['shift'])==v]
  assert [len(groups[n])for n in categories]==[3,63,378,126,126,126,360,189,189]
  allout.extend(statistics(groups[t],t,g)for t in categories)
  for event in events:
   ys=[r for r in we if r['event']!=event]
   omit.append(statistics(ys,event,g))
 # Does the double modification alleviate both walls without a detectable penalty
 # on either flange region? No weighting across steel and concrete is introduced.
 for cat in ('W','E','WE'):
  ids=[h for h,r in c[0].items()if r['category']==cat]
  z={(r['key'],r['region']):r for r in rows}
  for d in (.0001,.1):
   for method in ('steel','concrete','combined'):
    count=collections.Counter()
    for h in ids:
     v=[z[h,g][method]for g in metrics]
     raw=[cls(s,d)for s in v]
     count['both_sides_drop']+=int(raw[0]==raw[3]==-1)
     count['either_flange_rises']+=int(max(raw[1:3])>0)
     count['both_sides_drop_plus_outer_up']+=int(raw[0]==raw[3]==-1 and raw[2]==1)
     count['neither_flange_increases_either_side_improves']+=int(max(raw)<=0 and min(raw[0],raw[3])<0)
     count['all_four_lower']+=int(max(raw)<0)
     count['any_increase']+=int(max(raw)>0)
    wins.append(dict(method=method,category=cat,tolerance=d,n=len(ids),**dict(count)))
 save('factor_summary',allout);save('factor_without_event',omit);save('factor_tradeoff',wins)
 meta=dict(numeric_checks=4*len(c[0]),max_difference_MPa=close,
     common_windows=444,omitted_events=len(events),envelopes_evaluated_separately=True)
 P('factor_check.json').write_text(json.dumps(meta,indent=1)+'\n',encoding='utf-8')
 for q in allout:
  if q['group']=='WE':
   print(q['region'],*[round(float(q[k]),6)for k in ('steel_median','concrete_median','combined_median','combined_increase','combined_increase_tenth','median_abs_interaction','p95_abs_interaction','max_abs_interaction','tight_opposite','tenth_opposite')],q['largest_key'])
 print(meta)
if __name__=='__main__':main()
