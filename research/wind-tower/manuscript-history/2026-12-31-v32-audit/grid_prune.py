"""Adversarial control: on the same raw resolution, keep actual peak blocks on a grid.
Then allow continuous verification and any deletions, but do not allow new blocks.
python grid_prune.py source_v32
"""
from independent_time import moment,worst,horner,fields,eligible,minimum,R0,SPAN
from pathlib import Path
from itertools import combinations
import csv,sys,numpy as np
from collections import Counter
src=Path(sys.argv[1])
with np.load(src/'inputs/moments.npz') as z:
    mom={k:z[k] for k in z}
z=np.load(src/'inputs/stress_frontier.npz')
rows=list(csv.DictReader(open(src/'results/mixed_blocks.csv',encoding='utf-8-sig')))
rank17={it['case']:fields(it['peak_blocks']) for it in csv.DictReader(open('grid_test.csv')) if int(it['grid_size'])==17}
cases=[];sweep=Counter();bad=Counter();tests=[]
def desc(x):return ' '.join(map(str,sorted(x)))
for j,row in enumerate(rows):
    key=row['case'];wind,eq,sign,start=key.split('_')
    e=mom[eq]*(1 if sign=='000' else -1)
    i=(int(start)-30)*4
    w=mom[wind][i:i+len(e)]
    ch={s:(moment(w[:,k],e[:,k]),np.arange(len(e))) for k,s in enumerate(('C31','FL','S01'))}
    for name in ('inner','outer'):
        code=key+'_'+name
        qq=z[code];assert z[code+'_info'][1]<-1.e-10
        ch[name]=(qq[:,2:],qq[:,0].astype(int))
    opt=int(row['n_opt'])
    cache={};witness={}
    def valid(L):
        if not L:return False
        key0=tuple(sorted(L))
        if key0 not in cache:
            cache[key0]=True
            for nm,(q,b) in ch.items():
                err,x=worst(q,b,L)
                assert abs(err-.01)>1.e-10
                if err>.01:
                    cache[key0]=False
                    h=eligible(q,b,x)
                    assert not L&h
                    witness[key0]=(nm,R0+SPAN*x,h)
                    break
        return cache[key0]
    assert valid(fields(row['picked']))
    pool=rank17[key]
    assert valid(pool)
    def drop(reverse):
        y=set(pool)
        for a in sorted(pool,reverse=reverse):
            if valid(y-{a}):y.remove(a)
        return y
    a=drop(False);b=drop(True)
    best=min([a,b],key=lambda x:(len(x),sorted(x)))
    done=False
    for size in range(opt,len(best)):
        for seq in combinations(sorted(pool),size):
            if valid(set(seq)):
                best=set(seq);done=True;break
        if done:break
    assert valid(best) and opt<=len(best)<=min(len(a),len(b))
    if len(best)>opt:
        # Every (best-1)-subset must fail. This also excludes each smaller subset.
        for seq in combinations(sorted(pool),len(best)-1):
            assert not valid(set(seq))
            nm,r,hit=witness[seq]
            tests.append((key,desc(seq),nm,r,desc(hit)))
    cases.append((key,opt,len(pool),len(a),len(b),len(best),desc(a),desc(b),desc(best),desc(fields(row['picked']))))
    top={}
    for n in range(2,34):
        s=set()
        for ii in range(n):
            x=ii/(n-1)
            if x not in top:
                qbest=set()
                for q,ids in ch.values():
                    y=horner(q,x)
                    qbest.add(int(ids[y==y.max()].min()))
                top[x]=qbest
            s|=top[x]
        sweep[n]+=len(s)
        bad[n]+=int(not valid(s))
        if n==17:assert s==pool
    if (j+1)%100==0:print(j+1,flush=True)
for fname,cols,data in [('grid_prune','case unrestricted all17 ascending descending restricted_min asc_ids desc_ids restricted_ids optimal_ids',cases),
                         ('grid_prune_exclusions','case subset field witness_r eligible_blocks',tests),
                         ('grid_sweep','grid_size blocks failures',[(i,sweep[i],bad[i]) for i in range(2,34)])]:
    with open(fname+'.csv','w',newline='',encoding='utf-8') as f:
        wr=csv.writer(f,lineterminator='\n')
        wr.writerow(cols.split());wr.writerows(data)
print('Totals',*[sum(a[i] for a in cases) for i in range(1,6)])
print('Cases exceeding minimum',*[sum(a[i]>a[1] for a in cases) for i in range(2,6)])
print('Smallest count among 2 to 33 with no failures',min((sweep[i],i)for i in range(2,34) if bad[i]==0),'exclusions',len(tests))
