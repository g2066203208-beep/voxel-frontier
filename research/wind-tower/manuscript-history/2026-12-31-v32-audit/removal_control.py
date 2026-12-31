"""Ablate the continuous verification step. Neither the choices nor deletions use
the authors' optimal count or selected blocks. Both orders are reported.
python removal_control.py source_v32
"""
from pathlib import Path
import sys,csv,numpy as np
from independent_time import moment,worst,horner,eligible,R0,SPAN
from collections import Counter
src=Path(sys.argv[1]);N=(11,12,17,33)
with np.load(src/'inputs/moments.npz') as z:
    mom={k:z[k] for k in z}
z=np.load(src/'inputs/stress_frontier.npz')
keys=sorted(k[:-6] for k in z.files if k.endswith('_inner'))
assert len(set(keys))==len(keys)==630
results=[]
for j,key in enumerate(keys):
    wind,eq,sign,start=key.split('_')
    e=mom[eq]*(1 if sign=='000' else -1)
    i=(int(start)-30)*4
    w=mom[wind][i:i+len(e)]
    ch={s:(moment(w[:,k],e[:,k]),np.arange(len(e))) for k,s in enumerate(('C31','FL','S01'))}
    for name in ('inner','outer'):
        code=key+'_'+name
        qq=z[code];assert z[code+'_info'][1]<-1.e-10
        ch[name]=(qq[:,2:],qq[:,0].astype(int))
    cache={}
    def violation(L):
        opt=tuple(sorted(L))
        if opt not in cache:
            choice=('',None)
            for nm,(q,b) in ch.items():
                err,x=worst(q,b,L)
                assert abs(err-.01)>1.e-10
                if err>.01:
                    assert not eligible(q,b,x)&L
                    choice=nm,R0+SPAN*x
                    break
            cache[opt]=choice
        return cache[opt]
    desc=lambda a:' '.join(map(str,sorted(a)))
    for n in N:
        masks=[];pool=set()
        for p in range(n):
            x=p/(n-1)
            for q,b in ch.values():
                v=horner(q,x)
                pool.add(int(b[v==v.max()].min()))
                masks.append(eligible(q,b,x))
        assert not violation(pool)[0]
        for mode in ('sampled','continuous'):
            for order in ('asc','desc'):
                active=set(pool)
                for t in sorted(pool,reverse=(order=='desc')):
                    y=active-{t}
                    if not y or not all(u&y for u in masks):
                        continue
                    if mode=='sampled' or not violation(y)[0]:
                        active=y
                name,x=violation(active)
                results.append([key,n,mode,order,len(pool),len(active),int(bool(name)),name,x,desc(active)])
    if (j+1)%100==0:print(j+1,flush=True)
# Only after making every decision, compare against the certified unrestricted minimum.
ref={w['case']:int(w['n_opt']) for w in csv.DictReader(open(src/'results/mixed_blocks.csv',encoding='utf-8-sig'))}
for t in results:
    t.append(ref[t[0]])
    assert t[6] or t[5]>=t[-1]
    if t[2]=='continuous':assert not t[6]
def save(n,cols,array):
    with open(n+'.csv','w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(cols.split());w.writerows(array)
total=[]
for n in N:
    part=[t for t in results if t[1]==n]
    save('drop_'+str(n),'case n test order pool blocks failure channel witness_r selected minimum',part)
    for mode in ('sampled','continuous'):
        for order in ('asc','desc'):
            a=[t for t in part if t[2:4]==[mode,order]]
            row=[n,mode,order,len(a),sum(t[4] for t in a),sum(t[5] for t in a),sum(t[6] for t in a),sum(t[5]>t[-1] for t in a),sum(t[5]<t[-1] for t in a)]
            total.append(row);print(row)
save('removal','n test order cases pool blocks failures longer shorter',total)
