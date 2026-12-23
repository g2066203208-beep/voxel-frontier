"""Use archived ring observations and two named shape functions. Only standard Python 3.11."""
from pathlib import Path
from math import fsum
import csv, json, hashlib
base = Path(__file__).resolve().parent
source = base / 'mode_points.csv'
with source.open(encoding='utf-8-sig',newline='') as stream:
    data = list(csv.DictReader(stream))
series = {
    'He2024_eq3.24': [0.17888,3.08299,-4.57971,3.31473,-0.99689],
    'Xu2025_author_ms_eq3': [1.59106,-1.87776,3.47648,-2.55828,0.36850]
}
result = {'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
          'power_2_through_6':series, 'height_ratio':'y_m / 158.0','comparison':[]}
for mode,axis in (('1','Ux'),('2','Uz')):
    rows = sorted([r for r in data if r['group']=='ring' and r['mode']==mode],key=lambda r:float(r['y_m']))
    heights = [float(r['y_m']) for r in rows]
    assert len(set(heights))==len(rows)==35 and heights[-1]==158
    obs = [float(r[axis])/float(rows[-1][axis]) for r in rows]
    for name,terms in series.items():
        theory = [fsum(c*(y/158)**p for p,c in enumerate(terms,2)) for y in heights]
        assert abs(theory[-1]-1)<1.e-10
        mac = fsum(a*b for a,b in zip(obs,theory))**2 / (fsum(a*a for a in obs)*fsum(b*b for b in theory))
        delta = [abs(a-b) for a,b in zip(obs,theory)]
        if name.startswith('He'):
            assert round(mac,6)=={'1':0.999690,'2':0.999676}[mode]
            assert round(max(delta),5)=={'1':0.00969,'2':0.00951}[mode]
        result['comparison'].append(dict(mode=int(mode),axis=axis,n=len(rows),source=name,
                                    mac=mac,max_abs_difference=max(delta),level_m=heights[delta.index(max(delta))]))
print(json.dumps(result,indent=2))
