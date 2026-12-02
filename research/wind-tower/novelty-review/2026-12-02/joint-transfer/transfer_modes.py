"""abaqus python transfer_modes.py R57_PT_RETRY.odb; vertical face displacements at native node rings on either side of interface"""
from odbAccess import openOdb
import numpy as np,sys
from pathlib import Path
o=Path(__file__).resolve().parent
db=openOdb(sys.argv[1],readOnly=True);z=np.load(str(o/'all_native_rings.npz'))
interfaces=[2,17,18,31];coeff=[]
for upper in interfaces:
 lower=upper-1;height=z['height_m'][upper-2];pair=[]
 for seg,sign in [(lower,-1),(upper,1)]:
  part=db.rootAssembly.instances['CSEG_%02d-1'%seg]
  ys=sorted(set(round(float(n.coordinates[1]),4) for n in part.nodes));other=sorted([y for y in ys if sign*(y-height)>.01],key=lambda y:abs(y-height));assert len(other)>=2
  group=[]
  for y in other[:2]:
   d={}
   for n in part.nodes:
    x,yy,zz=n.coordinates
    if abs(y-yy)<.0002:d.setdefault(int(round(np.arctan2(zz,x)*48/(2*np.pi)))%48,[]).append((np.hypot(x,zz),n.label))
   assert len(d)==48 and all(len(v)==3 for v in d.values())
   group.append((np.array([[i for r,i in sorted(d[k])] for k in range(48)]),y))
  pair.append((part,group))
 cm=[]
 for fr in list(db.steps['MODAL_30'].frames)[1:]:
  vs=[];uv=fr.fieldOutputs['U']
  for part,group in pair:
   vals={v.nodeLabel:float(v.data[1]) for v in uv.getSubset(region=part).values};vs.append([np.array([[vals[i] for i in rr] for rr in ids]) for ids,y in group])
  cm.append([(vs[1][k]-vs[0][k])/(pair[1][1][k][1]-pair[0][1][k][1]) for k in [0,1]])
 coeff.append(cm)
np.savez_compressed(str(o/'transfer_modes.npz'),upper=interfaces,B=coeff);db.close()
