"""abaqus python all_joints.py R57_IMPACT_A.odb"""
from odbAccess import openOdb
from pathlib import Path
import numpy as np,json,sys,csv
o=Path(__file__).resolve().parent;db=openOdb(sys.argv[1],readOnly=True);step=db.steps['NTM_PILOT']
hs={k.split()[-1]:np.array(h.data) for r in step.historyRegions.values() for k,h in r.historyOutputs.items() if k.startswith('CAREA') and '_SURF_BOTTOM/ASSEMBLY_CSEG_' in k}
rows=[]
for segment in range(2,32):
 name='CSEG_%02d-1'%segment;part=db.rootAssembly.instances[name];surface='ASSEMBLY_'+name+'_SURF_BOTTOM/ASSEMBLY_CSEG_%02d-1_SURF_TOP'%(segment-1);hist=hs[surface];nodes=part.nodeSets['FACE_BOTTOM'].nodes
 sectors={}
 for n in nodes:
  x,y,z=n.coordinates;angle=int(round(np.arctan2(z,x)*48/(2*np.pi)))%48;sectors.setdefault(angle,[]).append((np.hypot(x,z),n.label))
 assert len(sectors)==48 and all(len(v)==3 for v in sectors.values())
 rad=np.array([[r for r,n in sorted(sectors[k])] for k in range(48)])
 labels=np.array([[n for r,n in sorted(sectors[k])] for k in range(48)]).ravel()
 bounds=np.column_stack((rad[:,0],(rad[:,:-1]+rad[:,1:])/2,rad[:,-1]));w=np.diff(bounds**2,axis=1).ravel();w/=w.sum()
 for fr in step.frames:
  def field(n):
   k=next(k for k in fr.fieldOutputs.keys() if k.split()==[n,surface])
   d={v.nodeLabel:float(v.data) for v in fr.fieldOutputs[k].values if v.instance.name==name}
   return np.array([d[j] for j in labels])
  gap=field('COPEN');p=field('CPRESS');t=fr.frameValue
  area=np.interp(t,hist[:,0],hist[:,1])
  rows.append(dict(upper=segment,time=t,elevation_m=y,CAREA_m2=area,CAREA_over_initial=area/hist[0,1],nodal_positive_contact_fraction=w[p>0].sum(),nodal_closed_fraction=w[gap<=0].sum(),native_max_COPEN_mm=max(gap)*1000,positive_gap_nodes=int((gap>0).sum()),zero_pressure_nodes=int((p==0).sum())))
with (o/(sys.argv[2] if len(sys.argv)>2 else 'all_native_joints.csv')).open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
print(len(rows));db.close()
