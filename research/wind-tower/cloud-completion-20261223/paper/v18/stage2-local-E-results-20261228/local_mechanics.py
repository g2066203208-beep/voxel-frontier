"""Translate a target change of sectional EI into an illustrative circular-ring thickness.
No material substitutions, capacity check, or dynamic-equivalence assumption."""
import csv, math
from pathlib import Path
here=Path(__file__).resolve().parent
assert __debug__ and here.drive.upper()=='D:'
src=here/'section_geometry.csv'
if not src.is_file():
    src=here.parents[1]/'paper_v18_20261227/load_path/section_geometry.csv'
    assert src.is_file()
    with (here/'section_geometry.csv').open('xb') as out:out.write(src.read_bytes())
rr=[]
for row in csv.DictReader(src.open(encoding='utf-8-sig')):
    if row['section'] not in ('CUT123','CUT127','edge'):continue
    D,d=float(row['outer_D_m']),float(row['inner_d_m'])
    t=.5*(D-d); A=math.pi/4*(D**2-d**2); I=math.pi/64*(D**4-d**4)
    assert math.isclose(I,float(row['I_m4']),rel_tol=1.e-8)
    assert math.isclose(A,float(row['area_m2']),rel_tol=1.e-8)
    for ratio in (.99,1.01):
        di=(D**4-ratio*(D**4-d**4))**.25
        assert math.isclose((D**4-di**4)/(D**4-d**4),ratio,rel_tol=1.e-11)
        ta=(D-di)*.5
        area_ratio=(D**2-di**2)/(D**2-d**2)
        rr.append(dict(part=row['part'],section=row['section'],height_m=row['height_m'],outer_D_m=D,t0_mm=t*1.e3,
         EI_ratio=ratio,fixedE_t_mm=ta*1.e3,delta_t_mm=(ta-t)*1000,fixedE_mass_per_length_change_pct=100*(area_ratio-1),
         fixedE_mean_stress_change_pct_fixed_axial_force=100*(1/area_ratio-1),fixedE_bending_stress_change_pct_fixed_M=100*(1/ratio-1),
         fixed_geometry_mass_and_W_change_pct=0))
assert len([x for x in rr if x['section'] in ('CUT123','CUT127')])==4
with (here/'ring_check.csv').open('x',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
for a in rr:
    if a['EI_ratio']>1:print(a['part'],a['section'],a['delta_t_mm'],a['fixedE_mass_per_length_change_pct'])
