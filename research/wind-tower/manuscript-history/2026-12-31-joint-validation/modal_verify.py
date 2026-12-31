"""Validate the deposited modal projections, source images and scope labels.
Requires Python 3 + numpy. No access to the finite element solver or raw earthquake records.
"""
from pathlib import Path as P
import hashlib,csv,json,collections
import numpy as np
def sha(n):return hashlib.sha256(P(n).read_bytes()).hexdigest()
def read(n):
 with open(n,encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def write(n,d):
 with open(n,'w',newline='',encoding='utf8')as f:
  w=csv.DictWriter(f,fieldnames=list(d[0]));w.writeheader();w.writerows(d)
for k in ('rings','pulse'):
 fn='modal_'+k+'.npz';m=json.loads(P('modal_'+k+'.json').read_bytes())
 assert sha(fn)==m[fn]
a=np.load('modal_rings.npz');b=np.load('modal_pulse.npz')
fig=json.loads(P('modal_figures.json').read_bytes())
assert fig['odb_sha256']==json.loads(P('modal_rings.json').read_bytes())['run.odb']
for f in fig['figures']:assert sha(f['file'])==f['sha256'] and abs(a['EIGFREQ'][f['mode']-1]-f['Hz'])<1e-7
assert len(fig['figures'])==13
v=b['Umode'][:,1:][:,:,[0,2]];h=b['y_m'][1:];rms=np.linalg.norm(v,axis=2)
site=rms.argmax(axis=1);alts=h[site]
masses=read('modal_mass.csv');records=read('modal_control.csv');x=read('modal_projection.csv')
assert len(records)==126 and len(x)==3822 and len(masses)==90
meta=[]
for j,g in enumerate(masses):
 assert abs(float(g['f_Hz'])-a['EIGFREQ'][j])<1.e-8 and int(g['mode'])==j+1
 for t,vv in [('X','EM1'),('Z','EM3')]:assert abs(float(g[t+'_pct_total'])-100*a[vv][j]/2485357.)<1e-7
 meta.append(dict(mode=j+1,frequency_Hz=g['f_Hz'],period_s=g['period_s'],mass_X_pct=g['X_pct_total'],mass_Z_pct=g['Z_pct_total'],
          max_mode_ring=b['tags'][site[j]+1],height_m=round(float(alts[j]),3),Uamp=float(rms[j,site[j]])))
write('modal_heights.csv',meta)
out=[]
for r in read('modal_summary.csv'):
 k=r['record'];metric=r['metric']
 z=[g for g in x if g['record']==k and g['metric']==metric]
 assert [int(g['mode'])for g in z]==list(range(91))
 parts=np.array([[float(g['X']),float(g['Z'])]for g in z])
 total=parts.sum(0);peak=np.linalg.norm(total)
 c=100*(parts@total)/peak**2
 assert abs(c.sum()-100)<1.e-9 and abs(float(r['peak_I8'])-peak)<1.e-8
 assert np.max(abs(c-[float(g['signed_pct'])for g in z]))<1.e-7
 order=np.argsort(-c[1:])+1
 for j in [1,2,3]:
  assert int(order[j-1])==int(r['top_'+str(j)])and abs(c[order[j-1]]-float(r['projection_%s_pct'%j]))<1.e-7
 per=[u for u in records if u['record']==k and u['metric']==metric]
 assert len(per)==3
 for t in per:
  sc=float(t['relative_to_8'])
  assert t['site']==r['site'] and abs(float(t['time_s'])-float(r['t_s']))<1e-9
  assert np.max(abs(sc*total-np.array([float(t['X']),float(t['Z'])])))<1e-7
  assert abs(sc*peak-float(t['archive_peak']))<1e-7
 md=int(order[0]);yy=float(r['y_m']);ym=float(alts[md-1])
 out.append(dict(record=k,metric=metric,response_y_m=round(yy,3),mode=md,modal_y_m=round(ym,3),same_height=int(abs(yy-ym)<.001),
    pct1=c[md],pct2=c[order[1]],gap_percentage_points=c[md]-c[order[1]],first_pair=c[1]+c[2],total_pct=c.sum()))
assert len(out)==42
write('modal_sites.csv',out)
for key in ['U','Aabs']:
 r=[x for x in out if x['metric']==key]
 print(key,'top',dict(collections.Counter(z['mode']for z in r)),'peak heights',dict(collections.Counter(z['response_y_m']for z in r)))
 print('same',sum(z['same_height']for z in r),'median 1 & 2',float(np.median([z['first_pair']for z in r])),'min lead (percentage points)',float(min(z['gap_percentage_points']for z in r)))
print('verified',len(fig['figures']),len(records),len(x))
