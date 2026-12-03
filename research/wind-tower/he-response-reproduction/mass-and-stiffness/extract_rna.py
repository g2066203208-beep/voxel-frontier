from odbAccess import openOdb
from pathlib import Path
import numpy as np,re
out=Path('work/he_gravity')
src=Path(Path('outputs/R57_records/trial_path.txt').read_text().strip())/'R57_PT_RETRY'
deck=src.with_suffix('.inp').read_text()
masses={int(node):float(mass) for node,mass in re.findall(r'^\*Element, type=MASS, elset=[^\n]+\n\d+, (\d+)\n\*Mass,[^\n]+\n([^,\n]+)',deck,re.M|re.I)}
assert len(masses)==155
d=openOdb(str(src.with_suffix('.odb')),readOnly=True)
inst=d.rootAssembly.instances['RNA_FLEX_DPM-1']
ns=sorted(masses);u=[];rings=[];freq=[]
for f in list(d.steps['MODAL_30'].frames)[1:]:
    field=f.fieldOutputs['U']
    v={a.nodeLabel:a.data for a in field.getSubset(region=inst).values}
    u.append([v[q] for q in ns])
    ring=[r.data for r in field.getSubset(region=d.rootAssembly.nodeSets['SET_TOWER_TOP']).values]
    assert len(ring)==48
    rings.append(np.mean(ring,axis=0,dtype=float));freq.append(f.frequency)
d.close()
np.savez_compressed(str(out/'native_translation.npz'),node=ns,mass=[masses[q] for q in ns],u=u,ring=rings,freq=freq)
