from pathlib import Path
from odbAccess import openOdb
import csv
w=Path('work/he_modal')
d=openOdb(str(w/'HePush.odb'),readOnly=True)
def mean_u(f,region):
    values=f.fieldOutputs['U'].getSubset(region=d.rootAssembly.nodeSets[region]).values
    assert len(values)==(48 if region=='SET_TOWER_TOP' else 1)
    return sum(float(v.data[0]) for v in values)/len(values)
rows=[]
for f in d.steps['Push'].frames:
    rows.append([f.frameValue*500,mean_u(f,'SET_TOWER_TOP'),mean_u(f,'SET_RNA_RP')])
assert rows[0][0]==0
with (w/'pushover.csv').open('w',newline='') as out:
    writer=csv.writer(out)
    writer.writerow(['force_kN','ring_total_m','rna_total_m','ring_increment_m','rna_increment_m'])
    for force,ring,rna in rows:
        writer.writerow([force,ring,rna,ring-rows[0][1],rna-rows[0][2]])
print(rows)
d.close()
