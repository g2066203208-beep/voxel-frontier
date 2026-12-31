"""Read the already solved continuations and modified reduced-output jobs using Abaqus Python.
Extract matched IP stresses in both tower walls, the 48 plate IPs and the PT axial stresses.
"""
from pathlib import Path as P
import sys,json,hashlib,numpy as np
from odbAccess import openOdb
from abaqusConstants import INTEGRATION_POINT
def sha(path):
 h=hashlib.sha256()
 with path.open('rb')as f:
  for block in iter(lambda:f.read(8<<20),b''):h.update(block)
 return h.hexdigest()
def extract(root,case):
 assert __debug__ and case in ('R4A','R4B','I4A','I4B') and P.cwd().drive.upper()=='D:'
 tag=case[:2];orig=case.endswith('A')
 d=root/'I8R/NEW21_pilot_20261226/stage2_transfer_20261229'/tag if orig else P(case)
 file=(d/('cont.odb' if orig else 'run.odb')).resolve()
 assert not file.with_suffix('.lck').exists()
 dest=P(case+'_local.npz')
 assert file.is_file() and not dest.exists()
 hs=sha(file);mt=file.stat().st_mtime_ns
 if orig:assert hs==json.loads((d/'extraction.json').read_text())['odb_sha256']
 data={};names={'S':'SSEG_01-1','C':'CSEG_31-1','F':'FLANGE_SOLID-1','P':'PT_36X15P2-1'}
 mon=np.array([11761,11904,12994,13026,13458,13668])
 data['monitor_elements']=mon
 db=openOdb(path=str(file),readOnly=True);dbversion=str(db.jobData.version)
 try:
  for k,name in names.items():
   inst=db.rootAssembly.instances[name];elems=inst.elements
   assert np.array_equal([n.label for n in inst.nodes],np.arange(1,len(inst.nodes)+1))
   assert np.array_equal([n.label for n in elems],np.arange(1,len(elems)+1))
   if k in ('S','C'):
    data[k+'_x']=np.array([n.coordinates for n in inst.nodes],float)
    data[k+'_e']=np.array([e.connectivity for e in elems],np.int32)-1
    data[k+'_etype']=np.array(sorted(set(e.type for e in elems)))
  data['frequency']=np.array([x.frequency for x in db.steps['MODAL_30'].frames if x.mode>0]);assert len(data['frequency'])==30
  frames=db.steps['WE_114_D05'].frames;assert len(frames)==541
  data['time']=np.array([f.frameValue for f in frames],float)
  assert np.max(abs(data['time']-np.minimum(.25*np.arange(541),134.995)))<2.e-5
  rev={n:k for k,n in names.items()};checks={}
  for i in range(-1,541):
   fr=db.steps['Gravity'].frames[-1] if i<0 else frames[i]
   seen=set()
   for b in fr.fieldOutputs['S'].bulkDataBlocks:
    if b.position!=INTEGRATION_POINT or not b.instance or b.instance.name not in rev:continue
    k=rev[b.instance.name];assert k not in seen;seen.add(k)
    assert k=='P' or list(b.componentLabels)==['S11','S22','S33','S12','S13','S23']
    if k!='P':assert b.localCoordSystem is None or not len(b.localCoordSystem)
    e=np.asarray(b.elementLabels);ip=np.asarray(b.integrationPoints)
    s=np.asarray(b.data,dtype='f4').reshape(len(e),-1)
    if k=='P':
     assert b.componentLabels[0]=='S11' and not np.any(s[:,1:]);s=s[:,:1]
    key=(k,i<0)
    if key not in checks:
     n={'S':192,'C':1536,'P':36,'F':6}[k]
     count={'S':8,'C':(1 if tag=='R4' else 8),'F':8,'P':1}[k]
     idx=np.lexsort((ip,e))
     if k=='F':idx=idx[np.isin(e[idx],mon)]
     assert np.array_equal(e[idx],np.repeat(mon if k=='F' else np.arange(1,n+1),count)) and np.array_equal(ip[idx],np.tile(np.arange(1,count+1),n))
     checks[key]=(e.copy(),ip.copy(),idx,n,count)
    ee,ii,idx,n,count=checks[key]
    assert np.array_equal(ee,e) and np.array_equal(ii,ip)
    y=s[idx].reshape(n,count,-1)
    assert np.isfinite(y).all()
    if i<0:data[k+'_G']=y;data[k+'_d']=np.empty((541,)+y.shape,'f4')
    else:data[k+'_d'][i]=y
   assert len(seen)==4
   if i%150==0:print(case,i,flush=True)
 finally:db.close()
 assert mt==file.stat().st_mtime_ns and hs==sha(file)
 if orig:
  hist=np.load(str(d/'field.npz'))
  for k in ('C_d','C_G','S_d','S_G','C_x','S_x','C_e','S_e','time','frequency'):
   assert np.array_equal(data[k],hist[k]),k
 np.savez_compressed(str(dest),**data)
 rec=dict(case=case,job=file.name,sha256=hs,version=dbversion,read_only=True,unchanged=True,odb_bytes=file.stat().st_size,match_prior_arrays=bool(orig),frames=541,element_type=str(data['C_etype'][0]),n_C31=len(data['C_e']),plate=mon.tolist(),archive_sha256=sha(dest))
 P(case+'_odb.json').write_text(json.dumps(rec,indent=2)+'\n')
 print('checked',case,hs,flush=True)
for case in sys.argv[2:]:extract(P(sys.argv[1]).resolve(),case)
