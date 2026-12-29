# -*- coding: utf-8 -*-
"""Recalculate occurrence, pressure ratios, and the same-time sectional resultant from exported histories, with no solver."""
from pathlib import Path
import math,csv,json,hashlib,sys,re
from collections import defaultdict
D=Path(__file__).resolve().parent
src=Path(sys.argv[1]) if len(sys.argv)>1 else D
out=D/'coefficient_evidence'
out.mkdir(exist_ok=True)
def rows(p):
 with open(p,encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
def save(f,rs):
 with (out/f).open('w',encoding='utf-8-sig',newline='') as stream:
  a=csv.DictWriter(stream,fieldnames=list(rs[0]));a.writeheader();a.writerows(rs)
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
bins=rows(D/'era5-wind-bins.csv');N=sum(int(q['hours']) for q in bins);assert N==184080
assert sum(int(b['hours']) for b in bins if 9<=float(b['bin_lower_mps'])<12)==10311
def quantile(x):
 k=0
 for r in bins:
  n=int(r['hours'])
  if n>0 and k+n>=x*N:
   lo,hi=map(float,(r['bin_lower_mps'],r['bin_upper_mps_exclusive']))
   return lo+(hi-lo)*(x*N-k)/n
  k+=n
 raise ValueError(x)
def inv(lam,p,T):
 return 1 + math.log1p((1-p)*math.expm1(-lam*T))/(lam*T)
rates=[-math.log1p(-p)/50 for p in (0.632,0.1,0.02)]+[0.0]
factors=[];freq=[];prob=[];q=10311/N;T=20
for label,l,r in zip(('F_to_D','D_to_R','R_and_above'),rates,rates[1:]):
 lam=l-r
 for p in [.9,.95,.99]:
  x=inv(lam,p,T);u=quantile(x);c=(u/11.4)**2
  chk=(math.exp(-T*lam*(1-x))-math.exp(-T*lam))/(-math.expm1(-T*lam))
  assert abs(chk-p)<2e-12
  factors.append(dict(event_band=label,coverage=p,event_rate=lam,CDF=x,wind_m_s=u,pressure_ratio=c,reference_m_s=11.4))
 prob.append(dict(band=label,wind_bin='9_to_12',hourly_share=q,at_or_above_threshold_in_20_years=-math.expm1(-T*q*l),exclusive_in_20_years=-math.expm1(-T*q*lam),joint_weight_given_event_above_F=q*lam/rates[0]))
for t in (5,10,20):freq.append(dict(return_years=t,annual=1/t,at_least_once_20y=1-(1-1/t)**T))
for k,c in enumerate([.715853,.683614,.680781]):assert abs(factors[3*k+1]['pressure_ratio']-c)<1e-6
save('companion_pressure.csv',factors);save('conditional_event.csv',prob);save('wind_recurrence.csv',freq)
print('95pct',[(round(a['wind_m_s'],6), round(a['pressure_ratio'],6)) for a in factors if a['coverage']==.95])
print('20years',prob[1])
dsets={'W':'operating_20261226/W_114','E05':'operating_20261226/E_D05','WE05':'operating_20261226/WE_114_D05','E07':'NEW21_I7D_D07_A100/verified','WE07':'WE_114_D07_A100/verified'}
checksum={}
def basis(d):
 f=src/d;checksum[d]=sha(f);return f
def vec(r):return complex(float(r['delta_Mx_Nm']),float(r['delta_Mz_Nm']))/1e6
def get(d,label):
 data={}
 with basis(d+'/section_resultants.csv').open(encoding='utf-8-sig')as h:
  for v in csv.DictReader(h):
   if v['cut']!='CUT125':continue
   j=int(v['frame'])-(120 if label.startswith('W') else 0)
   if 0<=j<360:
    assert abs(float(v['t_s'])-j*.25-(30 if label.startswith('W') else 0))<1e-5
    assert j not in data
    data[j]=vec(v)
 assert len(data)==360
 return [data[i]for i in range(360)]
if len(sys.argv)>1:
 assert (src/'operating_20261226').is_dir(), 'Supply the NEW21 pilot source root'
 u={k:get(v,k)for k,v in dsets.items()}
 sfile='phase1_final_20261227/hazard_metrics/audit1/operating.csv'
 subset=[r for r in rows(basis(sfile))if r['metric'] in ['inner_VM_MPa','outer_VM_MPa','U_m','A_abs_mps2'] and r['window']=='full']
 assert len(subset)==84
 save('operating_21.csv',subset)
 data=[];qc=[]
 for d in ['operating_20261226','NEW21_I7D_D07_A100','WE_114_D07_A100']:
  f=basis(d+'/run.inp');z=f.read_text(encoding='utf8',errors='replace')
  info=json.loads(basis(d+('/input_review.json'if d=='operating_20261226'else '/job.json')).read_text(encoding='utf-8-sig'))
  assert checksum[d+'/run.inp']==info.get('deck_sha256',info.get('run_sha256'))
  for section in re.split(r'(?im)^\*step,',z)[1:]:
   if '*modal dynamic'not in section.lower():continue
   c=re.findall(r'(?im)^\*cload[^\r\n]*\n[^\r\n]*',section)
   a=re.findall(r'(?im)^\*base motion[^\r\n]*',section)
   qc.append(dict(deck=d,step=section.splitlines()[0],CLOAD_blocks=len(c),wind_CLOAD_signature=hashlib.sha256('\n'.join(c).encode()).hexdigest(),ground_components=' | '.join(a)))
 assert qc[1]['wind_CLOAD_signature']==qc[2]['wind_CLOAD_signature']==qc[4]['wind_CLOAD_signature'] and qc[2]['CLOAD_blocks']>0
 for j in range(360):
  r=dict(t_global_s=30+j/4)
  for k in dsets:
   r[k+'_Mx']=u[k][j].real;r[k+'_Mz']=u[k][j].imag
  data.append(r)
 save('aligned_CUT125_MNm.csv',data);save('deck_comparison.csv',qc)
 (out/'input_sha256.json').write_text(json.dumps(checksum,indent=2),encoding='utf-8')
else:
 subset=rows(out/'operating_21.csv')
 data=rows(out/'aligned_CUT125_MNm.csv')
 u={k:[complex(float(r[k+'_Mx']),float(r[k+'_Mz']))for r in data] for k in dsets}
w=u['W'];res=[]
for n in ('05','07'):
 e=u['E'+n];c=u['WE'+n];pred=[a+b for a,b in zip(w,e)];err=max(abs(a-b)for a,b in zip(c,pred));assert err<1e-4
 j=max(range(len(c)),key=lambda j:abs(c[j]))
 W,E,C=map(lambda q:max(map(abs,q)),(w,e,c))
 ang=math.degrees(abs(math.atan2((e[j]*w[j].conjugate()).imag,(e[j]*w[j].conjugate()).real)))
 res.append(dict(wave=n,wind_peak=W,seismic_peak=E,separate_peak_sum=W+E,combined_peak=C,t_s=30+j/4,wind_at_t=abs(w[j]),earthquake_at_t=abs(e[j]),angle_deg=ang,naive_overestimate_pct=100*((W+E)/C-1),max_component_vector_residual_MNm=err,frames=len(c)))
 print(n,[round(x,6)for x in [W,E,W+E,C,30+j/4,abs(w[j]),abs(e[j]),ang,100*((W+E)/C-1),err]])
save('joint_moment_comparison.csv',res)
g=defaultdict(list)
for r in subset:g[(float(r['speed_mps']),r['metric'])].append(r)
stats=[]
for (v,k),a in sorted(g.items()):
 assert len(a)==7 and len(set(r['record']for r in a))==7
 dat={r['record']:float(r['WE'])for r in a}
 stats.append(dict(wind_m_s=v,metric=k,average_within_seven=sum(dat.values())/7,minimum=min(dat.values()),maximum=max(dat.values()),max_record=max(dat,key=dat.get),D05=dat['D05'],D07=dat['D07']))
save('operating_3speed.csv',stats)
print('flange',[(r['wind_m_s'],r['metric'],round(r['average_within_seven'],3),round(r['maximum'],3),r['max_record']) for r in stats if 'VM'in r['metric']])