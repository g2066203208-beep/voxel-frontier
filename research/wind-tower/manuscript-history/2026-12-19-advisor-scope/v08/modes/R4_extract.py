from odbAccess import openOdb
from pathlib import Path
import numpy as np,csv,sys
d=openOdb(sys.argv[1],readOnly=True)
sections=['CSEG_%02d-1'%i for i in range(1,32)]+['SSEG_%02d-1'%i for i in range(1,5)]
tops={}
for n in sections:
 nodes=d.rootAssembly.instances[n].nodes
 h=max(float(v.coordinates[1]) for v in nodes)
 tops[n]=(h,{v.label for v in nodes if abs(float(v.coordinates[1])-h)<.001})
rn='RNA_FLEX_DPM-1'
coord={v.label:list(map(float,v.coordinates)) for v in d.rootAssembly.instances[rn].nodes}
with open('R4_obs_rebuilt.csv','x',newline='') as f:
 w=csv.writer(f)
 w.writerow('mode,freq,point,n,x,y,z,ux,uy,uz'.split(','))
 for j in range(1,5):
  fr=d.steps['MODAL_30'].frames[j]
  for b in fr.fieldOutputs['U'].bulkDataBlocks:
   if not b.instance: continue
   n=b.instance.name 
   if n in tops:
    h,ids=tops[n]
    keep=np.isin(b.nodeLabels,list(ids))
    if not keep.any():continue
    assert keep.sum()==len(ids)
    vec=np.asarray(b.data)[keep].mean(axis=0,dtype=float)
    w.writerow([j,fr.frequency,n,len(ids),0,h,0,*vec])
   if n==rn:
    for label,u in zip(b.nodeLabels,b.data): w.writerow([j,fr.frequency,label,1,*coord[int(label)],*map(float,u)])
d.close()
