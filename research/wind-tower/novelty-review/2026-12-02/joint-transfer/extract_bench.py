from pathlib import Path
from odbAccess import openOdb
import csv,sys,numpy as np
o=Path(__file__).resolve().parent
for source in sys.argv[1:]:
 src=Path(source);mesh=int(src.stem[5:]);db=openOdb(str(src),readOnly=True);rows=[]
 for name,step in db.steps.items():
  frame=step.frames[-1]
  for upper in (2,17,18,31):
   pair=f'UP{upper}/LOW{upper}'
   def contact_var(var):
    key=next(k for k in frame.fieldOutputs.keys() if k.startswith(var+' ') and k.endswith(pair))
    return np.array([float(v.data) for v in frame.fieldOutputs[key].values])
   hist=[v for reg in step.historyRegions.values() for k,v in reg.historyOutputs.items() if k.startswith('CAREA') and k.endswith(pair)]
   assert len(hist)==1
   rows.append(dict(mesh=mesh,upper=upper,step=name,CAREA_m2=hist[0].data[-1][1],max_gap_mm=1000*max(0,contact_var('COPEN').max()),peak_MPa=contact_var('CPRESS').max()/1e6))
 db.close()
 with (o/f'bench_{mesh}.csv').open('w',newline='') as f:
  wr=csv.DictWriter(f,fieldnames=list(rows[0]));wr.writeheader();wr.writerows(rows)
 print(rows)
