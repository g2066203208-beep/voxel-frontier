from odbAccess import openOdb
from pathlib import Path
import numpy as np,json,sys
n=int(sys.argv[1]);path=('D:/temp/BF8_EQ01_design/BF8_bounded.odb' if n==8 else ('D:/temp/TendonPair_EQ04/S%d/P%d_EQ04.odb'%(n,n)))
d=openOdb(path,readOnly=True);frame=d.steps['PT_BALANCE'].frames[-1];part=d.rootAssembly.instances['CSEG_31-1']
nodes=[403,349];els={e.label for e in part.elements if set(nodes).intersection(e.connectivity)}
out=dict(strands=n,time=frame.frameValue,element_labels=sorted(els),fields=list(frame.fieldOutputs.keys()),ranges={})
for k in ['S','DAMAGET','DAMAGEC','PEEQ','PEEQT']:
 if k not in frame.fieldOutputs.keys():continue
 values=list(frame.fieldOutputs[k].getSubset(region=part).values)
 if k=='S':
  metrics=[('S22_MPa',lambda v:float(v.data[1])/1e6),('Pmax_MPa',lambda v:float(v.maxPrincipal)/1e6),('Pmin_MPa',lambda v:float(v.minPrincipal)/1e6)]
 else:metrics=[(k,lambda v:float(v.data))]
 for name,func in metrics:
  vals=[func(v) for v in values if v.elementLabel in els]
  if vals:out['ranges'][name]=[min(vals),max(vals)]
d.close();Path(sys.argv[2]).write_text(json.dumps(out,indent=2));print(out['ranges'])
