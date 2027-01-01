"""Paired order comparisons and a 2x2 contact diagnostic. Standard Python only.
python -B check.py OUTPUT_DIRECTORY  (input archives stay beside this script)
"""
import json,math,hashlib,statistics as st,collections,io,csv,sys,gzip
from pathlib import Path as P
root=P(__file__).resolve().parent
out=P(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
sha=json.loads((root/'sources.json').read_bytes())['inputs']
def load(s):
 n=s+'.csv.gz';b=(root/n).read_bytes()
 assert hashlib.sha256(b).hexdigest()==sha[n]
 return list(csv.DictReader(io.StringIO(gzip.decompress(b).decode())))
def save(s,v):
 with (out/(s+'.csv')).open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.DictWriter(f,list(v[0]),lineterminator='\n');w.writeheader();w.writerows(v)
def groups(data,k):
 q=collections.defaultdict(list)
 for z in data:q[z[k]].append(z)
 return q
def near(x,y):assert abs(x-y)<1.e-7,(x,y)
mean=st.mean;med=st.median
cases={}
for r in load('vectors'):
 k=r['model'],r['key']
 q=cases.setdefault(k,{j:r[j]for j in ['model','key','category','wind','event','record','deg','shift_s']})
 full,low,m30,proj1,proj2,proj3=map(float,[r[x]for x in ('value','peak_pair','peak_30','at_peak_bending','at_peak_intermediate','at_peak_higher')])
 near(proj1+proj2+proj3,full)
 a=r['metric'];assert a not in q
 assert full>0 and low>0 and abs(proj1)<=low+1.e-7
 # The same-time projection differs from the peak of the retained modes.
 # Positive deficit denotes underprediction relative to the full 90-mode result.
 q[a]=full;q[a+'_2']=low;q[a+'_30']=m30
 q[a+'_deficit2_pct']=100*(full-low)/full
 q[a+'_deficit30_pct']=100*(full-m30)/full
 q[a+'_above2_projected_pct']=100*(proj2+proj3)/full
 q[a+'_timing_and_direction_pct']=100*(low-proj1)/full
 near(q[a+'_deficit2_pct'],q[a+'_above2_projected_pct']-q[a+'_timing_and_direction_pct'])
 q[a+'_time']=float(r['t_s'])
 if a=='MF':q['MF_at_U_loss_pct']=100*(1-float(r['at_top'])/full)
assert len(cases)==4*528
flag=[];stats=[];counts=[]
for r in cases.values():
 r['top_1_M_10']=int(abs(r['topU_deficit2_pct'])<=1 and r['MF_deficit2_pct']>10)
 r['top_1_M_abs10']=int(abs(r['topU_deficit2_pct'])<=1 and abs(r['MF_deficit2_pct'])>10)
 r['time_offset_s']=r['MF_time']-r['topU_time']
save('modal_records',list(cases.values()))
for model,G in groups(cases.values(),'model').items():
 V=groups(G,'category')
 assert len(V['WE'])==378 and len(V['E'])==21 and len(V['W'])==3
 for lab,rows in list(V.items())+list(groups(V['WE'],'wind').items())+list(groups(V['WE'],'deg').items()):
  s=dict(model=model,load=lab,n=len(rows))
  for a in ['topU','MF']:
   for N in ['2','30']:
    p=[r[a+'_deficit'+N+'_pct']for r in rows]
    j=a+'_'+N
    s[j+'_median_abs_pct']=med(map(abs,p));s[j+'_median_signed_pct']=med(p);s[j+'_min_pct']=min(p);s[j+'_max_pct']=max(p)
  s.update(M2_over=sum(t['MF_deficit2_pct']<-1e-7 for t in rows),M2_low_10=sum(t['MF_deficit2_pct']>10 for t in rows),M2_low_30=sum(t['MF_deficit2_pct']>30 for t in rows),U2_within_1=sum(abs(t['topU_deficit2_pct'])<=1 for t in rows),joint=sum(t['top_1_M_10'] for t in rows),M30_miss_1=sum(abs(t['MF_deficit30_pct'])>1 for t in rows),M30_miss_5=sum(abs(t['MF_deficit30_pct'])>5 for t in rows),both_positive_proj_lower_peak=sum(t['MF_above2_projected_pct']>0 and t['MF_deficit2_pct']<-1e-7 for t in rows))
  stats.append(s)
  if lab=='WE':
   for ux in [0.5,1,2,5]:
    f=[r for r in rows if abs(r['topU_deficit2_pct'])<=ux]
    for mx in [5,10,20,30]:
     j=[r for r in f if r['MF_deficit2_pct']>mx]
     ev=groups(rows,'event');assert len(ev)==14
     per=[mean(int(abs(r['topU_deficit2_pct'])<=ux and r['MF_deficit2_pct']>mx) for r in ev[e])for e in ev]
     counts.append(dict(model=model,U_max_abs_pct=ux,M_above_pct=mx,n=len(rows),eligible=len(f),joint=len(j),distinct_events=len({r['event']for r in j}),event_equal_pct=mean(per)*100,drop_one_event_low_pct=100*(sum(per)-max(per))/13,drop_one_event_high_pct=100*(sum(per)-min(per))/13))
save('modal_summary',stats);save('tolerances',counts)
G=[r for r in cases.values()if r['model']=='A90' and r['category']=='WE']
for what,f in [('maximum_shortfall',lambda r:r['MF_deficit2_pct']),('minimum_shortfall',lambda r:-r['MF_deficit2_pct']),('maximum30',lambda r:abs(r['MF_deficit30_pct']))]:
 z=max(G,key=f)
 print(what,z['key'],*[round(z[k],5)for k in ['topU','topU_2','MF','MF_2','MF_30','MF_above2_projected_pct','MF_timing_and_direction_pct','MF_deficit2_pct']])
for r in stats:
 if r['load']=='WE'or r['model']=='A90'and r['load']in ('E','W','W11','W25','W50'):print(r['model'],r['load'],*[round(r[k],4)for k in ['topU_2_median_abs_pct','MF_2_median_signed_pct','M2_over','U2_within_1','joint','MF_30_median_abs_pct','M30_miss_1','M30_miss_5','both_positive_proj_lower_peak']])
# Equally spaced contact node sampling. Point summaries are never interpreted as areas.
models=['elastic','original','finite_elastic','finite']
def contrast(q):
 e,p,E,P=[q[k]for k in models]
 return dict(small_elastic=e,small_plastic=p,large_elastic=E,large_plastic=P,plastic_small=p-e,plastic_large=P-E,geometry_elastic=E-e,geometry_plastic=P-p,interaction=P-E-p+e)
nt=load('bearing');ht=load('balance')
logs={(r['case'],int(r['frame'])):r for r in ht};assert len(logs)==80
node=collections.defaultdict(dict)
for r in nt:
 k=int(r['frame']),int(r['row']),r['node'];assert r['case']not in node[k]
 node[k][r['case']]=r
assert len(node)==5400
per=collections.defaultdict(list)
for (f,row,n),d in node.items():
 assert set(d)==set(models)and len({r['radius_m']for r in d.values()})==1
 for key in ['COPEN_mm','initial_pair_dy_mm','normal_mm','vertical_mm','flange_dy_mm','CPRESS_MPa']:
  if all(r[key]for r in d.values()):
   c=contrast({k:float(v[key])for k,v in d.items()})
   per[f,row,key].append(c)
agg=[]
for (f,row,key),u in sorted(per.items()):
 a={k:mean(v[k]for v in u)for k in u[0]}
 near(a['interaction'],a['plastic_large']-a['plastic_small'])
 agg.append(dict(frame=f,row=row,measure=key,n=len(u),**a,negative=sum(t['interaction']<0 for t in u),minimum=min(t['interaction']for t in u),maximum=max(t['interaction']for t in u)))
 if f==20 and row==6:print(key,len(u),*[round(a[k],6)for k in list(a)[:6]+['interaction']],sum(t['interaction']<0 for t in u))
save('contact_by_ring',agg)
interaction=[]
for f in range(1,21):
 step={m:float(logs[m,f]['step_fraction'])for m in models}
 assert max(step.values())-min(step.values())<1e-6
 for m in models:
  near(mean(r[dict(zip(models,['small_elastic','small_plastic','large_elastic','large_plastic']))[m]] for r in per[f,6,'COPEN_mm']),float(logs[m,f]['outer_mean_mm']))
 for k in ['max_mm','outer_mean_mm','ALLPD','ALLIE','CFN2','CAREA','force_weighted_radius_m','strand_mean_MPa','stabilization_to_internal_pct']:
  vals={m:logs[m,f][k]for m in models}
  if all(vals.values()):interaction.append(dict(frame=f,nominal_step_fraction=step['finite'],measure=k,**contrast({m:float(v)for m,v in vals.items()})))
save('contact_by_frame',interaction)
print('verified',len(agg),'paired summaries')

# Same window and identical wind signal, time extent and model on both sides.
# Remove the earthquake input, never shift the time origin or ignore a negative change.
pairs=[]
for (m,k),r in cases.items():
 if r['category']!='WE':continue
 ref=cases[m,r['wind']+'_ref_'+str(r['shift_s'])+'_'+r['record']]
 assert ref['category']=='ref' and ref['record']==r['record'] and ref['shift_s']==r['shift_s']
 c=dict(model=m,key=k,wind=r['wind'],record=r['record'],deg=r['deg'],event=r['event'],onset=r['shift_s'],wind_reference=ref['key'],wind_joint=ref['top_1_M_10'],both_joint=r['top_1_M_10'])
 for met in ['MF','topU']:
  for v in ['','_2','_30','_deficit2_pct','_deficit30_pct']:
   name=met+v;c['wind_'+name]=ref[name];c['combined_'+name]=r[name]
  c[met+'_diff_pct_points']=r[met+'_deficit2_pct']-ref[met+'_deficit2_pct']
  c[met+'_diff_abs_units']=(r[met]-r[met+'_2'])-(ref[met]-ref[met+'_2'])
 pairs.append(c)
save('paired_wind',pairs)
ag=[]
for m,data in groups(pairs,'model').items():
 assert len(set(z['wind_reference'] for z in data))==126
 assert all({x['deg']for x in y}==set('678')for y in groups(data,'wind_reference').values())
 for l,g in [('WE',data)]+list(groups(data,'wind').items())+list(groups(data,'deg').items()):
  x=dict(model=m,scope=l,n=len(g))
  for o in [0,1]:
   for b in [0,1]:x['wind%d_combined%d'%(o,b)]=sum((r['wind_joint'],r['both_joint'])==(o,b) for r in g)
  x['median_wind_M_shortfall_pct']=med(r['wind_MF_deficit2_pct']for r in g)
  x['median_combined_M_shortfall_pct']=med(r['combined_MF_deficit2_pct']for r in g)
  x['median_paired_shortfall_diff_pp']=med(r['MF_diff_pct_points']for r in g)
  x['shortfall_rise_gt5pp']=sum(r['MF_diff_pct_points']>5 for r in g)
  x['shortfall_drop_gt5pp']=sum(r['MF_diff_pct_points']<-5 for r in g)
  x['median_paired_gap_diff_MNm']=med(r['MF_diff_abs_units'] for r in g)
  ag.append(x)
  if m=='A90'or l=='WE':print(m,l,*(round(y,4)for y in list(x.values())[2:]))
save('paired_wind_summary',ag)
for m in ['S90','T90','B90']:
 a={x['key']for x in pairs if x['model']==m and x['both_joint']}
 b={x['key']for x in pairs if x['model']=='A90'and x['both_joint']}
 print('symmetric difference',m,len(a^b))
