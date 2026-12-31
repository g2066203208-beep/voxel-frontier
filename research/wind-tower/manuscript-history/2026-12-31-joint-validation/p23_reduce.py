"""Run python -B p23_reduce.py in the same folder as the six extracted jobs.
Can read frame/point evidence from p23_evidence.zip. Standard library only.
Associations are within each case, never assembled from distinct events.
"""
import csv,hashlib,json,math,io,zipfile
from pathlib import Path
p=Path
def load(n):
 if p(n).exists():return p(n).read_bytes()
 with zipfile.ZipFile('p23_evidence.zip')as z:return z.read(n)
def read(n):return list(csv.DictReader(io.StringIO(load(n).decode('utf-8-sig'))))
def save(n,rs):
 with p(n).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
def dot(u,v):
 return .5*sum((u[i]-u[(i+1)%3])*(v[i]-v[(i+1)%3]) for i in range(3))+3.*sum(u[i]*v[i]for i in range(3,6))
def terms(q):
 g,d=[[float(q[m+'_S'+i])for i in ('11','22','33','12','13','23')]for m in ('G','D')]
 a=dot(g,g);b=dot(d,d);h=2*dot(g,d)
 assert abs(math.sqrt(a+b+h)-float(q['total_MPa']))<2e-10
 return a,b,h
def sub(x,y):return (y-x)
def block(q):
 e,ip=q.split('/IP')
 return int(e),int(ip)
rows=[]; allhot=[];records=0;files=[]
def at(m,c,z,t,j):
 return next(x for x in info[m]if x['case']==c and x['zone']==z and float(x['time_s'])==t and int(x['element'])==j[0] and int(x['ip'])==j[1])
for group in ('A','B','R'):
 ks=(group,group+'120')
 series={};info={}
 for k in ks:
  n='p23_'+k+'.json'
  meta=json.loads(load(n));files.append(n)
  for fn,h in meta['outputs'].items():
   assert hashlib.sha256(load(fn)).hexdigest()==h;files.append(fn)
  series[k]=read('p23_'+k+'_frames.csv')
  info[k]=read('p23_'+k+'_points.csv')
  assert meta['ip_count_per_frame']==55296 and meta['outer_ip_count']==10368 and meta['frame_count']==len(series[k])
  assert meta['read_only'] and meta['copy_hash_after_close_verified'] and meta['max_abs_error_MPa']<3e-4
  records+=len(series[k])
  assert len(set((x['case'],x['time_s'])for x in series[k]))==len(series[k])
  for q in info[k]:terms(q)
 assert [(q['case'],q['time_s'])for q in series[ks[0]]]==[(q['case'],q['time_s'])for q in series[ks[1]]]
 for c in sorted(set(u['case']for u in series[group])):
  pair=[[u for u in series[k]if u['case']==c]for k in ks]
  assert len(pair[0])==len(pair[1])==250
  for z in ('plate','outer'):
   a,b=[max(u,key=lambda q:float(q[z+'_MPa']))for u in pair]
   assert float(a['time_s'])==float(b['time_s'])
   t=float(a['time_s']);k0,k1=ks
   ja,jb=[block(o[z+'_site'])for o in (a,b)]
   aa,ba,ab,bb=[at(m,c,z,t,j)for m,j in [(k0,ja),(k1,ja),(k0,jb),(k1,jb)]]
   assert float(aa['total_MPa'])==float(a[z+'_MPa'])and float(bb['total_MPa'])==float(b[z+'_MPa'])
   assert float(ba['total_MPa'])<=float(bb['total_MPa'])+1.e-9
   assert all((float(x['r_m'])>=2.35)==(z=='outer')for x in (aa,ba,ab,bb))
   v0,va,v1=[float(x['total_MPa'])for x in (aa,ba,bb)]
   g,d,h=terms(aa);gb,db,hb=terms(ba)
   vg,vd,vh=[sub(m,n)/(v0+va) for m,n in [(g,gb),(d,db),(h,hb)]]
   err=math.fsum((vg,vd,vh,v1-va,v0-v1))
   assert abs(err)<2.e-10
   dz=float(ba['y_m'])-float(aa['y_m'])
   for val in ('x_m','z_m'):
    assert abs(float(ba[val])-float(aa[val]))<1e-7
   rise=sum(float(v[z+'_MPa'])>float(u[z+'_MPa'])for u,v in zip(*pair))
   rows.append(dict(case=c,zone=z,step_time_s=t,site_A=a[z+'_site'],site_B=b[z+'_site'],
    r_A_m=aa['r_m'],theta_A_deg=aa['atan2_zx_deg'],r_B_m=bb['r_m'],theta_B_deg=bb['atan2_zx_deg'],
    y_A_m=aa['y_m'],y_BatA_m=ba['y_m'],y_B_m=bb['y_m'],dy_fixed_mm=dz*1000,
    peak_A_MPa=v0,at_A_B_MPa=va,peak_B_MPa=v1,peak_pct=100*(v1/v0-1),
    VM_G_A_MPa=g**.5,VM_G_BatA_MPa=gb**.5,VM_D_A_MPa=d**.5,VM_D_BatA_MPa=db**.5,
    square_G_equiv_MPa=vg,square_D_equiv_MPa=vd,mixed_equiv_MPa=vh,relocation_MPa=v1-va,
    closure_error_MPa=err,frames_higher_B=rise,frames=250))
assert len(rows)==20 and len(set(x['case']for x in rows))==10 and records==5000
rows.sort(key=lambda x:('WEC'.index(x['case'][0]),int(x['case'][1:]),x['zone']=='outer'))
save('p23_results.csv',rows)
if all(p(n).exists()for n in files):
 with zipfile.ZipFile('p23_evidence.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=9)as z:
  for n in sorted(files):
   z.writestr(zipfile.ZipInfo(n,(2026,12,31,0,0,0)),load(n),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
print('observations',records,'rows',len(rows),'max closure error',max(abs(u['closure_error_MPa'])for u in rows))
for z in ('plate','outer'):
 ar=[u for u in rows if u['zone']==z]
 print(z,'site changes',[(u['case'],round(u['relocation_MPa'],4))for u in ar if u['site_A']!=u['site_B']])
 for i in ['peak_pct','square_G_equiv_MPa','square_D_equiv_MPa','mixed_equiv_MPa','relocation_MPa','frames_higher_B']:
  xs=[u[i]for u in ar];print(i,round(min(xs),6),round(max(xs),6),sum(q>1.e-10 for q in xs))
 print('C19',*(round(v,6)if isinstance(v,float)else v for v in next(u for u in ar if u['case']=='C19').values()))
