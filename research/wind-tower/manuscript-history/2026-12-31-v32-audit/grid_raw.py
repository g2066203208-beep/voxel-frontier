"""Check grid comparisons on the unfiltered archives. Run after grid_test.py.
python grid_raw.py source_v32 supplement
"""
import csv,sys
import numpy as np
from collections import defaultdict
from raw_retest import build
from second_check import ids,rows,qval,proof
from scipy.optimize import milp,Bounds,LinearConstraint
def lower(masks,n):
    # Discard only constraints implied by a subset. Prefer a disjoint lower certificate.
    reduced=[]
    for m in sorted(set(masks),key=lambda z:(len(z),sorted(z))):
        if not any(u<=m for u in reduced):reduced.append(m)
    def disjoint(group,need):
        if need<=0:return True
        for i,a in enumerate(group):
            if len(group)-i<need:break
            if disjoint([t for t in group[i+1:] if not a&t],need-1):return True
        return False
    if disjoint(reduced,n):return 'disjoint'
    blocks=sorted(set().union(*reduced))
    cost=np.ones(len(blocks))
    inc=np.array([[k in a for k in blocks] for a in reduced],float)
    res=milp(cost,integrality=cost,bounds=Bounds(0,1),constraints=LinearConstraint(inc,1,np.inf),
             options=dict(mip_rel_gap=0))
    assert res.success and abs(res.fun-n)<1.e-9 and res.mip_gap==0
    return 'milp'
data=defaultdict(list)
for it in rows('grid_test.csv'):
    data[it['case']].append(it)
assert len(data)==630
out=[];detail=[]
for j,(key,items) in enumerate(data.items()):
    chan,nf=build(key)
    chan={k:v for k,v in chan.items() if not k.startswith('c_')}
    assert len(chan)==5 and len(items)==5
    masks=[];peaks=[]
    for x in np.linspace(0,1,33):
        criteria=[];tops=set()
        for name,(q,b) in chan.items():
            yy=qval(q,x)
            criteria.append(frozenset(b[yy>=.9801*yy.max()-2.e-13]))
            tops.add(int(b[yy==yy.max()].min()))
        masks.append(criteria);peaks.append(tops)
    cache={}
    for it in items:
        n=int(it['grid_size']);step=32//(n-1)
        A=ids(it['peak_blocks']);B=ids(it['grid_blocks'])
        assert A==set().union(*peaks[::step])
        h=[i for seq in masks[::step] for i in seq]
        assert all(m&B and m&A for m in h)
        assert len(B)==int(it['grid_min']) and len(A)==int(it['peak_count'])
        method=lower(h,len(B))
        for name,L in [('peak',A),('grid',B)]:
            tag=tuple(sorted(L))
            c=it[name+'_channel']
            if not int(it[name+'_fail']):
                if tag not in cache:
                    cache[tag]=[proof(q,b,L) for q,b in chan.values()]
                assert max(r[1] for r in cache[tag])<=0
                continue
            r=float(it[name+'_witness_r']);x=(r-.3125)/.6875
            q,b=chan[c];v=qval(q,x)
            selected=np.flatnonzero(np.isin(b,list(L)))
            i=np.argmax(v);s=selected[v[selected].argmax()]
            actual=100*(1-np.sqrt(v[s]/v[i]))
            assert actual>1.
            lo=min(n-2,int(x*(n-1)));r0=.3125+lo*.6875/(n-1);r1=r0+.6875/(n-1)
            assert r0<r<r1
            detail.append((key,n,name,c,r0,r,r1,b[i],b[s],actual))
        out.append((key,n,method))
    if (j+1)%100==0:print(j+1,flush=True)
with open('grid_bounds.csv','w',encoding='utf-8',newline='') as f:
    wr=csv.writer(f,lineterminator='\n')
    wr.writerow('case n lower_certificate'.split());wr.writerows(out)
with open('grid_witness.csv','w',encoding='utf-8',newline='') as f:
    wr=csv.writer(f,lineterminator='\n')
    wr.writerow('case n method channel left_grid witness_r right_grid target_block best_selected_block loss_at_witness_pct'.split())
    wr.writerows(detail)
print('discrete optima',len(out),'disjoint',sum(x[2]=='disjoint' for x in out),'witnesses',len(detail))
