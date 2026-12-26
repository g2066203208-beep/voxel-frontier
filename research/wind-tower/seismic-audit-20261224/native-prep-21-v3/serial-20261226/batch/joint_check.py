import numpy as np,csv,json,hashlib,zipfile,sys
from pathlib import Path
from wind_read import fsha
assert __debug__
key=sys.argv[1];p=Path.cwd();assert p.name==key;o=p/'joint_v1';v=p/'verified'
j=json.load(open(p/'job.json'))
assert j['case_id']+'_'+j['model']==key and j['model']=='A100'
d=dict(np.load(o/'joint.npz',allow_pickle=False))
assert all(np.isfinite(a).all() for a in d.values() if a.dtype.kind=='f')
peaks=list(csv.DictReader(open(v/'critical_stress_peaks.csv')))
checks=[];frames=d['frame'];times=d['time_s']
assert np.allclose(d['PT_total_kN'],(d['PT_base_MPa']+d['PT_increment_MPa'])*1.12)
assert len(set(np.round(d['PT_angle_deg'],3)))==36
with open(o/'tendons.csv','w',newline='') as file:
 w=csv.writer(file);w.writerow(['frame','t_s','element','theta_deg','initial_MPa','delta_MPa','total_kN'])
 for i,t in zip(frames,times):
  assert abs(d['PT_time_s'][i]-t)<.001
  for n in np.argsort(d['PT_angle_deg']):w.writerow([i,t,d['PT_36X15P2_element'][n],d['PT_angle_deg'][n],d['PT_base_MPa'][n],d['PT_increment_MPa'][i,n],d['PT_total_kN'][i,n]])
with open(o/'profiles.csv','w',newline='') as file:
 w=csv.writer(file);w.writerow('frame,t_s,part,element,ip,r_m,y_m,angle_deg,Srr_MPa,Stt_MPa,Syy_MPa,Srt_MPa,Sry_MPa,Sty_MPa,VM_MPa,S1_MPa,S3_MPa'.split(','))
 for part in ['FLANGE_SOLID','CSEG_31','SSEG_01']:
  x,y,z=np.moveaxis(d[part+'_ip_xyz_m'],-1,0);r=np.hypot(x,z);c=x/r;s=z/r
  angle=np.degrees(np.arctan2(z,x))%360
  for l,(i,t) in enumerate(zip(frames,times)):
   a=d[part+'_gravity_S_MPa']+d[part+'_delta_S_MPa'][l]
   X,Y,Z,L,M,N=np.moveaxis(a,-1,0)
   rr=c*c*X+s*s*Z+2*c*s*M;tt=X+Z-rr;rt=(c*c-s*s)*M+c*s*(Z-X);ry=c*L+s*N;ty=c*N-s*L
   vm=np.sqrt(((rr-tt)**2+(tt-Y)**2+(Y-rr)**2)/2+3*(rt**2+ry**2+ty**2))
   eig=np.linalg.eigvalsh(a[:,:,[0,3,4,3,1,5,4,5,2]].reshape(*r.shape,3,3))
   assert np.allclose(vm,np.sqrt(1.5*((eig-eig.mean(-1,keepdims=True))**2).sum(-1)),atol=1e-7)
   for row in peaks:
    reg=row['region'];m=row['metric']
    if int(row['frame'])!=i:continue
    if reg.startswith('FLANGE_R_') and part=='FLANGE_SOLID' and m=='VM_max_MPa':mask=r<2.35 if '_LT_' in reg else r>=2.35;metric=vm
    elif reg==part and ((part=='SSEG_01' and m=='VM_max_MPa') or (part=='CSEG_31' and m in ['S1_max_MPa','S3_min_MPa'])):
     mask=r>0;metric=vm if m.startswith('VM') else eig[:,:,2 if m.startswith('S1') else 0]
    else:continue
    e=int(row['element']);ip=int(row['ip']);idx=(list(d[part+'_element']).index(e),ip-1)
    val=metric[idx];ext=(metric[mask].min() if 'min' in m else metric[mask].max())
    assert mask[idx] and abs(val-ext)<1e-6 and abs(val-float(row['value_MPa']))<1e-5 and abs(float(row['t_s'])-t)<.001
    checks.append([reg,m,int(i),float(t),e,ip,float(val),float(angle[idx])])
   for b,h in np.ndindex(r.shape):
    w.writerow([i,t,part,d[part+'_element'][b],h+1]+[format(q[b,h],'.9g') for q in [r,y,angle,rr,tt,Y,rt,ry,ty,vm,eig[:,:,2],eig[:,:,0]]])
assert len(checks)==5
info=dict(key=key,deck=j['deck_sha256'],checks=checks,frame_count=len(frames),angle='X toward Z, degrees; axial Y. Reference integration points, not extrapolated surfaces.',stress='MPa, gravity plus perturbation once. Radius split 2.35 m. No slip or damage inference.',files={n:fsha(o/n) for n in ['joint.npz','profiles.csv','tendons.csv']})
(o/'receipt.json').write_text(json.dumps(info,indent=2))
a=Path(key+'_joint.zip')
with zipfile.ZipFile(a,'x',8,compresslevel=3) as z:
 for n in list(info['files'])+['receipt.json']:z.write(o/n,n)
 for n in ['joint_read.py','joint_check.py','wind_read.py']:z.write(n)
with zipfile.ZipFile(a) as z:assert z.testzip() is None
print(checks,a.stat().st_size,fsha(a))
