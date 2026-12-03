from odbAccess import openOdb
from pathlib import Path
import numpy as np,csv
p=Path('outputs/R57_records/trial_path.txt').read_text().strip()
d=openOdb(str(Path(p)/'R57_PT_RETRY.odb'),readOnly=True)
with open('work/thesis-audit/geometry.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['instance','height','min_r','max_r','nodes'])
 for nm,i in sorted(d.rootAssembly.instances.items()):
  if not nm.startswith(('CSEG','SSEG')):continue
  v=np.array([n.coordinates for n in i.nodes]);h=v[:,1].max();q=v[v[:,1]>h-.0005];r=np.sqrt(q[:,0]**2+q[:,2]**2);w.writerow([nm,h,r.min(),r.max(),len(q)])
d.close()
