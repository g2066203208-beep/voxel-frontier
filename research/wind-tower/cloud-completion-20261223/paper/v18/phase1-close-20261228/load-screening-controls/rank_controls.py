"""Reproduce phase-one control tables from the compact observations. No external libraries required.
Usage after extracting evidence.zip: python rank_controls.py . --verify
The solver times in events.csv and the two sample rates for 25 m/s are preserved verbatim.
"""
from pathlib import Path as P
from collections import Counter,defaultdict
from math import fsum,expm1,log,isfinite,isclose,sqrt
from itertools import combinations
from statistics import median
import csv,sys,io,hashlib,json
assert __debug__,'Run without -O to enforce verification'
def table(f):
 with f.open(encoding='utf-8-sig',newline='')as h:return list(csv.DictReader(h))
def emit(d,name,records):
 assert len(records)>0
 h=io.StringIO(newline='')
 w=csv.DictWriter(h,fieldnames=list(records[0]),lineterminator='\n')
 w.writeheader();w.writerows(records)
 out=d/(name+'.csv');data=h.getvalue().encode('utf-8-sig')
 if '--verify'in sys.argv:
  assert out.read_bytes()==data,'Mismatch: '+str(out)
 else:out.write_bytes(data)
def groups(rows,cols):
 z=defaultdict(list)
 for r in rows:z[tuple(r[c]for c in cols.split())].append(r)
 return sorted(z.items())
def close(x,y,tol=2e-8):
 assert isclose(float(x),float(y),rel_tol=tol,abs_tol=2e-7),(x,y)
def adverse(v):return (-1 if v['criterion']=='min'else 1)*float(v['value'])
def miss(top,candidate):
 # Signed adverse demand relative to |controlling response|, also valid for a positive minimum.
 p=100*(adverse(top)-adverse(candidate))/abs(float(top['value']))
 assert p>=-1e-8
 return max(p,0)
def order(rs):
 assert len({(e['metric'],e['unit'],e['criterion'],e['dt_s'],e['family'])for e in rs})==1
 return sorted(rs,key=lambda e:(-adverse(e),e['case']))
def union(rows,d):
 out=[]
 for (fam,key),vals in groups(rows,'family case'):
  m=sorted(set(x['metric']for x in vals))
  out.append(dict(family=fam,case=key,count=len(m),metrics='|'.join(m),first_time_s=min((float(x['time_global_s'])for x in vals if x['time_global_s']),default=''),last_time_s=max((float(x['time_global_s'])for x in vals if x['time_global_s']),default='')))
 emit(d,'control_union',out)
def rank(d,ev):
 controls=[];subset=[];support=[];ps=[]
 for (fam,metric),rr in groups(ev,'family metric'):
  if fam.startswith('parked_screen'):
   assert len(rr)==2
   c=next(r for r in rr if r['selection']=='controlling_magnitude')
   g=next(r for r in rr if r['selection']=='largest_gain')
   n=126 if fam=='parked_screen40'else 504
   ps.append(dict(family=fam,metric=metric,n_conditions=n,criterion=c['criterion'],unit=c['unit'],peak_case=c['case'],peak=c['value'],gain_at_peak_pct=c['change_pct'],gain_case=g['case'],value_at_largest_gain=g['value'],largest_gain_pct=g['change_pct'],lost_adverse_pct=miss(c,g)))
   controls.append(dict(**c,n=n,runner='',runner_value='',gap_pct=''))
   continue
  v=order(rr);one,two=v[:2]
  controls.append(dict(**one,n=len(rr),runner=two['case'],runner_value=two['value'],gap_pct=miss(one,two)))
  if fam in ('wind_common','static'):
   for (speed,),part in groups(rr,'speed'):
    win,runner=order(part)[:2];subset.append(dict(**win,n=len(part),runner=runner['case'],runner_value=runner['value'],gap_pct=miss(win,runner)))
  if fam in ('wind_common','wind25_fine','I8R_native','operating_screen'):
   # Leave out the controlling seed (both members) or the underlying event across all label rows.
   if fam.startswith('wind'):
    family=lambda x:(x['speed'],x['seed'])
   else:
    family=lambda x:(x['event_id'],)
   rest=[x for x in rr if family(x)!=family(one)];alt=order(rest)[0]
   assert len(rest)<len(rr)
   support.append(dict(family=fam,metric=metric,unit=one['unit'],case=one['case'],value=one['value'],drop_group='/'.join(family(one)),omit_n=len(rr)-len(rest),alt_case=alt['case'],alt_value=alt['value'],drop_pct=miss(one,alt)))
 # independent cross-check to the previous hazard decomposition
 for x in table(d/'seismic_event_deletion.csv'):
  if x['omitted_event']!='none':continue
  fam={'operating':'operating_screen','parked40':'parked_screen40','parked50':'parked_screen50'}[x['design']]
  c=next(t for t in controls if t['family']==fam and t['metric']==x['metric'])
  assert c['record']==x['control_record'] and c['case'].startswith(x['control_wind']) and c['n']==int(x['cells'])
  close(c['value'],x['maximum'])
 emit(d,'controls',controls);emit(d,'by_speed',subset);emit(d,'delete_block',support);emit(d,'peak_or_gain',ps);union(controls,d)
 return controls,subset
def paired(d):
 allp=table(d/'paired_fine.csv')+table(d/'response.csv')
 rows=[];q=[]
 for (speed,key),grp in groups(allp,'speed metric'):
  n=len(grp);u=int(float(speed));grp=sorted(grp,key=lambda x:int(x['idx']))
  assert (u==25 and 2<=n<=6)or (u==40 and n==2) or(u==50 and n==6)
  z=[log(abs(float(x['test'])/float(x['ref'])))for x in grp]
  dif=[100*expm1(a)for a in z]
  for a,x in zip(dif,grp):close(a,x['change_pct'],2e-6)
  gm=lambda a:100*expm1(fsum(a)/len(a))
  v=gm(z);loo=[gm(z[:i]+z[i+1:]) for i in range(n)]
  change={25:'NTM to ETM',40:'yaw -20 to +20 deg',50:'yaw -8 to +8 deg'}[u]
  assert len(set(x['dt_s']for x in grp))==1
  rows.append(dict(speed=u,contrast=change,metric=key,n=n,dt_s=grp[0]['dt_s'],gm_pct=v,median_pct=median(dif),lo_pct=min(dif),hi_pct=max(dif),positive=sum(g>0 for g in z),loo_lo_pct=min(loo),loo_hi_pct=max(loo),loo_same_sign=int(all(t*v>0 for t in loo)),max_shift_pp=max(abs(t-v)for t in loo)))
  if u==25:
   h=next(x for x in table(d/'effects_fine.csv')if x['metric']==key)
   close(h['gm_pct'],v);close(h['omit_min_pct'],min(loo));close(h['omit_max_pct'],max(loo))
  for x,a,t in zip(grp,dif,loo):
   q.append(dict(speed=u,contrast=change,metric=key,seed=x['idx'],ref=x['ref'],test=x['test'],paired_effect_pct=a,without_seed_pct=t))
 assert len(rows)==54
 emit(d,'effects',rows);emit(d,'effects_delete_seed',q)
def proxy(d,ev):
 inputs=table(d/'wind_inputs.csv')
 R={x['case']:x for x in inputs}
 assert len(R)==48
 out=[];sample=[]
 # A rank association within each wind class, never across turbine states, yaw signs or speeds.
 for (fam,speed,wind,yaw,metric),rr in groups([x for x in ev if x['family']in ['wind25_fine','wind_common']],'family speed wind_class yaw_deg metric'):
  n=len(rr)
  assert n==len(set(r['seed']for r in rr))
  ref='M0' if metric=='base_dM_MNm' else 'M112'
  X=lambda r:float(R[r['case']][ref])
  pairs=list(combinations(rr,2));c=sum((X(a)-X(b))*(adverse(a)-adverse(b))>0 for a,b in pairs)
  dis=sum((X(a)-X(b))*(adverse(a)-adverse(b))<0 for a,b in pairs)
  tx=sum(X(a)==X(b)for a,b in pairs)
  ty=sum(adverse(a)==adverse(b)for a,b in pairs)
  denom=sqrt((len(pairs)-tx)*(len(pairs)-ty))
  tau=(c-dis)/denom if denom and n>2 else ''
  rr=order(rr);a=rr[0];b=max(rr,key=X)
  out.append(dict(family=fam,speed=speed,wind=wind,yaw=yaw,metric=metric,n=n,proxy=ref,
   input_max_case=b['case'],input_max_MNm=X(b),response_here=b['value'],response_max_case=a['case'],input_at_response_case_MNm=X(a),response_max=a['value'],unit=a['unit'],miss_pct=miss(a,b),same=int(a['case']==b['case']),concordant=c,discordant=dis,tau_b=tau))
  for i,v in enumerate(rr):
   sample.append(dict(family=fam,speed=speed,wind=wind,yaw=yaw,metric=metric,case=v['case'],input_MNm=X(v),response=v['value'],rank_response=1+sum(adverse(w)>adverse(v) for w in rr),rank_input=1+sum(X(w)>X(v)for w in rr)))
 emit(d,'proxy_test',out);emit(d,'rank_pairs',sample)
def check_times(d,ev):
 q=[];w=[]
 for (k,),rr in groups([x for x in ev if x['family']=='wind25_fine'],'case'):
  other={x['metric']:x for x in ev if x['family']=='wind_common'and x['case']==k}
  for v in rr:
   m=v['metric'];r=other[m]
   if m=='base_dM_MNm':continue
   err=(adverse(v)-adverse(r))/abs(float(v['value']))*100
   assert err>=-1e-6,(k,m,err)
   q.append(dict(case=k,metric=m,common=r['value'],common_s=r['time_global_s'],fine=v['value'],fine_s=v['time_global_s'],common_dt=r['dt_s'],fine_dt=v['dt_s'],loss_pct=max(0,err),common_location=r['location'],fine_location=v['location']))
  z={x['metric']:float(x['time_global_s']) for x in rr}
  vs=next(x for x in table(d/'time_selection.csv')if k in [x['ref_key'],x['test_key']]and x['sample']=='top_ring_displacement')
  tag='ref' if vs['ref_key']==k else 'test'
  m=float(next(x for x in rr if x['metric']=='FL_dM_MNm')['value'])
  close(vs[tag+'_missed_pct'],(1-float(vs[tag+'_MNm'])/m)*100)
  w.append(dict(case=k,wind=rr[0]['wind_class'],seed=rr[0]['seed'],U158_peak_s=z['U158_m'],FL_peak_s=z['FL_dM_MNm'],FL_minus_U_s=z['FL_dM_MNm']-z['U158_m'],M_at_U=vs[tag+'_MNm'],M_peak=m,miss_pct=vs[tag+'_missed_pct'],C31_peak_s=z['C31_dM_MNm'],S01_peak_s=z['S01_dM_MNm'],inner_peak_s=z['inner_VM_MPa'],outer_peak_s=z['outer_VM_MPa']))
 emit(d,'timing',w);emit(d,'time_grid_comparison',q)
def main(d):
 ev=table(d/'events.csv')
 files={f['source']:f['sha256']for f in table(d/'sources.csv')}
 assert all(x['source']in files and isfinite(float(x['value']))for x in ev)
 assert len(ev)==len({(x['family'],x['case'],x['metric'],x['selection'])for x in ev})
 freq=Counter(v['family'] for v in ev)
 n=freq['wind25_fine']//36
 assert freq==Counter(wind_common=(16+2*n)*18,wind25_fine=36*n,I8R_native=210,operating_native=36,operating_screen=105,static=64,parked_screen40=42,parked_screen50=42)
 for e in ev:
  if e['family']=='static':
   assert e['time_global_s']==e['dt_s']=='' and 'mps2'not in e['metric']
  else:
   assert float(e['time_global_s'])>=0 and float(e['dt_s'])>0
   if e['onset_s']:close(float(e['time_global_s'])-float(e['onset_s']),e['time_from_onset_s'])
 cc,ss=rank(d,ev)
 assert len(cc)==18+18+30+18+5+16+42
 paired(d);proxy(d,ev);check_times(d,ev)
 print(f'Verified {n} matched 25 m/s seed pairs, {len(ev)} observations, {len(cc)} controls. Source digests {len(files)}.')
if __name__=='__main__':
 main(P(sys.argv[1]))
