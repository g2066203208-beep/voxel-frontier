"""python audit.py <repo> <output> [local_pt52]; standard Python. Expects historical files from the fixed PR65 tree."""
from pathlib import Path as P
import json,csv,hashlib,sys,re,math
r=P(sys.argv[1]);out=P(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
h=r/'research/wind-tower/manuscript-history';n=h/'2026-12-18-native-i9';d=n/'data'; a=h/'2026-12-18-followup/native/results'
def j(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):
 v=hashlib.sha256()
 with p.open('rb') as f:
  for x in iter(lambda:f.read(4<<20),b''):v.update(x)
 return v.hexdigest()
def w(name,b):
 with (out/name).open('w',encoding='utf-8-sig',newline='') as f:
  v=csv.DictWriter(f,fieldnames=b[0].keys());v.writeheader();v.writerows(b)
rows=[]
for f in sorted(n.glob('A52i9_*json')):
 k=f.name.split('_')[1];id,z,size,ck=j(f)
 if k.startswith('J'):
  s=j(n/k/'source.json');t='local_static';end=s['parent']+' t='+str(s['frame'])+' s'
  assert s['parent_odb']==j(d/(s['parent']+'.json'))['odb']
 else:
  s=j(d/(k+'.json'));t='modal_dynamic';end=s['step']+' '+str(round(s['end'],3))+' s'
 rows.append(dict(case=k,procedure=t,stage=end,result='completed',release_asset=id,archive=z,bytes=size,sha256=ck))
for f in sorted(a.glob('*_release.json')):
 s=j(f);assert s['verified_download']
 for k in s['cases']:
  rows.append(dict(case=k,procedure='whole_tower_initial' if k.startswith(('N','Bridge')) else 'local_static',stage='PT + gravity' if k.startswith('N') else ('PT 0.312711' if 'Bridge' in k else 'PT'),result='interrupted' if 'Bridge' in k else 'completed',release_asset=s['id'],archive=s['name'],bytes=s['size'],sha256=s['sha256']))
assert sum(q['result']=='completed' for q in rows)==13
w('jobs.csv',rows)
if len(sys.argv)>3:
 local=P(sys.argv[3]);checks=[]
 for v in rows:
  k=v['case'];p=local/k
  if not (p/'run.odb').exists(): continue
  s=(p/'run.sta').read_text();assert ('COMPLETED SUCCESSFULLY' in s)==(v['result']=='completed')
  q=p/'run.inp';data=q.read_text();inp=sha(q);odb=sha(p/'run.odb')
  if k=='K05': assert j(d/'K05.json')['odb']==odb and j(d/'K05.json')['inp']==inp
  if k.startswith('J'):assert j(n/k/'source.json')['input_sha256']==inp
  checks.append(dict(job=k,inp=inp,odb=odb,sta=sha(p/'run.sta'),steps=' / '.join(re.findall(r'^\*Step[^\n]*',data,re.M|re.I)),tie=len(re.findall(r'^\*Tie\b',data,re.M|re.I)),contact_pairs=len(re.findall(r'^\*Contact Pair\b',data,re.M|re.I)),eq=len(re.findall(r'^\*Equation\b',data,re.M|re.I)),status=v['result']))
 w('native_readback.csv',checks)
cases=[];files=[]
for z in 'WEC':
 pair=[]
 for g in [100,120]:
  if z=='E':
   p=h/'2026-12-17-inner-ring-study/EQ04_native'/('%d_response.csv'%g)
   if not p.exists():p=P('cache')/p.relative_to(r)
   sr=[v for v in csv.DictReader(p.open(encoding='utf-8-sig')) if int(v['frame'])>=0]
   rr=[(float(v['time_s']),float(v['flange_MPa']),int(v['flange_MPa_el']),int(v['flange_MPa_ip']),float(v['radius_m']),0.) for v in sr]
   if g==100:
    p=h/'2026-12-17-flange-return/EQ04_frame_extrema.csv'
    if not p.exists():p=P('cache')/p.relative_to(r)
    x0=rr[0]
    rr=[(float(v['time_s']),float(v['total_max_mises_MPa']),int(v['total_max_element']),int(v['total_max_ip']),0.,0.) for v in csv.DictReader(p.open(encoding='utf-8-sig'))]
    k=max(rr,key=lambda v:v[1]);assert k[0]==x0[0] and k[2:4]==x0[2:4] and abs(k[1]-x0[1])<.001
  else:
   p=d/(z+('100' if g==100 else '')+'.csv')
   rr=[(float(v['t']),float(v['flange']),int(v['flange_el']),int(v['flange_ip']),float(v['r']),float(v['outer'])) for v in csv.DictReader(p.open(encoding='utf-8-sig'))]
  files.append(dict(case=z,thickness=g,file=p.name,sha256=sha(p)))
  pair.append(rr)
 x,y=pair
 print(z,len(x),len(y),x[-1],y[-1],max(abs(v[0]-u[0]) for v,u in zip(x,y)));assert len(x)==(81 if z=='E' else 111) and [v[0] for v in x]==[v[0] for v in y]
 m1=max(x,key=lambda v:v[1]);m2=max(y,key=lambda v:v[1]);s1=m1[1];s2=m2[1]
 cases.append(dict(case=z,saved=len(x),end=x[-1][0],base_MPa=s1,base_t=m1[0],base_site='%s/IP%s'%m1[2:4],IR120_MPa=s2,IR120_t=m2[0],IR120_site='%s/IP%s'%m2[2:4],drop_pct=100*(1-s2/s1),ratio100=s1/315,ratio120=s2/295,ratio_drop_pct=100*(1-(s2/295)/(s1/315)),IR120_lower_frames=sum(v[1]<u[1] for u,v in zip(x,y)),IR120_over_295=sum(v[1]>295 for v in y),outer_increase_pct=100*(max(v[5] for v in y)/max(v[5] for v in x)-1) if z!='E' else 'NA'))
w('paired_flange.csv',cases);w('flange_sources.csv',files)
print([(v['case'],v['drop_pct'],v['ratio_drop_pct'],v['IR120_lower_frames'],v['IR120_over_295']) for v in cases])


