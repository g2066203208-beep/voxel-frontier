"""Portable verification from the delivered synchronised traces, no proprietary software."""
from pathlib import Path
import csv
import math
import json
from collections import defaultdict
root=Path(__file__).resolve().parent
def read(file):
    with (root/file).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
def same(a,b,eps=1.e-7):
    assert math.isclose(float(a),float(b),abs_tol=eps,rel_tol=1.e-9),(a,b)
series=defaultdict(list)
for row in read('trace.csv'):
    series[row['series'],row['model']].append({k:float(row[k]) if row[k] else None for k in 'tUBMKSCDPF'})
assert len(series)==12
scores={}
compact=[]
for (case,model),rows in series.items():
    wind=case.startswith('U50_')
    t=[r['t'] for r in rows]
    assert t==[r['t'] for r in series[case,'A100']]
    assert len(t)==(2401 if wind else 85)
    same(t[0],0 if wind else 30)
    same(t[-1],599.95 if wind else 134.995,6.e-5)
    for a,b in zip(t[:-2],t[1:-1]):
        same(b-a,.25 if wind else 1.25,6.e-5)
    assert all((r['K'] is None)==(model=='N100') for r in rows)
    for window in (('full','cut60')if wind else ('full',)):
        pool=[r for r in rows if window=='full' or r['t']>=60]
        peak={k:max(pool,key=lambda r:r[k]) for k in 'UBMKSCDPF' if pool[0][k] is not None}
        for rule in ('U','B','M','K','UB','UM','UK'):
            chosen={peak[k]['t']:peak[k] for k in rule} if set(rule)<=set(peak) else {}
            item=dict(series=case,model=model,window=window,rule=rule,selected_s='|'.join('%g'%k for k in sorted(chosen)),
                      n_selected=len(chosen)if chosen else '',available=int(bool(chosen)))
            for k in 'SCFDP':
                maxval=peak[k][k]
                if chosen:
                    best=max((chosen[t]for t in sorted(chosen)),key=lambda q:q[k])
                    loss=(maxval-best[k])*100/maxval
                    data=(peak[k]['t'],maxval,best['t'],best[k],maxval-best[k],loss)
                else:data=None
                scores[case,model,window,rule,k]=data
                item[k+'_omission_pct']='%.6f'%loss if chosen else ''
            compact.append(item)
tab=read('scores.csv')
assert len(tab)==len(scores)==630
for r in tab:
    key=tuple(r[k]for k in ('series','model','window','rule','metric'))
    q=scores[key]
    if q is None:
        assert r['available']=='0' and not r['read_MPa'] and not r['missing_pct']
        continue
    assert r['available']=='1'
    for name,val in zip(['peak_t','peak_MPa','value_t','read_MPa','missing_MPa','missing_pct'],q):
        same(r[name],val)
pairs=read('matched.csv')
assert len(pairs)==315
for r in pairs:
    case=r['series']
    model=r['model_variant']
    raw=scores[case,model,r['window'],r['rule'],r['metric']]
    baseline=scores[case,'A100',r['window'],r['rule'],r['metric']]
    if raw is None:
        assert not r['difference_missing_pct']
    else:
        same(r['difference_missing_pct'],raw[-1]-baseline[-1])
        same(r['difference_peak_MPa'],raw[1]-baseline[1])
        if r['window']=='cut60':
            same(scores[case,model,'full',r['rule'],r['metric']][-1],raw[-1])
            same(scores[case,'A100','full',r['rule'],r['metric']][-1],baseline[-1])
assert len([v for v in scores.values() if v is None])==30
with (root/'compact.csv').open('w',newline='',encoding='utf-8-sig') as f:
    writer=csv.DictWriter(f,fieldnames=list(compact[0]))
    writer.writeheader()
    writer.writerows(compact)
print('PASS',len(series),'trajectories',sum(map(len,series.values())),'aligned records',sum(x is not None for x in scores.values()),'scores, 30 unavailable,',len(pairs),'pairs (including window checks)')
