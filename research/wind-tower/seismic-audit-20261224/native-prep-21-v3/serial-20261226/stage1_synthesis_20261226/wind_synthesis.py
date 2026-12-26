"""Re-audit archived native A100 wind perturbations. No modification to raw data or ODB calls."""
from pathlib import Path as P
import re, json, hashlib, io
from zipfile import ZipFile
import numpy as np
import pandas as pd
assert __debug__
W=P('../../../W98')
H=W/'static/strain/DMP/A100_SOLVE'
G=P('../NEW21_I8R_R05_A100/geometry')
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def js(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def wr(name,rows):
 d=pd.DataFrame(rows);assert len(d)
 d.to_csv('wind_'+name+'.csv',index=False,float_format='%.12g',lineterminator='\n')
def check(d,job):
 s=d/(job+'.sta');m=d/(job+'.msg');t=s.read_text(errors='replace')
 assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in t and re.search(r'(?m)^\s*0\s+ERROR MESSAGES',m.read_text(errors='replace')),d
 if job=='run':assert re.search(r'(?m)^\s*4\s+119990\s',t)
 else:assert all(re.search(r'(?m)^\s*'+str(i)+r'\s+1\s',t) for i in range(3,7))
 return sha(s),sha(m)
def vm(a):
 x,y,z,u,v,w=a.T
 return np.sqrt(((x-y)**2+(y-z)**2+(x-z)**2)/2+3*(u*u+v*v+w*w))
def principal(a):
 e=np.linalg.eigvalsh(a[:,[0,3,4,3,1,5,4,5,2]].reshape(-1,3,3))
 return e[:,2],e[:,0]
def sample(case,metric,value,t=None,element=None,ip=None):
 assert np.isfinite(value)
 events.append(dict(case=case,metric=metric,value=float(value),time_s=t,element=element,ip=ip))
def put(case,metric,a,dt=.25,mode='max'):
 x=np.asarray(a);assert x.shape==((2401,) if dt==.25 else (119991,)) and np.isfinite(x).all()
 i=x.argmax() if mode=='max' else x.argmin()
 sample(case,metric,x[i],min(i*dt,599.95))
def filtered(path,need):
 # Select exact rows while hashing the extracted CSV. Hash check does not imply cloud readback.
 h=hashlib.sha256();data=io.BytesIO();seek=re.compile(need)
 with path.open('rb') as f:
  header=f.readline();h.update(header);data.write(header)
  while True:
   b=f.read(4*1024**2)
   if not b:break
   b+=f.readline();h.update(b)
   for m in seek.finditer(b):data.write(m.group())
 data.seek(0)
 return pd.read_csv(data),h.hexdigest()
def steps(t,n=2401):
 assert np.array_equal(t.frame,np.arange(n))
 assert np.max(abs(t.t_s-np.minimum(np.arange(n)*.25,599.95)))<.00005
def main():
 global events
 events=[];sources=[];meta=[]
 q=pd.concat([pd.read_csv(W/i/'wind_screen.csv') for i in ['17734864929','17735906936']],ignore_index=True).set_index('case_id')
 with ZipFile(W/'static/A100_IR120_70_56_STATIC.zip') as z:
  pose=pd.read_csv(z.open('all_56_poses_actual_deck_projection.csv'))
 pose=pose[pose.model=='A100']
 assert len(pose)==56
 V=H/'verified';r=js(H/'SOLVE_RECEIPT.json')
 assert r['completed'] and not r['exit_code'] and sha(H/'A100_EWM_STATIC.inp')==r['input_sha256']
 sta,msg=check(H,'A100_EWM')
 s=pd.read_csv(V/'case_summary.csv').set_index('step');e=pd.read_csv(H/'ring72.csv');cuts=pd.read_csv(H/'cut143.csv')
 t=np.load(V/'stress_base_and_increment.npz');g=np.load(G/'geometry.npz')
 assert len(e)==72*4 and len(cuts)==143*4 and len(s)==4
 bt=pd.read_csv(H/'balance.csv');assert len(bt)==4 and bt.iloc[:,2:].abs().max().max()<1e-5
 f='FLANGE_SOLID';c='CSEG_31';steel='SSEG_01';p='PT_36X15P2'
 for step,row in s.iterrows():
  case=step+'_A100';speed=int(step[1:3]);a=pose[pose.speed_mps==speed].copy()
  rx=np.array([row.RF_X_N,row.RF_Y_N,row.RF_Z_N,row.M_X_Nm,row.M_Y_Nm,row.M_Z_Nm])
  eq=a[['base_FX_N','base_FY_N','base_FZ_N','base_MX_Nm','base_MY_Nm','base_MZ_Nm']].to_numpy()
  err=np.linalg.norm((eq+rx)/[1e6,1e6,1e6,1e8,1e8,1e8],axis=1);j=err.argmin()
  assert err[j]<1e-5 and np.sort(err)[1]>1e-5,(step,err[j],a.iloc[j])
  state=a.iloc[j]
  key='M' if '_M_' in step else 'F'
  joint=np.hypot(a['joint_'+key+'X_N'+('m' if key=='M' else '')],a['joint_'+key+'Z_N'+('m' if key=='M' else '')]);assert abs(joint.iloc[j]/joint.max()-1)<1e-9
  meta.append(dict(case=case,speed_mps=speed,kind='static',yaw_deg=state.yaw_deg,azimuth_deg=state.azimuth_deg,Fh_ratio=state.base_Fh_N/a.base_Fh_N.max(),Mh_ratio=state.base_Mh_Nm/a.base_Mh_Nm.max()))
  sources.append(dict(case=case,inp_sha256=r['input_sha256'],sta_sha256=sta,msg_sha256=msg,stress_sha256=sha(V/'stress_base_and_increment.npz'),ring_sha256=sha(H/'ring72.csv'),base_sha256=sha(V/'case_summary.csv'),cuts_sha256=sha(H/'cut143.csv')))
  top=e[(e.step==step)&(e.ring=='R46_36_U')].iloc[0]
  sample(case,'U158_m',np.hypot(top.dUx,top.dUz));sample(case,'U160_m',row.RNA_delta_horizontal_m)
  sample(case,'base_dM_MNm',np.hypot(row.M_X_Nm,row.M_Z_Nm)*1e-6)
  for cid,k in [('CUT123','C31'),('CUT125','FL'),('CUT127','S01')]:
   v=cuts[(cuts.step==step)&(cuts.cut==cid)].iloc[0];sample(case,k+'_dM_MNm',np.hypot(v.dMx,v.dMz)*1e-6)
  def aS(part):return t[part+'-1_base_S_MPa']+t[step+'_'+part+'-1_delta_S_MPa']
  def site(part,metric,vals,mode='max',mask=None):
   z=vals.copy()
   if mask is not None:z[~mask]=-np.inf
   ii=z.argmax() if mode=='max' else z.argmin()
   el,ip=t[part+'-1_element_ip'][ii]
   sample(case,metric,z[ii],None,int(el),int(ip))
   return z[ii]
  idx=t[f+'-1_element_ip']
  assert np.array_equal(idx[:,0],np.repeat(g[f+'_elements'],8)) and np.array_equal(idx[:,1],np.tile(np.arange(1,9),6912))
  mask=g['FLANGE_IP_RADIUS'].ravel()<2.35
  vv=vm(aS(f));vi=site(f,'inner_VM_MPa',vv,mask=mask);vo=site(f,'outer_VM_MPa',vv,mask=~mask)
  assert np.allclose([max(vi,vo),vo],[row.flange_VM_total_MPa,row.outer_VM_total_MPa])
  assert np.isclose(site(steel,'S01_VM_MPa',vm(aS(steel))),row.steel_bottom_VM_total_MPa)
  u,v=principal(aS(c));assert np.isclose(site(c,'C31_S1_MPa',u),row.concrete_top_S1_total_MPa)
  site(c,'C31_S3_MPa',v,'min')
  for part,label in [('CSEG_01','C01'),('CSEG_17','C17')]:site(part,label+'_S3_MPa',principal(aS(part))[1],'min')
  pt=aS(p)[:,0];assert len(pt)==36
  site(p,'PTmax_MPa',pt);site(p,'PTmin_MPa',pt,'min')
  sample(case,'PTsum_max_MN',pt.sum()*.00112)
  print(case,state.yaw_deg,state.azimuth_deg,flush=True)
 for d in sorted((W/'screen').glob('*A100')):
  case=d.name;v=d/'verified';r=js(v/'summary.json');s=q.loc[r['case_id']]
  assert case==r['case_id']+'_A100' and r['model']=='A100'
  assert r['status']=='EXTRACTED' and r['field_frames']==2401 and r['RNA']['samples']==119991 and not r['missing_strain_frames'] and not r['missing_RF_frames']
  assert [r[k] for k in ['ring_count','region_count','reference_cut_count']]==[72,37,143]
  sta,msg=check(d,'run')
  j=js(d/'job.json');assert r['source_deck_sha256']==j['deck_sha256']==sha(d/'run.inp')
  assert js(d/'remote_verified.json')['sha256'].lower()==js(d/'local_archive.json')['Hash'].lower()
  assert s.input_npz_sha256==j['source_input_sha256'],(case,s.input_npz_sha256,j['source_input_sha256'])
  meta.append(dict(case=case,speed_mps=s.speed_mps,kind='dynamic',yaw_deg=s.yaw_deg,seed_index=s.seed_index,bts_sha256=s.bts_sha256,field_dt_s=.25,rna_dt_s=.005,end_s=599.95))
  hist=pd.read_csv(v/'RNA_reference.csv')
  assert len(hist)==119991 and np.max(abs(hist.t_s-np.arange(len(hist))*.005))<.00005
  for m,k in [('U160_m','U_horizontal_m'),('A160_mps2','A_horizontal_abs')]:put(case,m,hist[k],.005)
  top,ht=filtered(v/'ring_history.csv',rb'(?m)^\d+,[^,\r\n]+,R46_36_U,[^\n]*\n')
  steps(top);assert np.allclose(top.height_m,158)
  put(case,'U158_m',np.hypot(top.U1_rel_m,top.U3_rel_m));put(case,'A158_mps2',np.hypot(top.A1_abs,top.A3_abs))
  base=pd.read_csv(v/'base_reactions.csv');base=base[base.support_group=='ALL'];steps(base)
  put(case,'base_dM_MNm',np.hypot(base.delta_Mx_Nm,base.delta_Mz_Nm)*1e-6)
  st=pd.read_csv(v/'critical_stress_peaks.csv')
  for z,k,m in [('FLANGE_R_LT_2P35','VM_max_MPa','inner_VM_MPa'),('FLANGE_R_GE_2P35','VM_max_MPa','outer_VM_MPa'),('SSEG_01','VM_max_MPa','S01_VM_MPa'),('CSEG_31','S1_max_MPa','C31_S1_MPa'),('CSEG_31','S3_min_MPa','C31_S3_MPa'),('CSEG_17','S3_min_MPa','C17_S3_MPa'),('CSEG_01','S3_min_MPa','C01_S3_MPa'),('PT_36X15P2','S11_total_max_MPa','PTmax_MPa'),('PT_36X15P2','S11_total_min_MPa','PTmin_MPa')]:
   r0=st[(st.region==z)&(st.metric==k)]
   assert len(r0)==1
   row=r0.iloc[0];tt=min(.25*row.frame,599.95);assert abs(tt-row.t_s)<.00005
   sample(case,m,row.value_MPa,tt,int(row.element),int(row.ip))
  pt=pd.read_csv(v/'PT_stress_frames.csv');steps(pt);put(case,'PTsum_max_MN',pt.sum_axial_force_MN)
  cuts,hc=filtered(v/'section_resultants.csv',rb'(?m)^\d+,[^,\r\n]+,CUT12[357],[^\n]*\n')
  for cid,k in [('CUT123','C31'),('CUT125','FL'),('CUT127','S01')]:
   sub=cuts[cuts.cut==cid];steps(sub)
   put(case,k+'_dM_MNm',np.hypot(sub.delta_Mx_Nm,sub.delta_Mz_Nm)*1e-6)
  sources.append(dict(case=case,inp_sha256=j['deck_sha256'],sta_sha256=sta,msg_sha256=msg,stress_sha256=sha(v/'critical_stress_peaks.csv'),ring_sha256=ht,base_sha256=sha(v/'base_reactions.csv'),cuts_sha256=hc,pt_sha256=sha(v/'PT_stress_frames.csv'),rna_sha256=sha(v/'RNA_reference.csv')))
  print(case,'verified',flush=True)
  wr('events',events);wr('sources',sources);wr('inputs',meta)
 assert len(meta)==19
if __name__=='__main__':main()
