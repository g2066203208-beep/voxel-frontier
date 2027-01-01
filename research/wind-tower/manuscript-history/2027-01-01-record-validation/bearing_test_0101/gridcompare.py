"""Compare nested C31 grids using undeformed-volume weighted Cauchy tensors (MPa).
Needs NumPy. Run within bearing_test_0101, after regenerating trial inputs.
Accept either the archived fields zip files or the full local extraction.
"""
from pathlib import Path as P
from io import BytesIO
import csv,sys,json,zipfile
import numpy as np
import fine,build as b
def write(file,rows):
 with (dest/(file+'.csv')).open('w',newline='',encoding='utf8')as fp:
  w=csv.DictWriter(fp,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def eig(t):
 return np.linalg.eigvalsh(t[:,[[0,3,4],[3,1,5],[4,5,2]]])
def fields(tag):
 z='four'if tag in ('REF','R60','B60')else 'matched'if tag=='M4'else 'grid'
 f=P('records')/(z+'_fields.zip')
 if f.exists():
  def read(n):
   with zipfile.ZipFile(f)as a:return a.read(tag+'/'+n)
 else:read=lambda n:(P('extract')/tag/n).read_bytes()
 c=json.loads(read('check.json'))
 assert not c['layout']['C']['local_axes'] and c['layout']['C']['type']=='C3D8R'
 assert c['layout']['C']['stress_index']==['S11','S22','S33','S12','S13','S23']
 def load(n):
  v=read(n);assert b.h(v)==c['data'][n]
  with np.load(BytesIO(v))as a:return dict(a)
 m=load('mesh.npz');a=load('f%03d.npz'%c['frames_after_zero'])
 t=(P(tag)/'trial.inp').read_bytes();assert b.h(t)==c['input_sha256']==geo[tag]['sha256']
 x,e,_=b.part(t.decode('ascii'),b.C)
 assert np.max(abs(m['C_x']-x-[0,109.2,0]))<7e-6 and np.array_equal(e+1,m['C_el'])
 assert a['C_S'].shape==(len(e),6)and np.isfinite(a['C_S']).all()
 return (x,e,fine.V(x,e),a['C_S'].astype(float)/1e6)
dest=P('data_fine');dest.mkdir(exist_ok=True)
geo=json.loads(P('geometry_grid.json').read_text())
sets=[('REF','G0'),('R60','GR'),('B60','GB'),('M4','GM')]
compare=[];rows=[];delta=[];summ={}
for orig,ref in sets:
 if len(sys.argv)>1 and ref not in sys.argv[1:]:continue
 assert geo[ref]['parent']==orig
 x,e,v,s=fields(orig);xx,ee,vv,ss=fields(ref)
 a,c=fine.subdivide(x,e)
 assert np.max(abs(a-xx))<1e-12 and np.array_equal(c,ee)
 assert np.max(abs(vv.reshape(-1,4).sum(1)-v))<1e-11
 sbar=(ss*vv[:,None]).reshape(-1,4,6).sum(axis=1)/v[:,None]
 assert np.max(abs(np.sum(sbar*v[:,None],axis=0)-np.sum(ss*vv[:,None],axis=0)))<1.e-9
 top=np.where(x[e[:,[1,2,5,6]],1].min(1)>2.799)[0];assert len(top)==96
 cent=x[e].mean(axis=1);r=b.rad(cent)
 k=top[r[top].argsort()];inner=k[:48];outer=k[48:]
 assert r[inner].max()+.10<r[outer].min()
 for tag,q,raw in [(orig,s,s),(ref,sbar,ss)]:
  p=eig(q);ip=eig(raw)[:,2].argmax()
  el=np.argmax(p[:,2]);raw_parent=int(ip//(4 if tag==ref else 1))
  y=dict(case=tag,parent=orig,native_peak_MPa=eig(raw)[ip,2],native_peak_element=ip+1,
   native_peak_parent=raw_parent+1,native_peak_zone='outer'if raw_parent in outer else 'inner'if raw_parent in inner else 'lower',
   parent_s1_max_MPa=p[el,2],parent_at_max=el+1,parent_s3_min_MPa=p[:,0].min(),
   parent_at_min=p[:,0].argmin()+1,volume_m3=v.sum())
  for name,j in [('inner',inner),('outer',outer)]:
   for label,z in [('ax',q[j,1]),('s1',p[j,2]),('s3',p[j,0])]:
    for how,num in [('max',z.max()),('min',z.min()),('vmean',np.average(z,weights=v[j]))]:
     y[name+'_'+label+'_'+how+'_MPa']=num
  for j in range(len(q)):
   rows.append(dict(case=tag,element_parent=j+1,region='inner'if j in inner else 'outer'if j in outer else 'lower',
    height_centroid_m=109.2+cent[j,1],radius_centroid_m=r[j],volume_m3=v[j],
    **dict(zip(['S11','S22','S33','S12','S13','S23'],q[j])),s1_MPa=p[j,2],s3_MPa=p[j,0]))
  summ[tag]=y;compare.append(y)
  print(tag,y['native_peak_zone'],*[round(y[a],5)for a in ('native_peak_MPa','parent_s1_max_MPa','parent_s3_min_MPa','inner_ax_vmean_MPa','outer_ax_vmean_MPa')])
 for m in y:
  if not m.endswith('_MPa'):continue
  old=summ[orig][m];new=summ[ref][m]
  delta.append(dict(case=orig,refined=ref,metric=m,original_MPa=old,refined_MPa=new,delta_MPa=new-old,
    magnitude_change_pct=100*(abs(new/old)-1)if abs(old)>1e-6 else ''))
write('grid',compare);write('grid_delta',delta);write('physical_zones',rows)
