from odbAccess import openOdb
import sys,json,numpy as np
from pathlib import Path
d=openOdb(sys.argv[1],readOnly=True)
pt=d.rootAssembly.instances['PT_36X15P2-1']
res={}
for name,st in d.steps.items():
 frames=list(st.frames)
 r={'frames':len(frames),'last_field_time':float(frames[-1].frameValue) if frames else None,'period':float(st.timePeriod) if hasattr(st,'timePeriod') else None}
 if frames and 'S' in frames[-1].fieldOutputs and 'U' in frames[-1].fieldOutputs:
  f=frames[-1];stress={v.elementLabel:float(v.data[0]) for v in f.fieldOutputs['S'].getSubset(region=pt).values}
  disp={v.nodeLabel:np.array(v.data,dtype=float) for v in f.fieldOutputs['U'].getSubset(region=pt).values};pos={v.label:np.array(v.coordinates,dtype=float)+disp[v.label] for v in pt.nodes}
  p=[]
  for e in pt.elements:
   a,b=e.connectivity;v=pos[b]-pos[a];p.append(.00112*stress[e.label]*abs(v[1])/np.linalg.norm(v)/1.e6)
  assert len(p)==36;r.update(strands=len(p),vertical_PT_MN=sum(p),target_MN=39.75355895461417,difference_pct=100*(sum(p)/39.75355895461417-1))
 res[name]=r
d.close()
Path(sys.argv[2]).write_text(json.dumps(res,indent=2));print(res)
