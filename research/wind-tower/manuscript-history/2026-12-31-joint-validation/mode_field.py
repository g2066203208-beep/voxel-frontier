"""Extract actual sparse field samples and matching mode shapes; read-only.
abaqus python mode_field.py mode90_20261227
"""
from pathlib import Path as P
import numpy as np
from odbAccess import openOdb
import hashlib,json,sys
d=P(sys.argv[1]);src=d/'run.odb'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for y in iter(lambda:f.read(4194304),b''):h.update(y)
 return h.hexdigest()
manifest=json.loads(P('modal_rings.json').read_text(encoding='utf8'))
assert sha(src)==manifest['run.odb']and not src.with_suffix('.lck').exists()
db=openOdb(path=str(src.resolve()),readOnly=True)
try:
 modes=db.steps['MODAL_90']
 tags=np.load('modal_rings.npz',allow_pickle=False)['tags']
 nset={'-':{1:0}}
 for i,nm in enumerate(tags[1:],1):
  nt=db.rootAssembly.nodeSets[str(nm)]
  jj=nset.setdefault(nt.instanceNames[0],{})
  for nd in nt.nodes[0]:
   assert nd.label not in jj
   jj[nd.label]=i
 def signature(f):
  return [((x.instance.name if x.instance else '-'),np.array(x.nodeLabels).astype('int32')) for x in f.bulkDataBlocks]
 region=signature(db.steps['E_D05'].frames[1].fieldOutputs['U'])
 indices=np.array([nset[k][i] for k,v in region for i in v])
 nodes=np.array([i for k,v in region for i in v])
 assert len(indices)==3265 and len(np.unique(indices))==73
 assert np.all(np.bincount(indices)[1:65]==48) and np.all(np.bincount(indices)[65:]==24)
 phi=[]
 for j in range(1,91):
  f=modes.frames[j].fieldOutputs['U']
  mm={(b.instance.name if b.instance else '-'):b for b in f.bulkDataBlocks}
  U=[]
  for k,v in region:
   blk=mm[k];idx=np.searchsorted(blk.nodeLabels,v);assert np.array_equal(np.asarray(blk.nodeLabels)[idx],v)
   U.append(np.asarray(blk.data)[idx])
  phi.append(np.concatenate(U,axis=0))
 phi=np.stack(phi)
 print('modes',phi.shape,flush=True)
 np.savez_compressed('modal_nodes_local.npz',phi=phi,ring=indices,labels=nodes,tags=tags)
 for step in ['E_D05','W_114','WE_114_D05']:
  frames=db.steps[step].frames;rows={'U':[],'A':[]}
  for frame in frames:
   for key in rows:
    field=frame.fieldOutputs[key];blocks=field.bulkDataBlocks
    assert len(blocks)==len(region)
    chunks=[]
    for b,(k,lab) in zip(blocks,region):
     assert (b.instance.name if b.instance else '-')==k and np.array_equal(b.nodeLabels,lab)
     assert b.localCoordSystem is None or not len(b.localCoordSystem)
     chunks.append(np.array(b.data,dtype='float32'))
    rows[key].append(np.concatenate(chunks,axis=0))
  data={key:np.stack(v)for key,v in rows.items()}
  data['t']=np.array([fr.frameValue for fr in frames])
  print(step,data['U'].shape,flush=True)
  np.savez('modal_'+step+'_local.npz',**data)
finally:db.close()
assert sha(src)==manifest['run.odb']
print('VERIFIED')
