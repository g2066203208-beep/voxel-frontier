"""Deterministic sign of a paired peak difference from bounded simultaneous readings.
Input: outputs of matched_times.py. No input beyond the published histories.
The reported 1% bound is only available after checking peaks in this analysis.
"""
from pathlib import Path as P
import csv,sys,statistics as st
def read(f):
 with P(f+'.csv').open(encoding='utf-8-sig',newline='')as h:return list(csv.DictReader(h))
def write(f,t):
 with P(f+'.csv').open('w',encoding='utf-8-sig',newline='')as h:
  w=csv.DictWriter(h,list(t[0]),lineterminator='\n');w.writeheader();w.writerows(t)
def main(src,dest):
 z=read(src+'_readings')
 pop={(r['designs']):int(r['common']) for r in read(src+'_groups') if r['wind']=='WE'}
 data=[];tab=[];at=.01
 for r in z:
  x,y,p,q=[float(r[k])for k in ['base_read','modified_read','base_peak','modified_peak']]
  assert min(x,y,p,q)>0 and max(x-p,y-q)<1e-6 and max(1-x/p,1-y/q)<=at+1e-8
  low=y-x/(1-at);high=y/(1-at)-x
  delta=q-p
  crit=abs(y-x)/max(x,y)
  sign=int(low>0)-int(high<0)
  sign10=int(low>.1)-int(high<-.1)
  assert low-1e-6<=delta<=high+1e-6 and (not sign or delta*sign>0)
  assert (not sign10 or sign10*delta>.1)and (sign!=0)==(crit>at)
  assert abs(delta-float(r['correct_delta']))<1e-6
  d={k:r[k]for k in ['designs','modified','key','component','time_s','max_miss','base_read','modified_read','correct_delta','same_time_delta','small_opposite','tenth_opposite']}
  d.update(lower_MPa=low,upper_MPa=high,sign=sign,sign_over_0p1MPa=sign10,critical_loss_pct=crit*100)
  data.append(d)
 for g,n in pop.items():
  for m in g.split('+')[1:]:
   for tag in ('S','Fi','Fo','Ct'):
    sub=[r for r in data if r['designs']==g and r['modified']==m and r['component']==tag]
    assert len(sub)==n and len(set(r['key']for r in sub))==n
    count=lambda b:sum(int(b(w))for w in sub)
    vals=[w['critical_loss_pct']for w in sub]
    row=dict(designs=g,modified=m,component=tag,n=n,lower=count(lambda v:v['sign']==-1),higher=count(lambda v:v['sign']==1),
      includes_zero=count(lambda v:v['sign']==0),certified_tenth=count(lambda v:v['sign_over_0p1MPa']!=0),
      raw_opposite=count(lambda v:int(v['small_opposite'])),raw_opposite_tenth=count(lambda v:int(v['tenth_opposite'])),
      critical_median_pct=st.median(vals),critical_min_pct=min(vals),critical_max_pct=max(vals),
      largest_width_MPa=max(v['upper_MPa']-v['lower_MPa']for v in sub))
    assert row['lower']+row['higher']+row['includes_zero']==n
    assert count(lambda v:int(v['small_opposite'])and v['sign'])==0
    tab.append(row)
    if g=='A90+S90':print(tag,row['n'],row['lower'],row['higher'],row['includes_zero'],row['raw_opposite'],round(row['critical_median_pct'],6))
 case=[r for r in data if r['designs']=='A90+S90' and r['key']=='W50_30_8F03' and r['component']=='Fo']
 assert len(case)==1 and not case[0]['sign'] and int(case[0]['tenth_opposite'])
 print('Fo example',*[round(case[0][x],6)for x in ('lower_MPa','upper_MPa','critical_loss_pct')])
 write(dest+'_bounds',data);write(dest+'_bound_summary',tab)
 print('Verified',len(data),'stress comparisons, 1% prescribed under-read.')
if __name__=='__main__':main(*sys.argv[1:])