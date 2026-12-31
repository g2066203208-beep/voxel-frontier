"""Test the Gauss point order against Abaqus' own extrapolation to element nodes.
Only existing ODBs are read, via readOnly with no new field written.
"""
import numpy as np,os,json
from odbAccess import openOdb
from abaqusConstants import ELEMENT_NODAL,INTEGRATION_POINT,ON
from pathlib import Path as P
sn=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
out=[]
for case,part,eids in [('I4B','CSEG_31-1',[645,646,647,648,252]),('G624','FLANGE_SOLID-1',[13452,11904,11761,13458,13026])]:
 f=P(case)/'run.odb';stat=f.stat()
 db=openOdb(path=str(f.resolve()),readOnly=True)
 try:
  field=db.steps['WE_114_D05'].frames[237].fieldOutputs['S'];ins=db.rootAssembly.instances[part]
  for eid in eids:
   el=ins.getElementFromLabel(label=eid)
   assert el.type=='C3D8I'
   a=field.getSubset(region=el)
   ig=a.getSubset(position=INTEGRATION_POINT,readOnly=ON);eg=a.getSubset(position=ELEMENT_NODAL,readOnly=ON)
   s0={v.integrationPoint:np.copy(v.data) for v in ig.values if v.elementLabel==eid}
   s1={v.nodeLabel:np.copy(v.data) for v in eg.values if v.elementLabel==eid}
   assert len(s0)==len(s1)==8,(eid,len(s0),len(s1))
   g=np.array([s0[i]for i in range(1,9)],float)
   v=np.array([s1[i]for i in el.connectivity],float)
   stats=[]
   for perm in (np.arange(8),np.array([0,1,3,2,4,5,7,6])):
    gp=sn[perm]/np.sqrt(3)
    N=np.prod(1+gp[:,None,:]*sn[None,:,:],axis=2)/8
    stats.append(float(np.linalg.norm(g-N@v)/np.linalg.norm(g)))
   print(case,eid,stats,flush=True)
   out.append(dict(model=case,part=part,element=eid,frame=237,relative_error_node_order=stats[0],relative_error_lexicographic=stats[1]))
 finally:db.close()
 assert stat.st_size==f.stat().st_size and stat.st_mtime_ns==f.stat().st_mtime_ns
P('ip_extrapolation.json').write_text(json.dumps(out,indent=2)+'\n')
