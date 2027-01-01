"""Independent check of D07 tables, curves and tensors. Standard Python only.
Run in this folder after unpacking the four gzip files alongside the tables.
The time traces contain fixed points, not a changing envelope at each tick.
"""
from pathlib import Path
from hashlib import sha256
import csv,math,gzip,json
def rows(file):
 with Path(file+'.csv').open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def js(file):return json.loads(Path(file+'.json').read_text(encoding='utf-8-sig'))
e=[]
def ck(x,y,tol=1.e-6):
 error=abs(float(x)-float(y));assert error<tol,(x,y,tol)
 e.append(error)
def vm(v):
 x,y,z,a,b,c=v
 return math.sqrt(((x-y)**2+(x-z)**2+(z-y)**2)*.5+3*(a*a+b*b+c*c))
def vec(data):
 return [[float(data[i+'_'+j])for j in ('rr','yy','tt','ry','rt','yt')]for i in ('pt','g','d')]
V={v['model']:v for v in rows('order_readings')}
P={(x['model'],x['point']):x for x in rows('order_points')}
W={(x['model'],x['region']):x for x in rows('order_sections')}
assert len(V)==4 and len(P)==8 and len(W)==16
sections=dict(S=1536,Ct=384,Fi=89856,Fo=20736)
native=[]
for c,v in V.items():
 assert v['record']=='8D07'
 if c[0]=='U':
  j=js(c+'_input')
  assert j['node_count']==1296 and j['max_distance_m']<j['tolerance_m'] and j['original_header']==j['restored_header']
  assert j['diagnostic_tie']==', '.join(j['original_tie'].split(', ')[::-1])
  assert js(c+'_run')['passed']and js(c+'_run_dc')['passed'] and js(c+'_quality')['ok']
  assert j['increments']=={'ED07':17979}
  assert sum(int(r['within_0p1mm'] in ['1','True','1.0'])for r in rows(c+'_faces'))==1296
  native.append(j['actual_motion_sha256'])
  assert v['modal']=='direct'
 else:assert v['modal']=='convolution'
 path=Path(c+'_order_curves.csv.gz')
 assert sha256(path.read_bytes()).hexdigest()==v['curves_sha256']
 with gzip.open(path,'rt')as f:t=list(csv.DictReader(f))
 assert len(t)==17980
 for i,r in enumerate(t):
  ck(i*.005,r['clock']);ck(r['Mmag'],math.hypot(float(r['Mx']),float(r['Mz'])))
 r=max(t,key=lambda x:float(x['Mmag']))
 ck(v['M'],r['Mmag']);ck(v['tM'],r['clock'])
 ck(v['moment_fixed'],t[12599]['Mmag'])
 for key,n in sections.items():
  r=W[c,key]
  assert n==int(r['points'])
  assert int(r['element'])>0 and int(r['ip'])in range(1,9)
  col=key+'_at_controlling_point'
  ck(max(float(x[col]) for x in t),v[key]);ck(r['global_peak'],v[key])
  ck(r['t_s'],v[key+'_s']);ck(t[round(float(r['t_s'])*200)][col],v[key])
  assert float(r['global_peak'])+1e-6>=float(r['peak_at_62995'])
  if c[0]=='U':assert 0<=float(r['fixed_direct_error_MPa'])<1e-4
 for pt,el in [('reference',13674),('opposite',13782)]:
  p=P[c,pt];T,G,D=vec(p)
  assert int(p['ip'])==6 and int(p['element'])==el
  ck(p['t_s'],62.995);ck(p['P'],vm(T));ck(p['G'],vm([i+j for i,j in zip(T,G)]));ck(p['D'],vm(D))
  ck(p['total'],vm([sum(q) for q in zip(T,G,D)]));ck(p['total'],v[pt]);ck(v[pt],t[12599][pt])
  assert max(float(x[pt])for x in t)<=float(v['Fo'])+1.e-6
 ck(v['gap'],float(v['reference'])-float(v['opposite']))
 ck(v['Fo_fixed_max'],W[c,'Fo']['peak_at_62995'])
assert len(native)==2 and len(set(native))==1
pairs=rows('order_summary')
assert len(pairs)==4
for r in pairs:
 x,y=r['base'],r['after']
 for k in ('first_Hz','M','S','Ct','Fi','Fo','gap','Fo_fixed_mean','Fo_fixed_max','reference','opposite'):
  ck(r[k],float(V[y][k])-float(V[x][k]))
 for pt in ['reference','opposite','gap']:
  ck(r[pt],sum(float(r[pt+'_'+l])for l in ('PT','G','dyn')))
 ck(r['Fo'],sum(float(r[l]) for l in ('reference','spatial','time')))
info=dict(checks=len(e),greatest_absolute_numeric_difference=max(e),native_s_at_62_995_max_error_MPa=max(float(v['fixed_direct_error_MPa'])for v in W.values()if v['model'].startswith('U')),n_models=len(V),n_regions=len(W),ticks_per_model=len(t),same_direct_input=native[0],success=True)
print(info)
Path('order_verify.json').write_text(json.dumps(info,indent=1)+'\n')
