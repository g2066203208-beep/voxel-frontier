from pathlib import Path as P
import csv, json, math, hashlib, itertools
from statistics import fmean
D=P(__file__).resolve().parent
W=D.parent.parent
A=W/'advisory_audit_20261227'
E=D.parent/'eq_review'
J=W/'paper_v18_20261227/ms_review/manuscript.json'
files={}
def fetch(p):
 files[p.relative_to(W).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
 with p.open(encoding='utf-8-sig',newline='')as f:
  return json.load(f) if p.suffix=='.json' else list(csv.DictReader(f))
def dump(n,z):
 with (D/n).open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.DictWriter(f,fieldnames=z[0].keys());w.writeheader();w.writerows(z)
def fp(x):return round(x,8)

assert D.name=='code_basis'
blocks={b['id']:b for c in fetch(J)['chapters']if c['id']=='03'for b in c['blocks']}
records=fetch(E/'cases63.csv');gains={r['scenario']:r for r in fetch(E/'levels9.csv')}
s=fetch(W/'package/modal_spectra630.csv');ten=fetch(A/'spectral_columns.csv');m=fetch(A/'mode30.csv')
assert len(ten)==10 and len(s)==630 and len(gains)==9 and len(records)==63
assert {r['status'] for r in records}=={'HOLD_RESEARCH_CANDIDATE'}
scs=[f'I{i}{w}'for i in (6,7,8)for w in 'FDR']
mp={s[0]+s[1]+{'多遇':'F','设防':'D','罕遇':'R'}[s[2]]:(s[3],s[4],s[5])for s in [('I',z[0][0],*z[1:])for z in blocks['r52-site-tab']['rows'][1:]]}
assert set(mp)==set(scs)==set(gains)
def project_target(t,am,tg):
 assert .1<=t<=10
 if t<=tg:y=1.
 elif t<=5*tg:y=(tg/t)**.9
 elif t<=6:y=5**(-.9)-.02*(t-5*tg)
 else:y=(5**(-.9)-.02*(6-5*tg))*6/t
 return y*am*9.80665
Z=[];summary=[];modes=[int(x['A100_mode'])for x in ten]
assert modes==[1,2,4,6,7,9,10,14,16,19]
for sc in scs:
 z=[r for r in s if r['scenario']==sc]
 assert {r['case_id']for r in z}=={r['case_id']for r in records if r['case_id'].startswith('NEW21_'+sc)}
 per=sorted({float(r['period_s'])for r in z},reverse=True)
 assert len(per)==10
 source=list(map(float,mp[sc]))
 assert abs(float(gains[sc]['target_axis_mps2'])-source[0])<=5.01e-7
 group=[]
 for k,t in zip(modes,per):
  assert abs(t-float(m[k-1]['T_s']))<1e-8
  v=[r for r in z if float(r['period_s'])==t]
  assert len(v)==len({r['case_id']for r in v})==7
  target=project_target(t,*source[1:])
  assert max(abs(target-float(r['target_Tminus1']))for r in v)<1.e-9
  x,y,r50=[fmean(float(r[f])for r in v)/target for f in ('PSA_X','PSA_Z','RotD50_global')]
  within=lambda r:.8<=r<=1.2
  rec=dict(scenario=sc,A100_mode=k,T_s=t,target_mps2=fp(target),mean_X_over_target=fp(x),mean_Z_over_target=fp(y),mean_RotD50_over_target=fp(r50),X_check=int(within(x)),Z_check=int(within(y)),RotD50_check=int(within(r50)),axis_larger_over_smaller=fp(max(x,y)/min(x,y)),any_common_target_feasible=int(max(x,y)/min(x,y)<=1.5))
  Z.append(rec);group.append((k,t,x,y,r50))
 def worst(j):return 100*max(abs(r[j]-1)for r in group)
 for j,k in [(2,'X'),(3,'Z'),(4,'RotD50')]:
  assert abs(float(gains[sc][k+'_err_pct'])-worst(j))<1e-5
 v=[r[j]for r in group for j in (2,3)]
 g_min=.8/min(v);g_max=1.2/max(v)
 bad=lambda j:','.join(str(r[0])for r in group if abs(r[j]-1)>.2)
 bad_short=sorted({r[0]for r in group for j in (2,3)if r[1]<=6 and abs(r[j]-1)>.2})
 bad_ratio=sorted({r[0]for r in group if max(r[2:4])/min(r[2:4])>1.5})
 ok=int(max(worst(2),worst(3))<=20)
 assert ok==int(gains[sc]['both_axes_within_20pct'])
 assert ok==int(not bad_short)
 summary.append(dict(scenario=sc,X_max_error_pct=fp(worst(2)),Z_max_error_pct=fp(worst(3)),RotD50_max_error_pct=fp(worst(4)),both_axes=ok,X_out_modes=bad(2),Z_out_modes=bad(3),out_modes_at_or_below_6s=','.join(map(str,bad_short)),incompatible_at_any_common_target=','.join(map(str,bad_ratio)),diagnostic_uniform_multiplier_lower=fp(g_min),diagnostic_uniform_multiplier_upper=fp(g_max),uniform_multiplier_exists=int(g_min<=g_max),can_preserve_PGA_and_pass=ok))
assert sum(x['both_axes']for x in summary)==4
assert [x['scenario']for x in summary if not x['uniform_multiplier_exists']]==['I6R','I7R','I8R']
dump('periods90.csv',Z);dump('fixed_axes9.csv',summary)
print('9 suites; 630 records x periods; joint X/Z at 10 points:',sum(r['both_axes']for r in summary))
# Probability examples use sample proportions, with no weighting of input histories.
bands=blocks['s3-prob-tab']['rows'][1:];N=sum(int(r[1])for r in bands)
assert N==184080
rates=[-math.log1p(-q)/50 for q in (.632,.10,.02)]
p20=lambda r:100*(-math.expm1(-20*r))
P20=[]
for z in bands:
 q=int(z[1])/N
 j=[p20(r*q) for r in rates]
 assert all(abs(v-float(t))<5.1e-5 for v,t in zip(j,z[3:6]))
 P20.append(dict(speed_bin=z[0],n_hours=z[1],total_hours=N,q_pct=fp(q*100),F_or_above_20yr_pct=fp(j[0]),D_or_above_20yr_pct=fp(j[1]),R_or_above_20yr_pct=fp(j[2]),D_to_R_exclusive_20yr_pct=fp(p20((rates[1]-rates[2])*q)),D_to_R_single_event_weight_pct=fp(q*100*(rates[1]-rates[2])/rates[0])))
dump('conditional_examples.csv',P20)
print('20y wind only maximum-bin examples in percent',[round((1.-(1.-1./t)**20)*100,2)for t in (5,10,20)])
print('9 to 12 m/s example',P20[2])
print('30-mode cumulative reported effective mass / model mass X,Z',m[29]['sum_X_over_printed_total'],m[29]['sum_Z_over_printed_total'])
dump('source_sha256.csv',[{'source':k,'sha256':v}for k,v in files.items()])

# Alternate amplitude convention is a dimensional diagnostic only, no new input or reclassification.
alt=[]
for sc in ('I6D','I7D','I8D'):
 x=[item for item in Z if item['scenario']==sc]
 ref=float(gains[sc]['target_axis_mps2'])
 reference={'I6D':.5,'I7D':1.,'I8D':2.}[sc]
 gain=reference/ref
 v=[z[k]*gain for z in x for k in ('mean_X_over_target','mean_Z_over_target')]
 alt.append(dict(scenario=sc,original_axis_mps2=ref,alternative_reference_mps2=reference,ratio=fp(gain),max_error_percent_for_amplitude_only=fp(100*max(abs(t-1)for t in v)),within20_for_amplitude_only=int(min(v)>=.8 and max(v)<=1.2),applied='no'))
dump('amplitude_diagnostic.csv',alt)
assert [a['within20_for_amplitude_only']for a in alt]==[1,0,0]
print('Counterfactual with unchanged research spectrum and alternative D-label peak convention, no changes applied:',[a['max_error_percent_for_amplitude_only']for a in alt])
