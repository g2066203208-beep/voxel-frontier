"""Post-hoc size of a set of frames retaining all four regional stresses.
No assumption of synchronous response. Single-time feasibility previously
checked on the full 5 ms time grid. A two-time certificate uses the actual
stresses at the four peak times. This does not forecast the peaks.
"""
import csv,itertools,sys
from pathlib import Path as P
def table(name):
 with P(name+'.csv').open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def write(p,r):
 with P(p+'.csv').open('w',encoding='utf-8',newline='')as f:
  w=csv.DictWriter(f,list(r[0]),lineterminator='\n');w.writeheader();w.writerows(r)
def run(m):
 z=['S','Ct','Fi','Fo']
 four=table(m+'_four_readings');data={};proof={};out=[];summary=[]
 for r in four:
  if r['method']in z:data.setdefault(r['key'],{})[r['method']]=r
 for gp in ['E','W11','W25','W50']:
  peaks={r['key']:r for r in table(m+'_'+gp+'_range')}
  for q in table(m+'_'+gp+'_simultaneous'):
   key=q['key']
   if key not in data:continue
   r=peaks[key]
   losses=[100*(1-float(q[k])/float(r[k+'_peak']))for k in z]
   d=max(losses);assert d<=1.00000001
   if key not in proof or d<proof[key][0]:proof[key]=(d,float(q['t_s']))
 for key,values in data.items():
  assert len(values)==4
  base=values['S']
  actual={k:[max(0.,float(values[k][j+'_total']))for j in z]for k in z}
  def score(pair):return max(min(actual[k][i]for k in pair)for i in range(4))
  lower=1 if base['any_total_1']=='True'else 2
  assert (key in proof)==(lower==1)
  if key in proof:
   e,t=proof[key];n=1;method='same_time';t2=''
  else:
   for n in [2,3,4]:
    e,a=min((score(tup),tup)for tup in itertools.combinations(z,n))
    if e<=1:break
   method='+'.join(a);t=values[a[0]]['time'];t2=','.join(values[j]['time']for j in a[1:])
  assert e<=1
  row=dict(model=m,key=key,category=base['category'],wind=base['wind'],deg=base['deg'],event=base['event'],record=base['record'],shift=base['shift_s'],
    exact=base['same_four'],min_lower=lower,min_upper=n,proved_minimum=n if lower==n else '',
    first_s=t,remaining_s=t2,selection=method,largest_deficit_pct=e,
    best_single_among_four=min(score((k,))for k in z))
  for i,j in itertools.combinations(z,2):row[i+'_'+j]=score([i,j])
  out.append(row)
 assert len(out)==402
 for typ in ['E','W','WE','W11','W25','W50']:
  qu=[r for r in out if r['category']==typ or (r['category']=='WE' and r['wind']==typ)]
  row=dict(model=m,subset=typ,windows=len(qu),same_tick=sum(a['exact']=='True'for a in qu),
   all_near_one_time=sum(a['min_lower']==1 for a in qu),
   min_two=sum(a['proved_minimum']==2 for a in qu),unresolved=sum(a['proved_minimum']==''for a in qu),
   best_of_four=sum(a['best_single_among_four']<=1 for a in qu),
   worst_reading_loss=max(a['largest_deficit_pct']for a in qu))
  for i,j in itertools.combinations(z,2):row[i+'_'+j]=sum(a[i+'_'+j]<=1 for a in qu)
  assert row['all_near_one_time']+row['min_two']+row['unresolved']==len(qu)
  summary.append(row)
 write(m+'_time_choices',out);write(m+'_time_groups',summary)
 print(m,summary[2])
if __name__=='__main__':
 for m in sys.argv[1:]:run(m)