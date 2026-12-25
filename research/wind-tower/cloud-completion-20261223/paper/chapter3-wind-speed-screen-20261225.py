"""Recompute wind speed conditional finite effects from archived measured RNA peaks; no solver."""
from pathlib import Path
import json, statistics, math
p=Path(__file__).parent
source=json.loads((p/'turbulence-ntm-etm-screening-20261225.json').read_text())
saved=json.loads((p/'chapter3-wind-speed-screen-20261225.json').read_text())
speeds=saved['speeds']
v_range=speeds[-1]-speeds[0]
for model in ('NTM','ETM'):
    rows=[next(x for x in source['rows'] if x['v']==v and x['model']==model and x['seed']==20261124 and x['upflow_deg']==0) for v in speeds]
    assert len(rows)==5 and len({x['bts'] or saved['historical11BtsAudit']['hashes'][model] for x in rows})==5
    Y=[[*(x/1e3 for x in r['F']),*(x/1e6 for x in r['M'])] for r in rows]
    ref=Y[speeds.index(11.4)]
    dim=[[(b-a)*v_range/(v2-v1) for a,b in zip(y1,y2)] for y1,y2,v1,v2 in zip(Y,Y[1:],speeds,speeds[1:])]
    norm=[[x/r for x,r in zip(a,ref)] for a in dim]
    abs_mean=[statistics.mean(abs(x[i]) for x in norm) for i in range(6)]
    expected=next(r for r in saved['models'] if r['model']==model)
    assert all(math.isclose(x,y,rel_tol=1e-12,abs_tol=1e-12) for x,y in zip(abs_mean,expected['mean_abs']))
    print(model,'finite E',norm,'mean |E|',abs_mean)
