from odbAccess import openOdb
from pathlib import Path
import numpy as np,json
w=Path('work/he_modal');d=openOdb(str(w/'HeTangent.odb'),readOnly=True);rows={}
for name in ['RingX','RnaX']:
 f=d.steps[name].frames[-1].fieldOutputs['U']
 rows[name]={}
 for region in ['SET_TOWER_TOP','SET_RNA_RP']:
  vals=[float(v.data[0]) for v in f.getSubset(region=d.rootAssembly.nodeSets[region]).values]
  assert len(vals)==(48 if region=='SET_TOWER_TOP' else 1);rows[name][region]=np.mean(vals)
d.close();(w/'native_compliance_mm_per_kN.json').write_text(json.dumps({k:{j:1000*v for j,v in vs.items()} for k,vs in rows.items()},indent=2));print(rows)
