"""A posteriori ablation. Same fine stress histories, variable multiplier, same 1% test.
Use only V32 public files: python grid_test.py source_v32
The retained candidates contain all maximizers and all points within 1%. Thus the
1% pass/failure indicator on the frontier is valid; do not claim a >1% loss magnitude
without checking the selected blocks' other, pruned stress records.
"""
from pathlib import Path
import sys,csv
from collections import defaultdict
import numpy as np
from independent_time import moment,eligible,minimum,worst,horner,fields,SPAN,R0
src=Path(sys.argv[1])
with np.load(src/'inputs/moments.npz') as z: mom={k:z[k] for k in z}
z=np.load(src/'inputs/stress_frontier.npz')
rows=list(csv.DictReader(open(src/'results/mixed_blocks.csv',encoding='utf-8-sig')))
ns=(2,3,9,17,33)
results=[]
for j,row in enumerate(rows):
    key=row['case'];wind,eq,sign,start=key.split('_')
    e=mom[eq]*(1 if sign=='000' else -1)
    assert sign in ('000','180')
    i=(int(start)-30)*4
    w=mom[wind][i:i+len(e)]
    chan={s:(moment(w[:,k],e[:,k]),np.arange(len(e))) for k,s in enumerate(('C31','FL','S01'))}
    for name in ('inner','outer'):
        code=key+'_'+name
        qq=z[code];assert z[code+'_info'][1]<-1.e-10
        chan[name]=(qq[:,2:],qq[:,0].astype(int))
    opt=int(row['n_opt']);optset=fields(row['picked'])
    assert len(optset)==opt
    cache={}
    def failure(L):
        tag=tuple(sorted(L))
        if tag not in cache:
            answer=('',None)
            for name,(q,b) in chan.items():
                err,x=worst(q,b,L)
                if err>.01+1.e-10:
                    assert not eligible(q,b,x)&L
                    answer=(name,R0+SPAN*x)
                    break
                assert err<.01-1.e-10
            cache[tag]=answer
        return cache[tag]
    assert failure(optset)==('',None)
    masks=[];maxids=[]
    for x in np.linspace(0,1,33):
        group=[];peak=set()
        for q,b in chan.values():
            r=eligible(q,b,x)
            assert r&optset
            group.append(r)
            vals=horner(q,x)
            # First peak in time if several reach exactly the same value.
            peak.add(int(b[vals==vals.max()].min()))
        masks.append(group);maxids.append(peak)
    for n in ns:
        stride=32//(n-1)
        H=[a for group in masks[::stride] for a in group]
        L=minimum(H)
        A=set().union(*maxids[::stride])
        assert all(h&L and h&A for h in H) and len(L)<=min(opt,len(A))
        ka,xa=failure(A);kl,xl=failure(L)
        assert not (len(L)<opt and not kl)
        desc=lambda a:' '.join(map(str,sorted(a)))
        results.append((key,n,opt,len(A),int(bool(ka)),ka,xa,len(L),int(bool(kl)),kl,xl,int(len(L)<opt),desc(A),desc(L)))
    if (j+1)%100==0:print(j+1,flush=True)
with open('grid_test.csv','w',encoding='utf-8',newline='') as f:
    wr=csv.writer(f,lineterminator='\n')
    wr.writerow('case grid_size continuous_min peak_count peak_fail peak_channel peak_witness_r grid_min grid_fail grid_channel grid_witness_r unavoidable peak_blocks grid_blocks'.split())
    wr.writerows(results)
with open('grid_summary.csv','w',encoding='utf-8',newline='') as f:
    wr=csv.writer(f,lineterminator='\n')
    wr.writerow('wind grid_size num_cases continuous_blocks peak_blocks peak_failed grid_min_blocks grid_failed unavoidable'.split())
    for pref in ('W40','W50','W'):
        for n in ns:
            a=[r for r in results if r[0].startswith(pref) and r[1]==n]
            t=(pref,n,len(a))+tuple(sum(v[k] for v in a) for k in (2,3,4,7,8,11))
            wr.writerow(t);print(t)
