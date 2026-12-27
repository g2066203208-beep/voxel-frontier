"""Abaqus 2025 Python. Read-only mode shapes, mass normalization, no service deformation."""
from odbAccess import openOdb
from pathlib import Path as P
import hashlib,json,numpy as np
def sha(p):
 h=hashlib.sha256()
 with P(p).open('rb') as f:
  for c in iter(lambda:f.read(4<<20),b''):h.update(c)
 return h.hexdigest()
def run():
 d=P('../operating_20261226')
 assert __debug__ and P.cwd().drive.upper()=='D:' and not (d/'run.lck').exists()
 assert sha(d/'run.inp')==json.loads((d/'input_review.json').read_text())['run_sha256']
 assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (d/'run.sta').read_text()
 db=openOdb((d/'run.odb').as_posix(),readOnly=True)
 try:
  st=db.steps['MODAL_30']
  root=db.rootAssembly
  assert len(st.frames)==31
  sets=['R46_%02d_%s'%(j,s) for j in range(1,37) for s in ['L','U']]+['SET_RNA_RP']
  points=[]
  for name in sets:
   seq=root.nodeSets[name].nodes
   assert len(seq)==1
   points.append([(n.instanceName or 'ASSEMBLY',n.label,tuple(n.coordinates)) for n in seq[0]])
  rn='RNA_FLEX_DPM-1'
  blades=root.instances[rn].nodes
  ids=np.array([n.label for n in blades])
  xyz=np.array([n.coordinates for n in blades])
  u=[]; q=[]; freq=[]
  for im in range(1,31):
   fr=st.frames[im];assert fr.mode==im
   freq.append(fr.frequency)
   by={}
   for block in fr.fieldOutputs['U'].bulkDataBlocks:
    key=block.instance.name if block.instance else 'ASSEMBLY'
    assert key not in by
    by[key]=dict(zip(block.nodeLabels,block.data.copy()))
   u.append([np.mean([by[name][idx] for name,idx,coord in g],axis=0,dtype='f8') for g in points])
   q.append([by[rn][idx] for idx in ids])
  z=np.array([[np.mean([n[2][j] for n in g],dtype='f8') for j in range(3)] for g in points])
  assert abs(z[-1,1]-160)<1e-4 and abs(z[-2,1]-158)<1e-4
  out=P('modes_raw.npz')
  np.savez_compressed(out,labels=sets,counts=[len(g) for g in points],centroid=z,ring_disp=u,rna_id=ids,rna_xyz=xyz,rna_disp=q,freq=freq)
  result={'job':'operating_20261226/run','step':'MODAL_30','version':str(db.jobData.version),'frames':len(st.frames)-1,'sets':len(sets),'RNA_nodes':len(ids),'normalization':'mass','sha256':{f:sha(d/f) for f in ('run.inp','run.dat','run.odb','run.sta','run.msg')}}
  result['sha256'][out.name]=sha(out)
  P('modes_native.json').write_text(json.dumps(result,indent=2)+'\n')
  print('verified',result)
 finally: db.close()
if __name__=='__main__': run()