"""Match vector peak decompositions at the actual peak of each original-tower time window.
Run after check.py. File two comes from the 1 January record-validation directory.
"""
import csv,sys,hashlib,statistics as st
from pathlib import Path as P
d=P(sys.argv[1]);v=P(sys.argv[2]);assert hashlib.sha256(v.read_bytes()).hexdigest()=='a2587e12f3bfb599367e1690f09c6f80bc6abc87d99de57cb79af591319ebc62'
def rows(x):return list(csv.DictReader(x.open(encoding='utf-8-sig')))
def write(s,r):
 with (d/s).open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.DictWriter(f,list(r[0]),lineterminator='\n');w.writeheader();w.writerows(r)
ref={r['key']:r for r in rows(v)}
Z=[]
for a in rows(d/'paired_wind.csv'):
 if a['model']!='A90':continue
 b=ref[a['key']]
 U0=abs(float(a['wind_topU_deficit2_pct']));M0=float(a['wind_MF_deficit2_pct'])
 for k,p in [('W','wind_MF'),('WE','combined_MF')]:assert abs(float(b[k])-float(a[p]))<1.e-6
 assert b['event']==a['event'] and b['record']==a['record']
 w,e,total,wp,ep=map(float,[b[j]for j in ['W','E','WE','W_proj','E_proj']])
 assert abs(wp+ep-total)<1e-6
 ok0,ok1=map(int,(a['wind_joint'],a['both_joint']))
 if ok0 and ok1:group='already'
 elif ok1:group='M_passes_10' if M0<=10 and U0<=1 else 'U_below_1' if M0>10 else 'both'
 elif ok0:group='no_longer'
 else:group='neither'
 change=total-w
 assert w-wp>-1e-7 and abs(change-ep+(w-wp))<1e-6
 Z.append(dict(group=group,key=b['key'],wind=b['wind'],degree=b['deg'],event=b['event'],record=b['record'],Mwind=w,Meq=e,Msum=total,wind_peak_s=b['W_s'],sum_peak_s=b['WE_s'],dt_s=float(b['WE_s'])-float(b['W_s']),wind_projected=wp,eq_projected=ep,wind_loss=w-wp,net_change=change,earthquake_share_pct=100*ep/total,wind_M_deficit_pct=M0,combined_M_deficit_pct=float(a['combined_MF_deficit2_pct'])))
assert len(Z)==378
write('conditional_records.csv',Z)
S=[]
for group in sorted(set(r['group']for r in Z)):
 L=[r for r in Z if r['group']==group]
 f=lambda k:st.median(r[k]for r in L)
 S.append(dict(group=group,n=len(L),events=len(set(r['event']for r in L)),N6=sum(r['degree']=='6'for r in L),N7=sum(r['degree']=='7'for r in L),N8=sum(r['degree']=='8'for r in L),shift_above_one_step=sum(abs(r['dt_s'])>.0050001 for r in L),net_positive=sum(r['net_change']>1e-6 for r in L),eq_proj_over_half=sum(r['earthquake_share_pct']>50 for r in L),median_eq_share_pct=f('earthquake_share_pct'),median_net_MNm=f('net_change'),median_M_deficit_pct=f('combined_M_deficit_pct')))
write('conditional_summary.csv',S)
for r in S:print(*(round(z,4) if isinstance(z,float)else z for z in r.values()))
for r in Z:
 if r['key']=='W50_30_8D05':print(r)