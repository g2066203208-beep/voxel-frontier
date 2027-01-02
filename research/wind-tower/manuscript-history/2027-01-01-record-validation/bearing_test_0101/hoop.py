"""Resolution of prestress actions at the 112 m interface.
Re-run directly on the published zip files, stress in MPa and dimensions in m.
C3D8R stresses use solver integration points. Independent estimates use element centre displacements.
python hoop.py [zero]
"""
from pathlib import Path as P
import hashlib,zipfile,csv,json,sys,io
import numpy as np
import build as b
def aszip(tag):
 lab='interior' if tag in ('IR','IB') else 'four' if tag in ('REF','R60','B60')else 'matched'if tag=='M4'else 'tangent'if tag.startswith('Z')else 'grid'
 archive=P('records')/(lab+'_fields.zip')
 def obj(name):
  if not archive.is_file():return (P('extract')/tag/name).read_bytes()
  with zipfile.ZipFile(archive)as z:return z.read(tag+'/'+name)
 c=json.loads(obj('check.json'));layout=c['layout']['C']
 assert layout['stress_index']==['S11','S22','S33','S12','S13','S23']and not layout['local_axes']
 assert layout['ips']==1 and layout['type']=='C3D8R'and c['step']=='PT_BALANCE'
 def read(file):
  raw=obj(file);assert hashlib.sha256(raw).hexdigest()==c['data'][file]
  return raw
 def data(file):
  with np.load(io.BytesIO(read(file)))as a:return dict(a)
 h=list(csv.DictReader(io.StringIO(read('history.csv').decode())))[-1]
 assert abs(float(h['step_time'])-1)<1e-7 and int(h['increment'])==c['frames_after_zero']
 return data('mesh.npz'),data('f%03d.npz'%int(h['frame'])),h
def save(name,rows):
 with (dest/(name+'.csv')).open('w',encoding='utf8',newline='')as f:
  w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def elemproj(s,u):return np.einsum('ni,nij,nj->n',u,s,u)
def sumrow(tag,a,k,p):
 v=a[k].astype(float)
 return -(v*b.unit(p)).sum()/1.e6
def analyse(tag,reference=None):
 m,a,h=aszip(tag)
 x=m['C_x'];e=m['C_el']-1;u=a['C_U'].astype(float)
 c=x[e].mean(1);rr=b.unit(c);tt=np.stack([-rr[:,2],np.zeros(len(rr)),rr[:,0]],axis=1)
 s=a['C_S'].astype(float)[:,[[0,3,4],[3,1,5],[4,5,2]]]/1.e6
 v,vec=np.linalg.eigh(s);j=np.argmax(v[:,2]);s1=v[:,2];s3=v[:,0]
 st=elemproj(s,tt);sr=elemproj(s,rr);sy=s[:,1,1]
 assert np.allclose(st+sr+sy,np.trace(s,axis1=1,axis2=2))
 cos=abs((vec[:,:,2]*tt).sum(1))
 # First-order estimate only, explicitly not solver LE or nonlinear averaged element B.
 # Gradient at trilinear isoparametric centre, [row,column]=du_row/dX_column.
 grad=np.linalg.solve(b.signs.T@x[e],b.signs.T@u[e]).transpose(0,2,1)
 et=elemproj(grad,tt)
 E=36500.;nu=.2
 sh=E*et+nu*(sy+sr)
 ubar=u[e].mean(1);dr=np.sum(ubar*rr,axis=1)
 # Tangential and normal contact forces are reported on steel. Reaction on concrete resolved via -f.e_r.
 ids=a['contact_ids']-1;xf=m['F_x'][ids]+a['F_U'][ids].astype(float)
 nr=sumrow(tag,a,'CNORMF',xf);tr=sumrow(tag,a,'CSHEARF',xf)
 fp=a['CNORMF'].astype(float)+a['CSHEARF'].astype(float)
 diff=fp[:,1].sum()+a['T_RF'][::2,1].astype(float).sum()
 assert abs(diff)<100 and np.isfinite(fp).all()
 if tag.startswith('Z'):assert not np.any(a['CSHEARF'])
 q=0 if reference is None else reference['peak_element']-1
 def at(i,pre=''):
  return {pre+k:r for k,r in dict(element=i+1,radius_m=b.rad(c[i]),height_m=c[i,1],s1_MPa=s1[i],s3_MPa=s3[i],
   hoop_MPa=st[i],radial_MPa=sr[i],vertical_MPa=sy[i],abs_cos_tangent=cos[i],angle_to_tangent_deg=np.degrees(np.arccos(np.clip(cos[i],0,1))),angle_to_vertical_deg=np.degrees(np.arccos(np.clip(abs(vec[i,1,2]),0,1))),
   dr_mm=dr[i]*1e3,centre_hoop_microstrain=1e6*et[i],Eeps_MPa=E*et[i],nu_terms_MPa=nu*(sy[i]+sr[i]),
   estimated_hoop_MPa=sh[i],check_delta_MPa=sh[i]-st[i]).items()}
 if reference is None:q=j
 else:
  assert abs(reference['peak_radius_m']-b.rad(c[q]))<1.e-10 and abs(reference['peak_height_m']-c[q,1])<1.e-10
 z=dict(case=tag,frame=h['frame'],max_COPEN_mm=1e3*float(a['COPEN'].max()),radial_normal_MN=nr,radial_shear_MN=tr,radial_sum_MN=nr+tr,
  max_abs_CSHEARF_N=np.max(abs(a['CSHEARF'])),radial_horizontal_net_MN=np.linalg.norm(fp[:,[0,2]].sum(0))/1.e6,vertical_diff_N=diff,
  ALLSD_pct=100*float(h['ALLSD'])/float(h['ALLIE']),ALLAE_pct=100*float(h['ALLAE'])/float(h['ALLIE']),ALLFD_J=float(h['ALLFD']),
  max_hoop_MPa=st.max(),max_hoop_estimation_error_MPa=np.max(abs(sh-st)),**at(j,'peak_'),**at(q,'fixed_'))
 for y in np.unique(c[:,1].round(4)):
  layer=np.flatnonzero(abs(c[:,1]-y)<6e-5);assert len(layer)in(96,192)
  rings=layer[b.rad(c[layer]).argsort()].reshape(-1,48)
  for k,a1 in enumerate(rings,1):
   band.append(dict(case=tag,y_m=c[a1,1].mean(),layer_from_inner=k,radius_m=b.rad(c[a1]).mean(),n=len(a1),
    mean_dr_mm=dr[a1].mean()*1e3,mean_hoop_MPa=st[a1].mean(),max_hoop_MPa=st[a1].max(),mean_vertical_MPa=sy[a1].mean(),
    mean_radial_MPa=sr[a1].mean(),peak_s1_MPa=s1[a1].max(),min_s3_MPa=s3[a1].min(),mean_eps_hoop_micro=et[a1].mean()*1.e6))
 print(tag,*[round(z[k],5)for k in ('radial_normal_MN','radial_shear_MN','peak_s1_MPa','peak_hoop_MPa','peak_vertical_MPa','peak_angle_to_tangent_deg','peak_dr_mm','peak_centre_hoop_microstrain','max_hoop_estimation_error_MPa','fixed_hoop_MPa')])
 return z
if __name__=='__main__':
 zero='zero'in sys.argv;dest=P('data_tangent' if zero else 'data_fine');dest.mkdir(exist_ok=True)
 band=[];d={}
 for tag in (['GR','GB','ZR','ZB']if zero else ['REF','G0','R60','GR','B60','GB','M4','GM']):
  ref=d['G'+tag[-1]] if tag.startswith('Z')else None
  d[tag]=analyse(tag,ref)
 save('hoop',list(d.values()));save('hoop_bands',band)