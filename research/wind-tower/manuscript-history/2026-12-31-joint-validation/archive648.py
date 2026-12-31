"""Read archived G648 variant without inferring missing spatial fields.
C and S all frames. F only frames present in the original cache.
"""
import numpy as np,json,zipfile,sys,io,hashlib,pandas as pd
from pathlib import Path as P
from series import older,vm,principal,zones,sigma,csvout
def recover(root):
 d=root/'Release7_20261229/evidence'
 audit=pd.read_csv(root/'V32_Audit_20261231/archive_inputs.csv')
 orig=older(root,'G648','WE')
 log=[]
 def pack(tag):
  f=d/('CONC10_'+tag+'.zip')
  with f.open('rb') as s:h=hashlib.file_digest(s,'sha256').hexdigest()
  direct=audit[(audit.model=='CONC10')&(audit.file_kind==tag)]
  if len(direct):assert direct.iloc[0].sha256==h
  log.append(dict(file=f.name,bytes=f.stat().st_size,sha256=h,prior_hash_matched=len(direct)))
  return zipfile.ZipFile(f)
 r={};blocks={'C':'CSEG_31-1','S':'SSEG_01-1','F':'FLANGE_SOLID-1'}
 with pack('structure') as z:
  m=json.loads(z.read('meta.json'));g=np.load(io.BytesIO(z.read('geometry.npz')));p=np.load(io.BytesIO(z.read('preload.npz')))
  for k,part in blocks.items():
   r[k+'_xyz']=g[part+'_xyz'].astype(float);r[k+'_cn']=g[part+'_conn'].astype(int)
   count=len(r[k+'_cn']);n=1 if k=='C' else 8
   assert np.array_equal(g['S_'+part+'_el'],np.repeat(np.arange(1,count+1),n))
   assert np.array_equal(g['S_'+part+'_ip'],np.tile(np.arange(1,n+1),count))
   for step in ['PT_BALANCE','Gravity']:
    entry,=[key for key,value in m['initial'].items() if value[:3]==[step,'S',part]]
    assert np.array_equal(p[entry+'_el'],g['S_'+part+'_el']) and np.array_equal(p[entry+'_ip'],g['S_'+part+'_ip'])
    r[step+'_'+k]=p[entry]
  assert np.array_equal(r['F_cn'],orig.F_cn) and np.max(abs(r['F_xyz']-orig.F_xyz))<.00001
  cuts={};i=0
  for name in m['tower_order']['S']:
   n=m['dynamic'][name]['n'];cuts[name]=slice(i,i+n);i+=n
  assert i==m['cache_shapes']['S_tower'][0]
 with pack('peaks') as z:
  peak=pd.read_csv(z.open('per_frame.csv'));assert len(peak)==541
  for frame in [237,242,374]:
   q=np.load(io.BytesIO(z.read('flange_signed_frame_%05d.npz'%frame)))
   assert int(q['frame'])==frame
   r['F_'+str(frame)]=q['deltaS_Pa']
   a=vm((r['Gravity_F'].astype(float)+r['F_'+str(frame)])*1.e-6)
   for k,ix in zones(orig).items():assert abs(a[ix].max()-peak.loc[frame,k+'_total_MPa'])<.00001
  env=np.load(io.BytesIO(z.read('flange_envelopes.npz')))
  r['F_envelope']=env['ip_max_vm']
  r['F_zone']=env['zone_series']
 for k in ['C','S']:r[k+'_delta']=np.empty((541,)+r['Gravity_'+k].shape,'f4')
 last=0
 for j in range(8):
  with pack('solids_%03d'%j) as z:
   loc=json.loads(z.read('frames.json'));assert loc['frame_start']==last
   data=np.load(io.BytesIO(z.read('S_tower.npy')))
   assert len(data)==loc['frame_stop']-last
   for k in ['C','S']:r[k+'_delta'][last:loc['frame_stop']]=data[:,cuts['S_'+blocks[k]]]
   last=loc['frame_stop'];del data
 assert last==541
 v=principal((r['Gravity_C'].astype(float)+r['C_delta'])*1.e-6)
 e=[abs(v[:,:,2].max(axis=1)-peak.C31_total_MPa).max(),abs(v[:,:,0].min(axis=1)-peak.compression_total_MPa).max(),abs(vm((r['Gravity_S'].astype(float)+r['S_delta'])*1.e-6).max(axis=1)-peak.S01_total_MPa).max()]
 print('crosscheck',e);assert max(e)<.00001
 np.savez_compressed('G648_available.npz',**r)
 csvout('archive648_sources',log)
if __name__=='__main__':recover(P(sys.argv[1]).resolve())
