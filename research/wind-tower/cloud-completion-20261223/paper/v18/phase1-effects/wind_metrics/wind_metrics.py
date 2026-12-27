"""A100 paired wind contrasts. Read only SHA-labelled source tables. No ODB calls.
python -B wind_metrics.py
"""
from pathlib import Path
import math,statistics as st,hashlib,csv,json,os
from collections import defaultdict
D=Path(__file__).resolve().parent
os.environ.update(TEMP=str(D),TMP=str(D),TMPDIR=str(D))
P=D.parents[1];W=P.parents[1]/'W98';H=P/'stage1_synthesis_20261226';B=D.parent/'pair40'/'complete'
A=W/'phase1_match'/'U40_1EWM1_S02_YP20_A100'/'acceptance'
source={};out=[]
def check(test,*detail):
 if not test:raise ValueError(detail)
def close(a,b,*details):
 check(math.isclose(float(a),float(b),rel_tol=2e-8,abs_tol=2e-6),a,b,*details)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
 check(p.stat().st_size<=2**20,p,'requires small files only')
 source[str(p.relative_to(W.parent)).replace('\\','/')]=digest(p)
 return p.read_text(encoding='utf-8-sig')
def rows(p):return list(csv.DictReader(read(p).splitlines()))
def obj(p):return json.loads(read(p))
def keyed(records,key):
 k={key(r):r for r in records};check(len(records)==len(k),'duplicate key');return k
def save(filename,records):
 p=D/filename;out.append(filename)
 with p.open('w',encoding='utf-8-sig',newline='') as f:
  wr=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n');wr.writeheader()
  for r in records:wr.writerow({k:format(v,'.12g') if isinstance(v,float) else v for k,v in r.items()})
def pct(log):return math.expm1(log)*100
def signum(x):return '+' if x>1e-12 else '-' if x< -1e-12 else '0'
def score(x,y):
 # Signed concrete S3 remains negative in raw tables. Positive PTmin is a retained stress.
 check(math.isfinite(x) and math.isfinite(y) and x*y>0,'zero or sign reversal',x,y)
 return math.log(abs(y/x))
R=keyed(obj(D/'receipts.json')['reports'],lambda r:r['id'])
e=keyed(rows(H/'wind_events.csv'),lambda r:(r['case'],r['metric']))
ref=keyed(rows(H/'wind_yaw.csv'),lambda r:(int(r['speed_mps']),int(r['seed_index']),r['metric']))
inputs=keyed(rows(H/'wind_inputs.csv'),lambda r:r['case'])
M=keyed(rows(B/'metrics.csv'),lambda r:r['metric'])
native=keyed(rows(B/'native_events.csv'),lambda r:(r['case'],r['metric']))
pair=keyed(rows(B/'matched_yaw.csv'),lambda r:(int(r['seed']),r['metric']))
q=keyed(rows(A/'paired_effects.csv'),lambda r:r['metric'])
peak=keyed(rows(A/'peak_checks.csv'),lambda r:r['metric'])
result=obj(A/'result.json');aud=obj(B/'audit.json')
check(aud['phase']=='complete' and aud['n_native_qa']==54 and aud['n_bounded_peaks']==2,'40 m/s incomplete')
check(result['quarter_comparison_accepted']==17 and result['quarter_not_available']==['base_dM_MNm'] and result['failed_support_groups']==2,'unsupported base recovery')
check(set(peak)==set(q)-{'base_dM_MNm'} and len(peak)==17 and set(q)==set(M),'recovery metric schema')
for line in read(B/'SHA256SUMS.txt').splitlines():
 h,f=line.split('  ',1)
 if f in ['metrics.csv','native_events.csv','matched_yaw.csv','audit.json']:check(h==digest(B/f),f)
origins=[];cases={};logs=defaultdict(dict);response=[];exterior=[];sample=[];speedfile={25:'17735565958',40:'17734864929',50:'17735906936'}
for speed,folder in speedfile.items():
 z=rows(W/folder/'wind_screen.csv');check(len(z)==12,speed)
 plan=keyed([r for r in rows(W/folder/'queue.csv') if r['model']=='A100'],lambda r:r['case_id'])
 for row in z:
  cid=row['case_id'];r=R[cid];p=plan[cid];seed=int(row['seed_index'])
  check(r['speed']==speed and r['index']==seed and r['yaw']==int(row['yaw_deg']) and r['model']==row['wind_model'],cid)
  check(r['bts']==row['bts_sha256'] and r['loads']==row['input_npz_sha256']==p['input_sha256'],cid,'receipt/candidate SHA')
  check(r['n']==12000 and float(p['duration_s'])==599.95 and (not r['artifact'] or str(r['artifact'])==row['source_artifact_id']),cid)
  if speed==25:
   side='ref' if row['wind_model']=='NTM' else 'test'
   check(r['controller']=='BOUNDARY_CONDITIONAL_REVIEW' and r['yaw']==0 and r['seed_evidence']=='RandSeed1',cid)
  else:
   side='ref' if r['yaw']<0 else 'test'
   check(abs(r['yaw'])=={40:20,50:8}[speed] and r['model']=={40:'1EWM1',50:'1EWM50'}[speed],cid)
  name=cid+'_A100'
  if name in inputs:
   m=inputs[name];check(r['bts']==m['bts_sha256'] and m['field_dt_s']=='0.25' and m['rna_dt_s']=='0.005' and float(m['end_s'])==599.95,name)
  if speed==40 and seed<=2:
   c,=[c for c in aud['cases'] if c['case']==name]
   check(c['bts_sha256']==r['bts'] and c['input_npz_sha256']==r['loads'],name)
  cases[speed,seed,side]=row
  origins.append(dict(case=cid,seed=r['seed'],idx=seed,side=side,model=r['model'],yaw=r['yaw'],target_sigma_mps=r['target_sigma'],actual_sigma_mps=r['realized_sigma'],field=r['bts'][:12],npz=r['loads'][:12],receipt=r['git_blob'][:12]))
check(len(cases)==len(R)==36 and len({r['loads'] for r in R.values()})==36 and len({r['bts'] for r in R.values()})==24,'36 inputs, 24 unique BTS required')
def add(group,k,seed,log):
 check(seed not in logs[group,k],'duplicate pair');logs[group,k][seed]=log
def rawresponse(speed,i,k,left,right):
 dt=.005 if k in ['U160_m','A160_mps2'] else .25
 if speed==50:
  x,y=[float(e[c,k]['value']) for c in [left,right]]
  close(x,ref[50,i,k]['minus']);close(y,ref[50,i,k]['plus'])
  src='native';check(left in inputs and right in inputs,left,right)
 else:
  a=pair[i,k];r=q[k]
  for v,w in [('low','lo'),('high','hi')]:close(a['change_'+v+'_pct'],r[f'seed{i}_{w}_pct'],k)
  sample.append(dict(idx=i,metric=k,field05_or_rna_low_pct=float(a['change_low_pct']),field05_or_rna_high_pct=float(a['change_high_pct']),field025_or_rna_pct=r[f'seed{i}_fine'],reference='0.005 RNA' if dt==.005 else 'native 0.50 only for pair 2' if k=='base_dM_MNm' else '0.25 native' if i==1 else '0.25 recovered positive yaw'))
  if k=='base_dM_MNm':
   dt=.5;src='native_common'
   x,y=float(a['minus']),float(a['plus']);check(a['status']=='exact',k)
   if i==2:check(not r['seed2_fine'],k)
  else:
   x=float(native[left,k]['value'])
   if i==1 or dt==.005:
    y=float(native[right,k]['value']);src='native'
   else:
    pp=peak[k];check(pp['source']=='modal_recovered_on_native_grid' and int(pp['n'])==1201,k)
    y=float(pp['comparison_peak']);src='plus_modal_recovery'
   close(pct(score(x,y)),r[f'seed{i}_fine'],k,i)
 if speed==50 or (i==1 and dt!=.5):close(pct(score(x,y)),ref[speed,i,k]['change_pct'],k)
 return x,y,dt,src
for speed in speedfile:
 seedlist=[]
 for i in range(1,7):
  a,b=[cases[speed,i,k] for k in ['ref','test']];left,right=[r['case_id'] for r in (a,b)]
  g,j=R[left],R[right];check(g['seed']==j['seed'] and (g['bts']==j['bts'])==(speed!=25),left,right)
  seedlist.append(g['seed'])
  for key in ('base_Mh_peak_Nm','joint_Mh_peak_Nm'):
   k='M0ext' if key.startswith('base') else 'M112ext'
   x,y=float(a[key])*1e-6,float(b[key])*1e-6;log=score(x,y)
   add(f'input{speed}',k,i,log)
   exterior.append(dict(speed=speed,idx=i,metric=k,ref_MNm=x,test_MNm=y,log_ratio=log,change_pct=pct(log)))
  if speed==25:
   close(g['target_sigma'],3.896);close(j['target_sigma'],4.76672)
   log=score(g['realized_sigma'],j['realized_sigma']);add('input25','sigma',i,log)
   continue
  if speed==40 and i>2:continue
  for k in M:
   x,y,dt,src=rawresponse(speed,i,k,left+'_A100',right+'_A100');v=score(x,y)
   add('A100_'+str(speed),k,i,v)
   response.append(dict(speed=speed,idx=i,metric=k,ref=x,test=y,dt_s=dt,source=src,log_ratio=v,change_pct=pct(v)))
 check(len(set(seedlist))==6,speed)
check(len(response)==144 and sum(r['source']=='plus_modal_recovery' for r in response)==15,'expected 8 paired conditions and 15 recovered fields')

contrasts={'outer_vs_inner':('outer_VM_MPa','inner_VM_MPa'),'FL_vs_base':('FL_dM_MNm','base_dM_MNm'),'C31_S1_vs_S3':('C31_S1_MPa','C31_S3_MPa'),'C31_S1_vs_outer':('C31_S1_MPa','outer_VM_MPa'),'S01_vs_C31':('S01_VM_MPa','C31_S1_MPa')}
for s in [40,50]:
 for label,(a,b) in contrasts.items():
  if s==40 and label=='FL_vs_base':continue # avoid mismatched sampling intervals
  for i,l in logs['A100_'+str(s),a].items():add('relative_'+str(s),label,i,l-logs['A100_'+str(s),b][i])
summary=[];robust=[];jack=[];comp=[]
for (group,k),d in sorted(logs.items()):
 x=list(d.values());n=len(x);check(n in (2,6),group,k)
 mu=st.mean(x);gm=pct(mu)
 close(math.prod(math.exp(v) for v in x)**(1/n),1+gm/100)
 lo=[]
 for idx,v in d.items():
  m=st.mean([u for i,u in d.items() if i!=idx]);lo.append(pct(m))
  jack.append(dict(group=group,metric=k,omit=idx,n_retained=n-1,gm_pct=pct(m)))
 summary.append(dict(group=group,metric=k,n=n,mean_log=mu,sd_log=st.stdev(x),gm_pct=gm,median_pct=st.median([pct(v) for v in x]),pos=sum(v>0 for v in x)))
 robust.append(dict(group=group,metric=k,n=n,min_pct=pct(min(x)),max_pct=pct(max(x)),omit_min_pct=min(lo),omit_max_pct=max(lo),omit_one_stable=all(signum(y)==signum(gm) for y in lo)))
 if group.startswith('relative_'):
  for idx,v in d.items():comp.append(dict(group=group,metric=k,idx=idx,log_ratio_diff=v,relative_pct=pct(v)))
for k,rs in [('origin.csv',origins),('external.csv',exterior),('response.csv',response),('sampling40.csv',sample),('summary.csv',summary),('robustness.csv',robust),('leave_one_pair.csv',jack),('relative.csv',comp)]:save(k,rs)

subset=[];proof=[]
for metric in ['M0ext','M112ext']:
 log=logs['input40',metric]
 for setname,idx in [('structural_pair_seeds',[1,2]),('other_seeds',[3,4,5,6]),('all_inputs',[1,2,3,4,5,6])]:
  subset.append(dict(metric=metric,sample=setname,n=len(idx),gm_pct=pct(st.mean(log[i] for i in idx))))
for i in [1,2]:
 a,b=pair[i,'outer_VM_MPa'],pair[i,'inner_VM_MPa']
 def rr(y,x):return pct(math.log((100+float(y))/(100+float(x))))
 lower=rr(a['change_low_pct'],b['change_high_pct']);upper=rr(a['change_high_pct'],b['change_low_pct'])
 fine=pct(logs['relative_40','outer_vs_inner'][i])
 check(min(fine,lower)>0 and lower<=upper,'outer vs inner contrast')
 proof.append(dict(idx=i,coarse_lower_pct=lower,coarse_upper_pct=upper,fine_pct=fine,fine_source='native' if i==1 else 'positive_yaw_recovered'))
save('subset40.csv',subset);save('outer_inner40.csv',proof)
ranges=[]
for u in [40,50]:
 for k in ['inner_VM_MPa','outer_VM_MPa']:
  x=[v[f] for v in response if v['speed']==u and v['metric']==k for f in ['ref','test']]
  ranges.append(dict(speed=u,metric=k,n=len(x),min_MPa=min(x),max_MPa=max(x)))
save('flange_ranges.csv',ranges)
save('sources.csv',[dict(path=k,sha256=v) for k,v in sorted(source.items())])
save('metrics.csv',[dict(metric=k,unit=v['unit'],name=v['label_zh'],statistic=v['statistic']) for k,v in M.items()]+[dict(metric='M0ext',unit='MN·m',name='基底外载合矩峰',statistic='max'),dict(metric='M112ext',unit='MN·m',name='112 m以上外载对112 m合矩峰',statistic='max'),dict(metric='sigma',unit='m/s',name='预检投影风速标准差',statistic='preflight')])
(D/'SHA256SUMS.txt').write_text(''.join(digest(D/f)+'  '+f+'\n' for f in ['wind_metrics.py','receipts.json']+out),encoding='ascii')
print('PASS',len(origins),'receipt matches,',len(response),'paired response contrasts,',len(exterior),'paired action contrasts,',len(jack),'omission diagnostics')
