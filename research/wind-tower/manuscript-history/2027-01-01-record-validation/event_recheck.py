"""Post-hoc sensitivity of two thesis findings to event weights and readout criteria.
Run in a clean output directory: python event_recheck.py PATH_TO_RECORD_VALIDATION OUTPUT
Standard library only. Never edits solver source data.
"""
from pathlib import Path
import csv,sys,json,hashlib,statistics as st, itertools,math
from collections import defaultdict
src=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
files={}
def read(n):
 p=src/(n+'.csv')
 files[p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
 with p.open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def write(n,l):
 p=out/('events_'+n+'.csv')
 with p.open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(l[0]),lineterminator='\n');w.writeheader();w.writerows(l)
def group(lst,key):
 g=defaultdict(list)
 for r in lst:g[r[key]].append(r)
 return g
def near(a,b):assert math.isclose(a,b,abs_tol=1e-7,rel_tol=1e-7),(a,b)
times=[x for x in read('A90_four_readings')if x['category']=='WE'and x['method']in('topU','C31_rotation','MF')]
cases=group(times,'key');assert len(cases)==378
events=sorted({x['event']for x in times});assert len(events)==14
ev={}
for k,rows in cases.items():
 assert len(rows)==3 and {x['method']for x in rows}=={'topU','C31_rotation','MF'}
 for x in rows:
  assert x['eligible']=='True' and x['event']
  assert ev.setdefault(x['record'],x['event'])==x['event']
  for basis in ['total','gain']:
   near(max(float(x[y+'_'+basis])for y in ['S','Ct','Fi','Fo']),float(x[basis+'_max_pct']))
assert len(ev)==21
calcs=[];sub=[]
for basis,limit in itertools.product(['total','gain'],[0.1,0.5,1]):
 for wind in ['ALL','W11','W25','W50']:
  rel=[x for x in times if wind=='ALL'or x['wind']==wind]
  by=group(rel,'event')
  assert len(by)==14
  def summarize(g):
   z=group(g,'method')
   ok={c:{x['key']for x in a if float(x[basis+'_max_pct'])<=limit+1e-9}for c,a in z.items()}
   n=len(z['topU'])
   u,r,m=ok['topU'],ok['C31_rotation'],ok['MF']
   return dict(n=n,top=len(u),rotation=len(r),moment=len(m),rotation_vs_moment_both=len(r&m),rotation_only=len(r-m),moment_only=len(m-r),rotation_over_top_pp=100*(len(r)-len(u))/n)
  y=summarize(rel);l=[]
  for e in events:
   item=dict(basis=basis,limit_pct=limit,wind=wind,event=e,**summarize(by[e]));sub.append(item);l.append(item)
  q=dict(basis=basis,limit_pct=limit,wind=wind,**y)
  for name in ['top','rotation','moment']:
   q[name+'_event_pct']=st.mean(100*v[name]/v['n'] for v in l)
  d=[v['rotation_over_top_pp']for v in l]
  q.update(events_better=sum(t>0 for t in d),events_tied=sum(t==0 for t in d),events_worse=sum(t<0 for t in d),
           drop_event_min_pp=min((sum(d)-t)/13 for t in d),drop_event_max_pp=max((sum(d)-t)/13 for t in d))
  calcs.append(q)
  if basis=='total'and limit==1 and wind=='ALL':assert (y['top'],y['rotation'],y['moment'],y['rotation_vs_moment_both'])==(18,319,319,318)
write('readout',calcs);write('readout_detail',sub)
# Magnitude of simultaneous under-reading for each component, in percent of its own peak.
severity=[]
for wind in ['ALL','W11','W25','W50']:
 for how in ['topU','C31_rotation','MF']:
  a=[x for x in times if (wind=='ALL'or x['wind']==wind)and x['method']==how]
  for measure in ['total_max_pct','S_total','Ct_total','Fi_total','Fo_total']:
   z=[float(x[measure])for x in a]
   severity.append(dict(wind=wind,method=how,measure=measure,n=len(z),median_pct=st.median(z),q90_pct=st.quantiles(z,n=10,method='inclusive')[-1],max_pct=max(z),largest_key=a[z.index(max(z))]['key'],over_1=sum(v>1 for v in z),over_5=sum(v>5 for v in z),over_10=sum(v>10 for v in z)))
write('deficit',severity)
# Collapsing each earthquake's records before taking the ratio of the means.
grid=read('grid_pairs')
for r in grid:
 r['event']=ev[r['record']]
 near(float(r['zone_outer_loc_total']),sum(float(r['zone_outer_loc_'+s])for s in ['PT','G','dyn']))
 near(float(r['C22avg_diff']),sum(float(r['zone_'+s])for s in ['outer_fit_total','outer_loc_total','space','time']))
levels=[];summary=[]
for pair,g in group(grid,'pair').items():
 by=group(g,'event')
 assert len(by)==14 and len(g)==21 and set(r['record']for r in g)==set(ev)
 def sums(rs):
  per=lambda c:st.mean(float(r[c])for r in rs)
  return dict(local=per('zone_outer_loc_total'),prestress=per('zone_outer_loc_PT'),gravity=per('zone_outer_loc_G'),dynamic=per('zone_outer_loc_dyn'),nominal=per('zone_outer_fit_total'),regional_peak=per('C22avg_diff'),principal_peak=per('Ct_diff'),flange_peak=per('Fo_diff'))
 per_event=[]
 for e in events:
  o=dict(pair=pair,event=e,records=len(by[e]),**sums(by[e]))
  levels.append(o);per_event.append(o)
 def fraction(rs):
  return 100*sum(x['prestress'] for x in rs)/sum(x['local']for x in rs)
 a=sums(g);u=[fraction([x for x in per_event if x['event']!=e])for e in events]
 q=dict(pair=pair,record_count=len(g),earthquake_count=len(events),mean_local=a['local'],mean_prestress=a['prestress'],record_fraction_pct=fraction([a]),event_fraction_pct=fraction(per_event),drop_event_low_pct=min(u),drop_event_high_pct=max(u),negative_local_events=sum(x['local']<0 for x in per_event),negative_prestress_events=sum(x['prestress']<0 for x in per_event),min_relief_pct=min(-100*float(x['C22avg_diff'])/float(x['C22avg_0'])for x in g),max_relief_pct=max(-100*float(x['C22avg_diff'])/float(x['C22avg_0'])for x in g),median_relief_pct=st.median(-100*float(x['C22avg_diff'])/float(x['C22avg_0'])for x in g),principal_drop=sum(float(x['Ct_diff'])<0 for x in g),regional_drop=sum(float(x['C22avg_diff'])<0 for x in g),outer_increase=sum(float(x['Fo_diff'])>0 for x in g))
 summary.append(q)
write('prestress',summary);write('prestress_detail',levels)
matches=[x for x in read('final_match_readings')if x['designs'].count('+')==1]
conf=[]
for pair,rows in group(matches,'designs').items():
 keys=group(rows,'key')
 assert all(len(rr)==4 for rr in keys.values())
 for threshold in (.0001,.1,.5,1):
  wrong=[x for x in rows if float(x['same_time_delta'])*float(x['correct_delta'])<0 and min(abs(float(x[p]))for p in ['same_time_delta','correct_delta'])>threshold]
  conf.append(dict(pair=pair,report_cutoff_MPa=threshold,eligible=len(keys),windows_with_opposite=len({x['key']for x in wrong}),events_with_opposite=len({x['event']for x in wrong}),max_abs_true_change_MPa=max((abs(float(x['correct_delta']))for x in wrong),default=''),**{c:sum(x['component']==c for x in wrong)for c in ['S','Fi','Fo','Ct']}))
write('differences',conf)
(out/'events_sources.json').write_text(json.dumps(files,indent=1)+'\n',encoding='utf8')
print('events',len(events),'records',len(ev),'windows',len(cases),'grids',len(summary))