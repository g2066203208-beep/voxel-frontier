from pathlib import Path
from odbAccess import openOdb
import csv,numpy as np
w=Path('work/he_modal');td=Path(Path('outputs/R57_records/trial_path.txt').read_text().strip())
d=openOdb(str(td/'R57_PT_RETRY.odb'),readOnly=True)
names=['CSEG_%02d-1'%n for n in range(1,32)]+['SSEG_%02d-1'%n for n in range(1,5)]
top={}
for name in names:
 nodes=d.rootAssembly.instances[name].nodes; ymax=max(float(v.coordinates[1]) for v in nodes)
 labs={v.label for v in nodes if abs(float(v.coordinates[1])-ymax)<.001};top[name]=(ymax,labs)
fout=(w/'modal_sections.csv').open('w',newline='');wr=csv.writer(fout);wr.writerow(['mode','freq','section','height','nodes','ux','uz'])
for fr in list(d.steps['MODAL_30'].frames)[1:]:
 for blk in fr.fieldOutputs['U'].bulkDataBlocks:
  if not blk.instance or blk.instance.name not in top:continue
  name=blk.instance.name;h,labs=top[name];mask=np.isin(blk.nodeLabels,list(labs))
  if not mask.any():continue
  assert mask.sum()==len(labs);u=np.asarray(blk.data)[mask].mean(axis=0,dtype=float);wr.writerow([fr.mode,fr.frequency,name,h,len(labs),u[0],u[2]])
fout.close();d.close()

