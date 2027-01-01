"""Export selected archived values. This script does not start a finite-element job.
Run from record-validation with --src pointing at the 112 m review directory.
Python 3.10+, standard library only.
"""
from pathlib import Path as P
import argparse,csv,hashlib,gzip,json,io
a=argparse.ArgumentParser()
a.add_argument('--src',type=P,required=True)
a.add_argument('--out',type=P,required=True)
args=a.parse_args();o=args.out;o.mkdir(parents=True,exist_ok=True)
hashes={}
def read(p):
 p=P(p);v=p.read_bytes()
 hashes[p.name]=dict(sha256=hashlib.sha256(v).hexdigest(),bytes=len(v))
 return list(csv.DictReader(io.StringIO(v.decode('utf-8-sig'))))
def save(name,rs):
 f=io.StringIO();w=csv.DictWriter(f,fieldnames=list(rs[0]),lineterminator='\n')
 w.writeheader();w.writerows(rs)
 (o/name).write_bytes(gzip.compress(f.getvalue().encode(),compresslevel=9,mtime=0))
 print(name,len(rs))
items=[];peak_err=0;time_err=0
for model in ['A90','S90','B90','T90']:
 cases={r['key']:r for r in read(model+'_all_cases.csv')}
 for w in ['E','W11','W25','W50']:
  for r in read(model+'_'+w+'_vector_split.csv'):
   if r['category']not in ('W','WE','E','ref')or r['category']=='E' and r['deg']!='8': continue
   if r['metric']not in ('topU','MF'):continue
   z=cases[r['key']];assert z['model']==r['model']==model and z['event']==r['event']
   field='top_U_m' if r['metric']=='topU'else'M_F'
   peak_err=max(peak_err,abs(float(r['value'])-float(z[field])))
   time_err=max(time_err,abs(float(r['t_s'])-float(z[field+'_s'])))
   items.append({k:r[k] for k in ('model','key','category','event','record','deg','wind','shift_s','metric','t_s','value','peak_pair','peak_30','at_peak_bending','at_peak_intermediate','at_peak_higher','at_top','at_MF')})
assert len(items)==4*528*2 and peak_err<1e-6 and time_err<1e-6,(len(items),peak_err,time_err)
save('vectors.csv.gz',items)
b=args.src/'results'
nodes=read(b/'nodes.csv');hist=read(b/'history.csv')
assert len(nodes)==103680 and len(hist)==80
# Preserve all outer-ring points over all increments, plus all six rings at the end.
keep=[{k:r[k] for k in ('case','frame','node','row','theta_deg','radius_m','COPEN_mm','CPRESS_MPa','flange_dy_mm','initial_pair_dy_mm','normal_mm','vertical_mm')}for r in nodes if r['row']=='6' or r['frame']=='20']
save('bearing.csv.gz',keep)
save('balance.csv.gz',hist)
(o/'sources.json').write_text(json.dumps(dict(raw=hashes,peak_abs_difference=peak_err,time_abs_difference=time_err,inputs={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(o.glob('*.csv.gz')) if p.name in ['vectors.csv.gz','bearing.csv.gz','balance.csv.gz']}),indent=2)+'\n',encoding='utf8')
print('peak errors',peak_err,time_err)