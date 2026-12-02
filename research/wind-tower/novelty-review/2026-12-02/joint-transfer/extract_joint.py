"""abaqus python extract_joint.py R57_PT_RETRY.odb R57_IMPACT_A.odb"""
from odbAccess import openOdb
import numpy as np,sys
from pathlib import Path
out=Path(__file__).resolve().parent
def pick(part,height):
 p=[(a.label,*a.coordinates) for a in part.nodes if abs(a.coordinates[1]-height)<1e-3]
 d={}
 for node,x,y,z in p:
  angle=int(round(np.arctan2(z,x)*48/(2*np.pi)))%48;d.setdefault(angle,[]).append((np.hypot(x,z),int(node)))
 assert len(d)==48 and all(len(v)==3 for v in d.values())
 return np.array([[node for r,node in sorted(d[k])] for k in range(48)]),np.array([[r for r,node in sorted(d[k])] for k in range(48)])
for ix,path in enumerate(sys.argv[1:]):
 db=openOdb(path,readOnly=True);a=db.rootAssembly;lo=a.instances['CSEG_01-1'];hi=a.instances['CSEG_02-1']
 g=db.steps['GRAVITY_CHECK'].frames[-1]
 iface,r=pick(hi,3.64)
 edge=np.column_stack((r[:,0],(r[:,:-1]+r[:,1:])/2,r[:,-1]));weights=np.diff(edge**2,axis=1);weights/=weights.sum()
 levels=[(pick(lo,3.64-h)[0],pick(hi,3.64+h)[0],h) for h in [.91,1.82]]
 def rows(field,part):
  return {v.nodeLabel:np.asarray(v.data) for v in field.getSubset(region=part).values}
 def jump(fr):
  l=rows(fr.fieldOutputs['U'],lo);u=rows(fr.fieldOutputs['U'],hi);lower=pick(lo,3.64)[0]
  return np.array([[u[int(j)][1]-l[int(i)][1] for i,j in zip(a,b)] for a,b in zip(lower,iface)])
 def gradients(fr):
  l=rows(fr.fieldOutputs['U'],lo);u=rows(fr.fieldOutputs['U'],hi)
  return np.array([[[(u[int(j)][1]-l[int(i)][1])/(2*h) for i,j in zip(Lrow,Urow)] for Lrow,Urow in zip(L,U)] for L,U,h in levels])
 def contact(fr,name):
  key=next(k for k in fr.fieldOutputs.keys() if k.split()[0]==name and 'CSEG_02-1_SURF_BOTTOM/' in k)
  # Output may include both faces. Keep upper segment's bottom nodes only.
  d={v.nodeLabel:float(v.data) for v in fr.fieldOutputs[key].values if v.instance.name==hi.name}
  return np.array([[d[int(i)] for i in row] for row in iface])
 pp=contact(g,'CPRESS')/1e6;basegrad=gradients(g)
 frames=list(db.steps['NTM_PILOT'].frames)
 if ix==0:
  modes=list(db.steps['MODAL_30'].frames)[1:];np.savez_compressed(str(out/'joint_modes.npz'),B=np.array([gradients(f) for f in modes]),p0=pp,jump_modes=np.array([jump(f) for f in modes]),gap0=contact(g,'COPEN'),weights=weights,labels=iface,r=r)
 np.savez_compressed(str(out/('joint_native_%d.npz'%ix)),time=[f.frameValue for f in frames],p0=pp,gap0=contact(g,'COPEN'),jump=[jump(f)-jump(g) for f in frames],pressure=[contact(f,'CPRESS')/1e6 for f in frames],opening=[contact(f,'COPEN') for f in frames],gradient=[gradients(f)-basegrad for f in frames])
 print(path,pp.min(),pp.max(),len(frames));db.close()
