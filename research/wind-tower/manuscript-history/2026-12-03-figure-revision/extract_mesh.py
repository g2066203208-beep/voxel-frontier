from pathlib import Path
from odbAccess import openOdb
import numpy as np
o=Path(__file__).resolve().parent;db=openOdb(str(Path('outputs/R57_records/trial_path.txt').read_text().strip()+'/R57_PT_RETRY.odb'),readOnly=True)
result={}
for nm,inst in db.rootAssembly.instances.items():
 if not nm.startswith(('CSEG','SSEG','FLANGE')):continue
 p={n.label:n.coordinates for n in inst.nodes};edges=set()
 for e in inst.elements:
  seq=list(e.connectivity);typ=e.type
  if typ.startswith('C3D8'):pairs=[(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]
  elif typ.startswith('C3D4'):pairs=[(0,1),(1,2),(2,0),(0,3),(1,3),(2,3)]
  elif typ.startswith(('S4','S3')):pairs=[(i,(i+1)%len(seq)) for i in range(len(seq))]
  else:continue
  edges.update(tuple(sorted((seq[i],seq[j]))) for i,j in pairs)
 if edges:result[nm]=np.array([[p[i],p[j]] for i,j in sorted(edges)],dtype='float32')
np.savez_compressed(str(o/'tower-edges.npz'),**result);print(len(result));db.close()
