"""Abaqus 2025 Python. Read every modal displacement without changing native ODB."""
from odbAccess import openOdb
import numpy as np,hashlib,json,os,sys
from pathlib import Path as P
def sha(f):
 h=hashlib.sha256()
 with f.open('rb') as s:
  for b in iter(lambda:s.read(8<<20),b''):h.update(b)
 return h.hexdigest()
def nodes(c):
 assert P.cwd().drive=='D:' and c in ('A90','AW90','B90','S90','T90')
 f=P(c)/'run.odb'
 # The original interrupted model was preserved after the first six completed steps.
 assert c=='A90' or not f.with_suffix('.lck').exists()
 s=f.stat();d=P(c+'_modes');d.mkdir(exist_ok=True)
 receipt=json.loads(P(c+'_extract/receipt.json').read_text())
 assert sha(f)==receipt['odb_sha256']
 dest=d/'proof.json';out=d/'nodes.npy'
 assert not dest.exists() and not out.exists()
 odb=openOdb(path=str(f.resolve()),readOnly=True)
 try:
  step=odb.steps['MODAL_90']
  assert len(step.frames)==91
  keys=None
  with out.open('wb')as stream:
   for j in range(90):
    fr=step.frames[j+1];assert fr.mode==j+1
    blocks={}
    for b in fr.fieldOutputs['U'].bulkDataBlocks:
     name=b.instance.name if b.instance else 'RNA'
     assert name not in blocks
     lab=np.asarray(b.nodeLabels,dtype='<i4')
     order=np.argsort(lab)
     blocks[name]=(lab[order],np.asarray(b.data,dtype='<f4')[order])
    ids=sorted(blocks)
    lab=np.concatenate([blocks[k][0]for k in ids])
    labels=[(k,len(blocks[k][0]))for k in ids]
    h=hashlib.sha256(lab.tobytes()).hexdigest()
    values=np.concatenate([blocks[k][1]for k in ids])
    assert values.shape==(len(lab),3) and np.isfinite(values).all()
    if keys is None:
     keys=labels;h0=h
     np.save(str(d/'ids.npy'),lab,allow_pickle=False)
     np.lib.format.write_array_header_1_0(stream,dict(descr='<f4',fortran_order=False,shape=(90,len(lab),3)))
    assert labels==keys and h==h0
    stream.write(values.tobytes())
    if j in [0,44,89]:print(c,j+1,len(lab),flush=True)
 finally:odb.close()
 assert (s.st_size,s.st_mtime_ns)==(f.stat().st_size,f.stat().st_mtime_ns)
 p=dict(model=c,units='m for modal U, mass normalized',odb_sha256=receipt['odb_sha256'],mode_count=90,blocks=keys,node_count=len(lab),label_sha256=h0,node_matrix_sha256=sha(out),instance_order='lexical')
 dest.write_text(json.dumps(p,indent=1)+'\n')
for c in sys.argv[1:]:nodes(c)
