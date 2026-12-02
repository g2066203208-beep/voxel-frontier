"""abaqus python ring_pressures.py R57_IMPACT_A.odb"""
from odbAccess import openOdb
from pathlib import Path
import numpy as np,sys
o=Path(__file__).resolve().parent;db=openOdb(sys.argv[1],readOnly=True);step=db.steps['NTM_PILOT']
rings=[];W=[];R=[];Y=[];names=[]
for i in range(2,32):
 name='CSEG_%02d-1'%i;names.append(name);p=db.rootAssembly.instances[name];d={}
 for node in p.nodeSets['FACE_BOTTOM'].nodes:
  x,y,z=node.coordinates;ang=int(round(np.arctan2(z,x)*48/(2*np.pi)))%48;d.setdefault(ang,[]).append((np.hypot(x,z),node.label))
 sortedrows=[sorted(d[k]) for k in range(48)];rad=np.array([[v[0] for v in row] for row in sortedrows]);rings.append(np.array([[v[1] for v in row] for row in sortedrows]).ravel());b=np.column_stack((rad[:,0],(rad[:,1:]+rad[:,:-1])/2,rad[:,-1]));w=np.diff(b**2,axis=1);W.append(w/w.sum());R.append(rad);Y.append(y)
P=[];G=[]
for fr in step.frames:
 p=[];g=[]
 for j,owner in enumerate(names):
  suf='ASSEMBLY_'+owner+'_SURF_BOTTOM/ASSEMBLY_CSEG_%02d-1_SURF_TOP'%(j+1)
  for typ,store in [('CPRESS',p),('COPEN',g)]:
   field=next(k for k in fr.fieldOutputs.keys() if k.split()==[typ,suf])
   vals={v.nodeLabel:float(v.data) for v in fr.fieldOutputs[field].values if v.instance.name==owner}
   store.append(np.array([vals[n] for n in rings[j]]).reshape(48,3))
 P.append(p);G.append(g)
np.savez_compressed(str(o/'all_native_rings.npz'),time=[f.frameValue for f in step.frames],p_MPa=np.array(P)/1e6,gap_mm=np.array(G)*1000,weights=W,radii_m=R,height_m=Y)
db.close()
