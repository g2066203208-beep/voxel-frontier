"""Compare archived control fields with the archived peak table, without Abaqus.
Uses a symmetric eigenproblem for concrete stresses and a deviator norm for steel.
Run read_verified.py --check separately for a full-volume checksum check.
"""
from read_verified import Readback,ROOT,require
import numpy as np
import sys,csv,json,io
def rank_stress(q):
 a=np.zeros((len(q),3,3),dtype=np.float64)
 a[:,0,0],a[:,1,1],a[:,2,2],a[:,0,1],a[:,0,2],a[:,1,2]=q.T
 a[:,1,0]=a[:,0,1];a[:,2,0]=a[:,0,2];a[:,2,1]=a[:,1,2]
 ev=np.linalg.eigvalsh(a)
 vm=np.sqrt(1.5*np.sum((ev-np.mean(ev,axis=1)[:,None])**2,axis=-1))
 return vm,ev[:,-1],ev[:,0]
def check(k,folder=ROOT/'evidence',records=ROOT/'cases'):
 z=Readback(k,folder,records)
 rows=z.rows()
 with z.open(k+'_native.zip')as f:
  target=[p for p in csv.DictReader(io.StringIO(f.read('prior_output/peaks.csv').decode('utf-8-sig'))) if p['source']=='all_IP' and p['scope']in ('from_start','post_onset')]
 with z.open(k+'_structure.zip')as f:
  geo=np.load(io.BytesIO(f.read('geometry.npz')),allow_pickle=False)
  pre=np.load(io.BytesIO(f.read('preload.npz')),allow_pickle=False)
 with z.open(k+'_peaks.zip')as f:
  env=np.load(io.BytesIO(f.read('flange_envelopes.npz')),allow_pickle=False)
  tw=np.load(io.BytesIO(f.read('tower.npz')),allow_pickle=False)
  mask=env['inner_mask'].astype(bool)
  require(tw['ring'].shape==(len(rows),72,9),'ring size')
  require(tw['support_force_moment_increment'].shape==(len(rows),6),'support size')
  require(tw['PT_total_MPa'].shape==(len(rows),36),'PT size')
  require(tw['t_RNA'].shape[0]==z.data['rna_samples'],'RNA samples')
 tt=tw['time_s']
 require(np.max(np.abs(tt-np.array([float(q['t_s']) for q in rows])))<1e-7,'field time')
 # Compare by load interval, retaining both intervals for strong-wind records.
 delay={'W01':50,'W06':30}.get(k,30)
 by_frame={}
 for row in target:
  r=row['region'];begin=delay if row['scope']=='post_onset' else 0
  v=np.array([float(i[r+'_total_MPa'])for i in rows])
  i0=int(np.searchsorted(tt,begin-1e-5))
  pos=i0+int((np.argmin if r=='compression' else np.argmax)(v[i0:]))
  require(int(row['frame'])==pos and abs(v[pos]-float(row['signed_MPa']))<0.002,k+' interval '+r)
  by_frame.setdefault(pos,[]).append(row)
 seen=set();worst=0.;nr=0
 for j in z.data['flange_tensor_frames']:
  md,time,f=z.frame_arrays(j)
  dyn=md['dynamic'];tbl=rows[j]
  def total(inst,ds):
   (pre_s,)=[name for name,d in md['initial'].items() if d[:3]==['Gravity','S',inst]]
   require(np.array_equal(geo['S_'+inst+'_el'],pre[pre_s+'_el']),'element order')
   require(np.array_equal(geo['S_'+inst+'_ip'],pre[pre_s+'_ip']),'integration point order')
   return (pre[pre_s].astype(float)+ds.astype(float))*1e-6
  def tower(inst):
   offset=0
   for tag in md['tower_order']['S']:
    n=dyn[tag]['n']
    if tag=='S_'+inst:return total(inst,f['S_tower'][offset:offset+n])
    offset+=n
   raise ValueError(inst)
  fl='FLANGE_SOLID-1';cc='CSEG_31-1';ss='SSEG_01-1';pt='PT_36X15P2-1'
  local=rank_stress(total(fl,f['flange_deltaS_Pa']))
  steel=rank_stress(tower(ss))[0];_,ct,cp=rank_stress(tower(cc))
  force=total(pt,f['S_PT'])[:,0]
  require(abs(float(tbl['PT_sum_MN'])-sum(force)*.00112)<.0001,'strand force')
  result={'S01':(steel,ss),'C31':(ct,cc),'compression':(cp,cc),'strand':(force,pt)}
  for s,idx in enumerate((mask,~mask)):
   region=['inner','outer'][s]
   for vi,q in enumerate(local):
    exp=env['zone_series'][j,s,vi]
    v=float((np.min if vi==2 else np.max)(q[idx]))
    err=abs(v-exp[0]);worst=max(worst,err)
    require(err<0.002,'flange eigenvalue '+str((k,j,s,vi,v,exp[0])))
    nr+=1
   result[region]=(np.where(idx,local[0],-np.inf),fl)
  for r,(arr,name)in result.items():
   v=float((np.min if r=='compression' else np.max)(arr))
   predicted=float(tbl[r+'_total_MPa'])
   el=int(float(tbl[r+'_element']));ip=int(float(tbl[r+'_ip']))
   pick=np.flatnonzero((geo['S_'+name+'_el']==el)&(geo['S_'+name+'_ip']==ip))
   require(len(pick)==1,'label not unique')
   err=max(abs(v-predicted),abs(float(arr[pick[0]])-predicted))
   worst=max(worst,err);nr+=1
   require(err<0.002,'archived critical field '+str((k,j,r,v,predicted,err)))
  for row in by_frame.get(j,[]):
   r=row['region']
   require(int(row['element'])==int(float(tbl[r+'_element'])) and int(row['ip'])==int(float(tbl[r+'_ip'])),'location')
   seen.add((row['scope'],r))
 require(len(target)==len(seen),'missing checks')
 return dict(case=k,independent_tensor_checks=nr,max_error_MPa=worst,stored_fields=len(z.data['flange_tensor_frames']),original_peaks_checked=len(seen),source_intervals=sorted(set(s for s,r in seen)),results='PASS')
if __name__=='__main__':
 for name in sys.argv[1:]:print(json.dumps(check(name)),flush=True)
