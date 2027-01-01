"""Companion to preserve.py. Read only, no deletion, no job submission.
Keep equilibrated state fields, mode shapes and reference point velocity.
"""
from pathlib import Path as P
from odbAccess import openOdb
import numpy as np,hashlib,json,io,zipfile,sys,collections
def sha(f):
 h=hashlib.sha256()
 with f.open('rb')as s:
  for b in iter(lambda:s.read(8<<20),b''):h.update(b)
 return h.hexdigest()
def js(f):return json.loads(f.read_text(encoding='utf-8-sig'))
def capture(code):
 assert __debug__ and P.cwd().drive=='D:' and code in ('G324','G624','C96B','R4B','I4B')
 src=P('..')/code/'run.odb';d=P('saved')/code;meta=js(d/'readback.json')
 assert meta['verified_original_hash'] and not src.with_suffix('.lck').exists() and src.stat().st_size==meta['raw_bytes']
 assert js(P('..')/(code+'_run.json'))['passed']
 dest=P('saved')/(code+'_states.zip');rec=dest.with_suffix('.json')
 if rec.exists():
  assert sha(dest)==js(rec)['sha256'];return
 assert not dest.exists()
 stat=src.stat();odb=openOdb(path=str(src.resolve()),readOnly=True)
 info=dict(code=code,initial={},modes={},dynamic={},original_sha256=meta['raw_sha256'],units='N m s Pa',frames='End of PT and gravity, 30 frequencies and shapes, all available RNA V and joint U in dynamic steps')
 try:
  with zipfile.ZipFile(str(dest.with_suffix('.work')),'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1,allowZip64=True)as z:
   def write(key,a):
    ar=np.asarray(a);assert np.isfinite(ar).all()
    buf=io.BytesIO();np.save(buf,ar,allow_pickle=False)
    z.writestr(key+'.npy',buf.getvalue())
   def tag(b):return b.instance.name if b.instance else 'RNA'
   def relevant(n):return n.startswith(('CSEG_','SSEG_','FLANGE_SOLID','PT_36'))or n=='RNA'
   for name,ins in odb.rootAssembly.instances.items():
    if not relevant(name):continue
    group='mesh/'+name
    write(group+'_nodes',[[nd.label]+list(nd.coordinates)for nd in ins.nodes])
    write(group+'_elements',np.array([[e.label]+list(e.connectivity)for e in ins.elements],np.int32))
   for step in ['PT_BALANCE','Gravity']:
    s=odb.steps[step];fr=s.frames[-1];assert abs(fr.frameValue-1.)<1e-5
    names=info['initial'][step]={}
    for key,v in fr.fieldOutputs.items():
     n=0
     for ix,b in enumerate(v.bulkDataBlocks):
      if not relevant(tag(b)):continue
      sub=step+'/'+key+'_'+tag(b)+'_'+str(ix)
      write(sub,np.asarray(b.data))
      if b.nodeLabels is not None and len(b.nodeLabels):write(sub+'_node',np.asarray(b.nodeLabels))
      elif b.elementLabels is not None and len(b.elementLabels):
       write(sub+'_elem',np.asarray(b.elementLabels))
       if b.integrationPoints is not None and len(b.integrationPoints):write(sub+'_ip',np.asarray(b.integrationPoints))
      n+=len(b.data)
     names[key]=n
    assert 'S'in names and 'PEEQ'in names
   modes=odb.steps['MODAL_30'];assert len(modes.frames)==31
   for key,v in modes.historyRegions['Assembly ASSEMBLY'].historyOutputs.items():
    q=np.asarray(v.data)
    if q.size:write('modes/'+key,q);info['modes'][key]=len(q)
   for i in range(1,31):
    fr=modes.frames[i]
    for j,b in enumerate(fr.fieldOutputs['U'].bulkDataBlocks):
     if relevant(tag(b)):
      lab='modes/U'+str(i)+'_'+tag(b)+'_'+str(j)
      write(lab,np.asarray(b.data))
      if i==1:write(lab+'_labels',np.asarray(b.nodeLabels))
   for step,record in meta['step'].items():
    s=odb.steps[step]
    cache=collections.defaultdict(list);first=0;idx={}
    for i,fr in enumerate(s.frames):
     for key in ('V','U'):
      for j,b in enumerate(fr.fieldOutputs[key].bulkDataBlocks):
       case=tag(b)
       if not(case=='RNA'and key=='V' or key=='U' and case.startswith(('CSEG_31','SSEG_01','FLANGE_SOLID','PT_36'))):continue
       label=key+'_'+case+'_'+str(j);ids=np.asarray(b.nodeLabels)
       if i==0:
        idx[label]=ids.copy()
        write(step+'/'+label+'_labels',idx[label])
       assert np.array_equal(idx[label],ids)
       cache[label].append(np.asarray(b.data).copy())
     if len(next(iter(cache.values())))==24 or i+1==len(s.frames):
      assert set(cache)==set(idx)
      for lab,arr in cache.items():
       assert len(arr)==i+1-first
       write(step+'/%04d_'%first+lab,np.asarray(arr))
      first=i+1;cache.clear()
    assert first==record['frames'] and any(k.startswith('V_RNA')for k in idx)
    info['dynamic'][step]=dict(frames=first,labels={k:len(v)for k,v in idx.items()})
    print(code,step,first,flush=True)
   z.writestr('index.json',json.dumps(info,indent=1))
 finally:odb.close()
 assert stat.st_mtime_ns==src.stat().st_mtime_ns and stat.st_size==src.stat().st_size and sha(src)==meta['raw_sha256']
 with zipfile.ZipFile(str(dest.with_suffix('.work')))as z:assert z.testzip() is None
 dest.with_suffix('.work').rename(dest)
 info.update(sha256=sha(dest),bytes=dest.stat().st_size)
 rec.write_text(json.dumps(info,indent=1)+'\n')
 print('complete',code,info['bytes'],flush=True)
for code in sys.argv[1:]:capture(code)
