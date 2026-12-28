"""External load resultants from actual channel force histories, normalized using the original map.
All moments are the horizontal Euclidean norm of two simultaneous signed components.
Mapping convention at y=112 m reproduces the package associated with run 51505558465.
No solver, no re-ramping, no judging structural safety.
"""
from pathlib import Path as P
import numpy as np,csv,hashlib,json,sys
assert __debug__
W=P('D:/WT52/W98')
def sha(f):
 with f.open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def rows(f):
 with f.open(encoding='utf-8-sig') as h:return list(csv.DictReader(h))
def write(f,a):
 with f.open('w',encoding='utf-8-sig',newline='') as h:
  w=csv.DictWriter(h,fieldnames=list(a[0]));w.writeheader();w.writerows(a)
mapfile=W/'static/inputs/channel_mapping.csv'; maps={x['channel']:x for x in rows(mapfile) if x['model']=='A100'}
assert len(maps)==150
r46=[r for k,r in maps.items() if k.startswith('R46_')]
assert len(r46)==144
out=P('input_moments');out.mkdir(exist_ok=True)
allrows=[];peaks=[];archive=[]
for row in rows(W/'queue98.csv'):
 if row['model']!='A100' or row['analysis_cases']!='1':continue
 case=row['case_id'];p=W/row['artifact_id'];q=case+'_A100'
 job=json.loads((W/'jobs'/q/'job.json').read_text('utf-8-sig'));f=p/'inputs'/(case+'.npz')
 assert sha(f)==job['source_input_sha256']
 src,=[x for x in rows(p/'queue.csv') if x['case_id']==case and x['model']=='A100']
 assert src['input_sha256']==job['source_input_sha256'] and row['expected_deck_sha256']==job['deck_sha256']
 ck=json.loads((p/'core/mapping.json').read_text('utf-8-sig'));assert set(ck)==set(maps)
 with np.load(f,allow_pickle=False) as npz:
  names=[str(n) for n in npz['names']]
  assert len(names)==150 and set(names)==set(maps),case
  T=npz['time_s'].astype(float);V=npz['values'].astype(float)
 assert V.shape==(150,12000) and np.isfinite(V).all() and max(abs(T-np.arange(12000)*.05))<1.e-6
 ref=None
 if (p/'wind_screen.csv').is_file():
  ref,=[x for x in rows(p/'wind_screen.csv') if x['case_id']==case]
  assert ref['input_npz_sha256']==job['source_input_sha256']
 obs=dict(key=q,speed=float(row['speed_mps']),model='A100',channels=len(names),sample_s=.05,last_t_s=T[-1],artifact=row['artifact_id'],source_run=row['source_run'],input_sha256=sha(f),map_sha256=sha(mapfile),mapping_sha256=sha(p/'core/mapping.json'))
 for cut,z in [('base',0.),('joint',112.)]:
  weight=np.zeros((2,6,len(names)))
  for j,k in enumerate(names):
   m=maps[k];d=int(m['dof']);scale=float(m['resultant_multiplier'])
   target,d0,w0=map(str.strip,ck[k].split(','))
   assert target==m['target'] and d==int(d0) and abs(float(w0)*int(m['node_count'])-scale)<1.e-10
   ir=int(k.startswith('R55_'))
   if z==112. and not ir and int(k.split('_')[1])<32:continue
   a=np.zeros(3);a[(d-1)%3]=scale
   if d<=3:
    weight[ir,:3,j]=a
    r=np.array([float(m['centroid_'+c+'_m']) for c in 'XYZ'])-np.array([0.,z,0.])
    weight[ir,3:,j]=np.cross(r,a)
   else:weight[ir,3:,j]=a
  B=weight@V
  for what,jj in [('Fh',[0,2]),('Mh',[3,5])]:
   tower,rna=B[:,jj,:]
   tot=tower+rna;v=np.hypot(*tot);i=int(np.argmax(v))
   p1,p2=[np.dot(q0[:,i],tot[:,i])/v[i]**2 for q0 in [tower,rna]]
   assert abs(p1+p2-1.)<2.e-12 and v[i]>0
   name=cut+'_'+what+'_peak_'+('N' if what=='Fh' else 'Nm')
   err=abs(v[i]/float(ref[name])-1) if ref else ''
   if ref:assert err<1.e-10,(case,name,err,v[i],ref[name])
   obs[name]=v[i];obs[name+'_time_s']=T[i]
   peaks.append(dict(key=q,speed_mps=float(row['speed_mps']),plane=cut,height_m=z,response=what,peak_SI=v[i],t_peak_s=T[i],channel_x=tot[0,i],channel_z=tot[1,i],tower_x=tower[0,i],tower_z=tower[1,i],rna_x=rna[0,i],rna_z=rna[1,i],tower_projected_ratio=p1,rna_projected_ratio=p2,rel_error_vs_stored=err))
   if what=='Mh':archive.append([q,cut,v[::5].copy(),v[-1]])
 allrows.append(obs)
assert len(allrows)==48 and len(peaks)==192
assert len([x for x in peaks if x['rel_error_vs_stored']!=''])==144
write(out/'external_peaks.csv',peaks);write(out/'input_sources.csv',allrows)
np.savez_compressed(out/'M_horizontal_0p25.npz',time_s=np.r_[np.arange(2400)*.25,599.95],**{k+'__'+p:np.r_[v,last]/1.e6 for k,p,v,last in archive})
print(len(allrows),len(peaks),max(x['rel_error_vs_stored'] or 0 for x in peaks))
print([(r['key'],round(r['joint_Mh_peak_Nm']/1.e6,3)) for r in allrows if r['speed']<25])
