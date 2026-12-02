from odbAccess import openOdb
from pathlib import Path
import numpy as np,sys,csv
o=Path(__file__).resolve().parent;results=[]
for idx,src in enumerate(sys.argv[1:]):
 db=openOdb(src,readOnly=True);hist=db.steps['NTM_PILOT'].historyRegions
 for region in hist.values():
  for k,h in region.historyOutputs.items():
   if k.startswith('CAREA') and '_SURF_BOTTOM/ASSEMBLY_CSEG_' in k:
    upper=int(k.split('ASSEMBLY_CSEG_')[1].split('-')[0]);a=np.array(h.data);times,ix=np.unique(a[::-1,0],return_index=True)
    for t,v in zip(times,a[len(a)-1-ix,1]):results.append([idx,upper,t,v])
 db.close()
with (o/'native_area_traces.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['odb','upper','time','CAREA_m2']);w.writerows(results)
print(len(results))
