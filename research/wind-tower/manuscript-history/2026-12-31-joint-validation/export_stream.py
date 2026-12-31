"""Use abaqus python export_odb.py <source.odb> <new folder>. No write access to the ODB.
Preserve signed stress increments, single precision as stored, and ordered paired labels.
"""
from odbAccess import openOdb
from abaqusConstants import INTEGRATION_POINT
import numpy as np
import sys,hashlib,json,time
from pathlib import Path as P
f=P(sys.argv[1]).resolve();out=P(sys.argv[2]).resolve()
assert __debug__ and f.drive.upper()==out.drive.upper()=='D:' and f.is_file() and not f.with_suffix('.lck').exists()
assert not out.exists()
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as r:
  for b in iter(lambda:r.read(8<<20),b''):h.update(b)
 return h.hexdigest()
old=f.stat().st_mtime_ns;hs=sha(f)
db=openOdb(path=str(f),readOnly=True)
names={'F':'FLANGE_SOLID-1','C':'CSEG_31-1','S':'SSEG_01-1','P':'PT_36X15P2-1'}
rev={n:k for k,n in names.items()};data={};order={}
def stress(frame):
 a={}
 for b in frame.fieldOutputs['S'].bulkDataBlocks:
  if b.position!=INTEGRATION_POINT or not b.instance or b.instance.name not in rev:continue
  key=rev[b.instance.name]
  assert key not in a and (key=='P' or list(b.componentLabels)==['S11','S22','S33','S12','S13','S23'])
  if key=='P':assert b.componentLabels[0]=='S11' and len(b.elementLabels)==36
  else:assert b.localCoordSystem is None or not len(b.localCoordSystem)
  lab=np.asarray(b.elementLabels);ip=np.asarray(b.integrationPoints)
  if key not in order:
   n=len(data[key+'_cn']);nip=len(lab)//n
   assert len(lab)==n*nip and nip in [1,8]
   i=np.lexsort((ip,lab))
   assert np.array_equal(lab[i],np.repeat(np.arange(1,n+1),nip)) and np.array_equal(ip[i],np.tile(np.arange(1,nip+1),n))
   order[key]=(lab.copy(),ip.copy(),None if np.array_equal(i,np.arange(len(i))) else i)
  orig,idx,perm=order[key]
  assert np.array_equal(lab,orig) and np.array_equal(ip,idx)
  v=np.asarray(b.data,dtype=np.float32).reshape(len(lab),-1)
  assert np.isfinite(v).all()
  a[key]=v.copy() if perm is None else v[perm]
 assert len(a)==4
 return a
meta={'sha256':hs,'bytes':f.stat().st_size,'version':str(db.jobData.version),'read_only':True,'modes':30,'step':{},'part':{},'stress':'Pa, signed increments; add Gravity once, then derive invariants','axes':'global, Y vertical'}
try:
 out.mkdir()
 for key,name in names.items():
  part=db.rootAssembly.instances[name]
  assert np.array_equal([n.label for n in part.nodes],np.arange(1,len(part.nodes)+1)) and np.array_equal([e.label for e in part.elements],np.arange(1,len(part.elements)+1))
  data[key+'_xyz']=np.array([n.coordinates for n in part.nodes],float)
  data[key+'_cn']=np.array([e.connectivity for e in part.elements],np.int32)
  meta['part'][key]=dict(name=name,node=len(part.nodes),element=len(part.elements),type=list(set(e.type for e in part.elements)))
 data['freq']=np.array([fr.frequency for fr in db.steps['MODAL_30'].frames if fr.mode>0])
 assert data['freq'].shape==(30,) and np.all(data['freq']>0)
 for s in ['PT_BALANCE','Gravity']:
  fr=db.steps[s].frames[-1];assert abs(float(fr.frameValue)-1.)<1.e-6
  for key,arr in stress(fr).items():data[s+'_'+key]=arr
 np.savez_compressed(str(out/'base.npz'),**data)
 for s in db.steps.keys():
  if s not in ('E_D05','W_114','WE_114_D05'):continue
  step=db.steps[s];n=len(step.frames);target=421 if s=='E_D05' else 541
  assert n==target
  mo=out/s;mo.mkdir();mem={};t=[];idlist=[]
  for k in names:
   mem[k]=(mo/(k+'.npy')).open('xb',buffering=8*1024*1024)
   np.lib.format.write_array_header_1_0(mem[k],dict(descr='<f4',fortran_order=False,shape=(n,)+data['Gravity_'+k].shape))
  for i,frame in enumerate(step.frames):
   t.append(float(frame.frameValue));idlist.append(int(frame.incrementNumber))
   assert abs(t[-1]-min((target-1)*.25-.005,.25*i))<2e-5 and idlist[-1]==min((target-1)*50-1,50*i)
   for k,v in stress(frame).items():
    assert v.shape==data['Gravity_'+k].shape
    mem[k].write(v.astype('<f4',copy=False).tobytes(order='C'))
    if i==0:assert np.max(np.abs(v))<1.e-4
   if i%100==0:print(s,i,n,flush=True)
  for k in names:
   mem[k].close()
   ar=np.load(str(mo/(k+'.npy')),mmap_mode='r')
   assert ar.shape==(n,)+data['Gravity_'+k].shape and np.isfinite(ar[-1]).all()
   del ar
  mem.clear()
  np.save(str(mo/'time.npy'),t)
  meta['step'][s]=dict(frames=n,start_s=t[0],end_s=t[-1],increments=idlist[-1])
 assert meta['step']
finally:db.close()
assert f.stat().st_mtime_ns==old and sha(f)==hs
meta['unchanged']=True;meta['integration_points']={k:len(order[k][0]) for k in order}
(out/'receipt.json').write_text(json.dumps(meta,indent=2)+'\n')
print('verified',hs,meta['step'])
