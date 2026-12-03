from odbAccess import openOdb
from pathlib import Path
import csv,numpy as np
o=Path(__file__).resolve().parent
db=openOdb(str(Path('outputs/R57_records/trial_path.txt').read_text().strip()+'/R57_PT_RETRY.odb'),readOnly=True)
rings=[]
for name,ins in db.rootAssembly.instances.items():
 if not name.startswith(('CSEG','SSEG')):continue
 nodes=list(ins.nodes); heights=np.array([n.coordinates[1] for n in nodes]);top=heights.max()
 rings.append((top,name,set(n.label for n,h in zip(nodes,heights) if abs(h-top)<.0005)))
print(sorted((round(h,3),nm,len(ids)) for h,nm,ids in rings))
with (o/'modal-sections.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['mode','frequency_Hz','height_m','count','U1','U3'])
 for ix in range(1,7):
  fr=db.steps['MODAL_30'].frames[ix]
  for h,nm,ids in sorted(rings):
   data=[]
   for b in fr.fieldOutputs['U'].getSubset(region=db.rootAssembly.instances[nm]).bulkDataBlocks:
    data.extend(row[[0,2]] for n,row in zip(b.nodeLabels,np.array(b.data)) if n in ids)
   assert len(data)==len(ids)
   w.writerow([fr.mode,fr.frequency,h,len(data)]+np.mean(data,axis=0).tolist())
db.close()

