"""Read-only Abaqus ODB check. Output contains summaries and five original stress fields.
Run from a separate audit folder using abaqus python odb_read.py path/to/run.odb
"""
from odbAccess import openOdb
from abaqusConstants import INTEGRATION_POINT
import csv,hashlib,os,sys,time,json
from pathlib import Path
import numpy as np
p=Path(sys.argv[1]).resolve()
def digest():
 h=hashlib.sha256()
 with open(str(p),'rb') as f:
  while True:
   b=f.read(8*1024*1024)
   if not b:break
   h.update(b)
 return h.hexdigest()
assert p.suffix.lower()=='.odb' and p.is_file() and not p.with_suffix('.lck').exists()
if Path('baseline_verified.json').exists():raise RuntimeError('Existing audit present. Use a fresh output directory.')
source_hash=digest();mtime=p.stat().st_mtime_ns
fl='FLANGE_SOLID-1';st='SSEG_01-1';co='CSEG_31-1';pt='PT_36X15P2-1'
def stress(frame):
 result={}
 for b in frame.fieldOutputs['S'].bulkDataBlocks:
  if not b.instance or b.position!=INTEGRATION_POINT:continue
  part=b.instance.name
  if part not in (fl,st,co,pt):continue
  assert part not in result
  if part==pt:
   assert b.componentLabels[0]=='S11'
  if part!=pt:
   assert list(b.componentLabels)==['S11','S22','S33','S12','S13','S23']
   assert b.localCoordSystem is None or not len(b.localCoordSystem)
  if part==fl:
   assert np.array_equal(b.elementLabels,labels) and np.array_equal(b.integrationPoints,ips)
  result[part]=np.asarray(b.data,dtype=np.float64).reshape(len(b.elementLabels),-1)*1.e-6
 assert len(result)==4 and result[fl].shape==(110592,6)
 return result
def vm(s):
 dev=s[:,:3]-s[:,:3].mean(axis=1)[:,None]
 return np.sqrt(1.5*np.einsum('ij,ij->i',dev,dev)+3.*np.einsum('ij,ij->i',s[:,3:],s[:,3:]))
def principal(s):
 h=s[:,[0,3,4,3,1,5,4,5,2]].reshape(-1,3,3)
 return np.linalg.eigvalsh(h)
labels=np.repeat(np.arange(1,13825),8);ips=np.tile(np.arange(1,9),13824)
print('ODB read only',source_hash,flush=True)
db=openOdb(path=str(p),readOnly=True)
try:
 inst=db.rootAssembly.instances[fl]
 xyz=np.array([n.coordinates for n in inst.nodes],float)
 ids=np.array([n.label for n in inst.nodes])
 el=np.array([i.label for i in inst.elements]);cn=np.array([i.connectivity for i in inst.elements])
 assert np.array_equal(ids,np.arange(1,len(ids)+1)) and np.array_equal(el,np.arange(1,len(el)+1))
 assert len(el)==13824 and all(e.type=='C3D8I' for e in inst.elements)
 centers=xyz[cn-1].mean(axis=1)
 inner=np.repeat(np.hypot(centers[:,0],centers[:,2])<2.35,8)
 step=db.steps['WE_114_D05'];assert len(step.frames)==541
 g=stress(db.steps['Gravity'].frames[-1])
 preload=stress(db.steps['PT_BALANCE'].frames[-1])
 fields={'gravity':g[fl],'preload':preload[fl],'xyz':xyz,'connectivity':cn,'mask':inner}
 maxima=np.full(len(labels),-np.inf);fmax=np.zeros(len(labels),dtype=np.int32)
 online=np.full(len(labels),-np.inf);lists=[]
 for i,frame in enumerate(step.frames):
  t=float(frame.frameValue);assert abs(t-min(134.995,.25*i))<2e-5
  delta=stress(frame)
  stress_total=delta[fl]+g[fl]
  v=vm(stress_total)
  assert np.isfinite(v).all()
  fmax[v>maxima]=i;maxima=np.maximum(v,maxima)
  if t>=30:online=np.maximum(v,online)
  if i in (237,242,374):fields['frame_'+str(i)]=stress_total
  concrete=principal(g[co]+delta[co]);strand=(g[pt]+delta[pt])[:,0]
  assert len(strand)==36
  lists.append([i,t,vm(g[st]+delta[st]).max(),concrete.max(),concrete.min(),v[inner].max(),v[~inner].max(),strand.max(),strand.sum()*.00112])
  if i%100==0:print('checked',i,'of',len(step.frames),flush=True)
 fields.update(envelope=maxima,envelope_frame=fmax,post=online)
 version=str(db.jobData.version)
finally:db.close()
assert source_hash==digest() and mtime==p.stat().st_mtime_ns
np.savez_compressed('baseline_fields.npz',**fields)
with open('baseline_peaks.csv','w',encoding='utf-8',newline='') as f:
 w=csv.writer(f,lineterminator='\n');w.writerow('frame t_s S01_total_MPa C31_total_MPa compression_total_MPa inner_total_MPa outer_total_MPa strand_total_MPa PT_sum_MN'.split());w.writerows(lists)
with open('baseline_verified.json','w',encoding='utf-8') as f:
 json.dump(dict(abaqus=version,odb_bytes=p.stat().st_size,sha256=source_hash,read_only=True,unchanged=True,frames=len(lists),integration_points=len(maxima),step='WE_114_D05',inner_count=int(inner.sum())),f,indent=2)
print('verified',source_hash,version,len(lists))
