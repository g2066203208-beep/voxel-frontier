"""Check the direct 119.895 s combination for all four designs.
These are native modal coordinates, not 378 independent direct analyses.
The stress peak time is verified to lie within the earthquake window.
"""
from pathlib import Path as P
import csv,json
def read(f):
 with P(f+'.csv').open(encoding='utf-8-sig',newline='')as fp:return list(csv.DictReader(fp))
def save(f,table):
 with P(f+'.csv').open('w',encoding='utf-8-sig',newline='')as fp:
  w=csv.DictWriter(fp,table[0].keys(),lineterminator='\n');w.writeheader();w.writerows(table)
models=['AW90','S90','B90','T90']
def data(m):
 src=read(m+'_W25D07_exhaustive')
 zones=('S','Fi','Fo','Ct')
 assert len(src)==18 and max(abs(float(q['error_MPa'])) for q in src)<.0001
 for v in src:
  if v['full_tick']!=v['search_tick']or v['full_ip0']!=v['search_ip0']:raise ValueError((m,v))
 t={v['quantity']:v for v in src if int(v['stride'])==1}
 assert all(float(t[k]['frames'])==23980 for k in zones)
 assert sum(int(t[k]['ips']) for k in zones)==112512
 for k in zones:
  assert 6000<=int(t[k]['full_tick'])<23980
 return t,max(abs(float(q['error_MPa'])) for q in src)
def main():
 table=[data(k)for k in models]
 rows=[]
 for k in ['S','Fi','Fo','Ct']:
  a=[t[k]for t,d in table]
  y=[float(t['full_MPa'])for t in a];v=[z-y[0]for z in y]
  row=dict(region=k,quantity='S1' if k=='Ct' else 'VM')
  for name,r,mag in zip(models,a,y):
   row[name+'_MPa']=mag;row[name+'_s']=int(r['full_tick'])*.005;row[name+'_ip0']=int(r['full_ip0'])
  row.update(steel=v[1],concrete=v[2],both=v[3],addition=v[1]+v[2],residual=v[3]-v[1]-v[2])
  rows.append(row)
  print(k,*[round(x,5)for x in [*y,v[1],v[2],v[3],v[3]-v[1]-v[2]]])
 save('native_pair_25',rows)
 rr=[dict(code=m,checks=18,frames=23980,distinct_points=112512,largest_abs_error_MPa=d,changed_ip=0,changed_tick=0)for m,(_,d)in zip(models,table)]
 save('native_pair_check',rr)
 print(max(r['largest_abs_error_MPa']for r in rr))
if __name__=='__main__':main()