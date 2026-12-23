import csv,json
from pathlib import Path
h=Path(__file__).resolve().parent
with (h/'peak.csv').open(encoding='utf8') as fp:rows=list(csv.DictReader(fp))
out=[]
for orig,mod in zip(rows[:12],rows[12:]):
    for key in ('case','t_s','element','angle_deg','inner_element'):
        assert orig[key]==mod[key]
    d=[float(orig[k])-float(mod[k]) for k in ('S22_initial_MPa','dS22_MPa','S22_MPa')]
    assert min(d)>0 and abs(d[0]+d[1]-d[2])<1.e-10
    out.append(dict(case=orig['case'],element=orig['element'],time_s=orig['t_s'],
        initial_reduction_MPa=d[0],perturbation_reduction_MPa=d[1],net_reduction_MPa=d[2],initial_fraction_pct=100*d[0]/d[2]))
with (h/'change.csv').open('w',encoding='utf8',newline='') as outfp:
    writer=csv.DictWriter(outfp,list(out[0]),lineterminator='\n')
    writer.writeheader();writer.writerows(out)
