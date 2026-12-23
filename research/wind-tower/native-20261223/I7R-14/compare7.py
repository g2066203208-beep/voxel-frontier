import csv,statistics as stats,math
from pathlib import Path
records=['EQ01','EQ02','EQ04','EQ05','EQ06','EQ07','TCU068']
data=list(csv.DictReader(open('verified.csv')))
assert len(data)==14 and {(x['record'],x['model']) for x in data}=={(n,m) for n in records for m in ['A100','IR120']}
for x in data:
 assert int(x['points'])==round(float(x['last_s'])/.005)+1
 assert len(x['odb_sha256'])==64
statrows=[]
for k in ['U_m','A_mps2','flange_MPa','outer_MPa','plate48_MPa','stress_over_yield']:
 for m in ['A100','IR120']:
  v={x['record']:float(x[k]) for x in data if x['model']==m}
  assert all(math.isfinite(t) for t in v.values())
  a=stats.mean(v.values());s=stats.stdev(v.values())
  statrows.append([k,m,7,a,s,s/a,max(v.values()),max(v,key=v.get)])
source=Path('compare.py').read_text(encoding='utf-8-sig')
source=source.replace("('EQ02','EQ04','EQ05','TCU068')","records").replace('pairs.png','pairs7.png').replace('pairing.csv','pairing7.csv').replace('figsize=(10,6.4)','figsize=(14,7)')
exec(compile(source,'compare.py','exec'))
assert len(results)==7
with open('statistics7.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['metric','model','n','mean','sample_sd','cv_fraction','max','control_record']);w.writerows(statrows)

