"""Read-only supplemental extraction for the completed wall experiments.
abaqus python preserve.py G324 G624 C96B R4B I4B
No deletion. Original full signed F/C/S/P arrays are retained as separate evidence.
"""
from pathlib import Path as P
import sys,os,hashlib,json,zipfile,io,re,collections
import numpy as np
from odbAccess import openOdb
def digest(f):
 h=hashlib.sha256()
 with f.open('rb') as stream:
  for b in iter(lambda:stream.read(8<<20),b''):h.update(b)
 return h.hexdigest()
def writejson(f,x):f.write_text(json.dumps(x,indent=1,ensure_ascii=True)+'\n')
def readjson(f):return json.loads(f.read_text(encoding='utf-8-sig'))
def pack(z,name,a):
 buf=io.BytesIO()
 np.save(buf,a,allow_pickle=False)
 z.writestr(name+'.npy',buf.getvalue())
def signature(b):
 n=b.instance.name.upper() if b.instance else 'RNA'
 k=np.array(b.nodeLabels,np.int32)
 return n,k
def capture(case):
 assert __debug__ and case in ('R4B','I4B','G624','G324','C96B') and P.cwd().drive.upper()=='D:'
 parent=P('..');d=parent/case;f=d/'run.odb'
 detail=readjson(parent/(case+'_odb.json'));run=readjson(parent/(case+'_run.json'))
 dest=P('saved')/case;receipt=dest/'readback.json'
 assert detail['unchanged'] and run['passed']
 if receipt.is_file():
  ok=readjson(receipt)
  assert ok['raw_sha256']==detail['sha256'] and all(digest(dest/k)==h for k,h in ok['files'].items())
  print(case,'already preserved',flush=True);return
 assert f.is_file() and not (d/'run.lck').exists() and f.stat().st_size==run['odb_bytes']
 mtime=f.stat().st_mtime_ns
 partial=case[0] in 'RI'
 raw=parent/(case+'_local.npz') if partial else parent/(case+'_data')
 nh={}
 if partial:
  nh[raw.name]=digest(raw);assert nh[raw.name]==detail['archive_sha256']
  with np.load(str(raw),allow_pickle=False)as a:
   assert len(a['time'])==541
   for u in 'FCSP':assert a[u+'_d'].shape[0]==541
 else:
  for step in detail['step']:
   for key in ['F','C','S','P','time']:
    arr=np.load(str(raw/step/(key+'.npy')),mmap_mode='r')
    assert len(arr)==detail['step'][step]['frames']
    if key!='time':assert arr.shape[1]==detail['integration_points'][key]
    assert np.isfinite(arr[0]).all() and np.isfinite(arr[-1]).all()
    del arr
 dest.mkdir(parents=True,exist_ok=True)
 meta={'case':case,'job':'run','raw_sha256':detail['sha256'],'raw_bytes':f.stat().st_size,'input_sha256':run['deck'],'old_fields':nh,'step':{},'rings':{},'scope':'All available tower ring displacements, ring accelerations and reactions; modal frequencies, wind and seismic history channels. Existing signed joint stresses stay in separate files. Relative acceleration under moving base.'}
 odb=openOdb(path=str(f.resolve()),readOnly=True)
 try:
  atm=odb.rootAssembly
  sets=sorted(t for t in atm.nodeSets.keys() if re.match('^R46_[0-9][0-9]_[LU]$',t))
  assert len(sets)==72
  if partial:sets=['R46_31_L','R46_33_U','R46_36_U']
  requested={}
  for r in sets:
   st=atm.nodeSets[r]
   assert len(st.instanceNames)==1
   ids=np.array([nd.label for nd in st.nodes[0]],dtype=np.int32)
   xyz=np.array([nd.coordinates for nd in st.nodes[0]],dtype=float)
   meta['rings'][r]={'instance':st.instanceNames[0],'count':len(ids),'height_m':float(xyz[:,1].mean())}
   requested[r]=(st.instanceNames[0],ids,xyz)
  steps=[k for k in odb.steps.keys()if k.startswith(('WE_','W_','E_'))]
  assert len(steps)==(3 if case=='G324' else 1)
  for step in steps:
   print(case,step,'read',flush=True)
   s=odb.steps[step];n=len(s.frames);assert n in (421,541)
   entry=meta['step'][step]={'frames':n}
   time=np.array([fr.frameValue for fr in s.frames],float)
   assert np.all(np.diff(time)>0)
   entry['last_s']=float(time[-1])
   at=s.frames[1]
   layout={}
   arrays={'time_s':time}
   for key in ['U','A','RF']:
    assert key in at.fieldOutputs
    blocks=at.fieldOutputs[key].bulkDataBlocks
    positions={}
    for i,bb in enumerate(blocks):
     name,ids=signature(bb)
     if name not in positions:positions[name]={}
     for k,v in enumerate(ids):positions[name][int(v)]=(i,k)
    subset={}
    if key!='RF':
     for name,tag in requested.items():
      ni,ids,xyz=tag
      if key=='A' and partial and name!='R46_36_U':continue
      subset[name]=[(ni,x)for x in ids]
      if key=='U':arrays[name+'_xyz_m']=xyz;arrays[name+'_labels']=ids
     subset['RNA']=[('RNA',1)]
    else:
     for name,ii in positions.items():
      ordered=sorted(ii)
      subset[name]=[(name,x) for x in ordered]
      arrays[key+'_'+name+'_nodes']=np.array(ordered,dtype=np.int32)
      assert name!='RNA'
      arrays[key+'_'+name+'_xyz_m']=np.array([atm.instances[name].getNodeFromLabel(int(x)).coordinates for x in ordered],float)
    layout[key]={}
    entry[key]={}
    for name,selected in subset.items():
     rows=[positions[i][v] for i,v in selected]
     pairs=np.array(rows,dtype=int);ix=pairs[0,0]
     assert np.all(pairs[:,0]==ix)
     which=pairs[:,1].copy()
     ref=np.asarray(blocks[ix].nodeLabels)[which].copy()
     label=key+'_'+name
     layout[key][label]=(ix,which,ref,selected[0][0])
     arrays[label]=np.empty((n,len(which),3),np.float32)
     entry[key][name]=len(which)
   # Preserve the exact histories of the reference point and flange tensor monitors.
   histories={};hm=[]
   for name,hist in s.historyRegions.items():
    for k,z in hist.historyOutputs.items():
     if k not in ('U1','U3','A1','A3','S11','S22','S33','S12','S13','S23'):continue
     v=np.asarray(z.data,float)
     if v.size==0:continue
     short='h%04d'%len(hm)
     histories[short]=v;hm.append((short,name,k,len(v)))
   assert sum(1 for x in hm if x[2] in ('U1','U3','A1','A3'))==4
   assert sum(1 for x in hm if x[2].startswith('S'))>=6
   entry['histories']=len(hm)
   np.savez_compressed(str(dest/(step+'_history.npz')),**histories)
   writejson(dest/(step+'_history.json'),hm)
   del histories
   # Store all available non-flange tower stress and strain blocks in short chunks.
   # Joint tensors are already present in full. Partial models output only the joint tensors.
   def stream(fr,keys):
    out={}
    for k in keys:
     if k not in fr.fieldOutputs:continue
     for bi,b in enumerate(fr.fieldOutputs[k].bulkDataBlocks):
      inst=b.instance.name
      if not inst.startswith(('CSEG_','SSEG_','PT_')):continue
      q=k+'_'+inst
      assert q not in out
      ids=np.asarray(b.elementLabels);ip=np.asarray(b.integrationPoints)
      v=np.asarray(b.data,dtype=np.float32).reshape(len(ids),-1)
      key=q+'_location'
      pair=np.column_stack([ids,ip]).astype(np.int32)
      if key not in arrays:arrays[key]=pair
      else:assert np.array_equal(arrays[key],pair)
      assert np.isfinite(v).all()
      out[q]=v.copy()
    return out
   buf=collections.defaultdict(list);prefix=0
   with zipfile.ZipFile(str(dest/(step+'_solid.zip')),'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1)as archive:
    for i,fr in enumerate(s.frames):
     for key,cols in layout.items():
      blocks=fr.fieldOutputs[key].bulkDataBlocks
      mem={}
      for label,(j,ii,ref,inst) in cols.items():
       b=blocks[j]
       if j not in mem:
        mem[j]=np.asarray(b.data,dtype=np.float32)
        assert (b.instance.name if b.instance else 'RNA')==inst
       assert np.array_equal(np.asarray(b.nodeLabels)[ii],ref)
       arrays[label][i]=mem[j][ii,:3]
     if not partial:
      part=stream(fr,('S','E'))
      assert sum(k.startswith('S_') for k in part)==36
      if not i:entry['available_tower_fields']=sorted(part)
      assert sorted(part)==entry['available_tower_fields']
      for k,v in part.items():buf[k].append(v)
      if len(buf[k])>=36 or i==n-1:
       for q,seq in buf.items():pack(archive,'%04d_%s'%(prefix,q),np.array(seq))
       prefix=i+1;buf.clear()
     elif i==0:
      archive.writestr('index.txt','Original signed tensors retained in the local extraction '+case+'_local.npz')
     if i%180==0:print(case,step,i,n,flush=True)
    if not partial:
     state=odb.steps['Gravity'].frames[-1]
     for q,v in stream(state,('S','E')).items():pack(archive,'gravity_'+q,v)
     assert prefix==n
   assert all(np.isfinite(v).all() for v in arrays.values())
   np.savez_compressed(str(dest/(step+'_rings.npz')),**arrays)
   del arrays
   with zipfile.ZipFile(str(dest/(step+'_solid.zip')))as zz:assert zz.testzip() is None
 finally:odb.close()
 assert mtime==f.stat().st_mtime_ns and not f.with_suffix('.lck').exists()
 assert digest(f)==detail['sha256']
 meta['verified_original_hash']=True
 meta['files']={e.name:digest(e)for e in dest.iterdir()if e.is_file() and e.name!='readback.json'}
 assert len(meta['files'])==4*len(steps)
 writejson(receipt,meta)
 print('preserved',case,len(steps),sum(p.stat().st_size for p in dest.iterdir()),flush=True)
for code in sys.argv[1:]:capture(code)
