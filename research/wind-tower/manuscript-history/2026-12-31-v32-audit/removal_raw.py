"""Verify final sets and counterexamples from removal_control.py using every unpruned stress sample.
python removal_raw.py source_v32 supplement
"""
from raw_retest import build
from second_check import proof,rows,ids,qval
from collections import defaultdict
import csv,numpy as np
data=defaultdict(list)
for n in (11,12,17,33):
    for r in rows('drop_'+str(n)+'.csv'):
        data[r['case']].append(r)
orig={v['case']:v for v in rows('grid_prune.csv')}
out=[];gap=[];eq=[]
for j,(key,rs) in enumerate(data.items()):
    assert len(rs)==16
    cs,t=build(key)
    cs={k:v for k,v in cs.items() if not k.startswith('c_')}
    assert len(cs)==5
    seen={};witness=0
    for r in rs:
        select=ids(r['selected']);pat=tuple(sorted(select))
        if r['test']=='continuous' and r['n']=='17':
            assert select==ids(orig[key][r['order']+'_ids'])
            if r['order']=='asc':eq.append(select==ids(orig[key]['optimal_ids']))
        if int(r['failure']):
            assert r['test']=='sampled'
            q,b=cs[r['channel']]
            s=(float(r['witness_r'])-.3125)/.6875
            v=qval(q,s)
            p=100*(1.-np.sqrt(v[np.isin(b,list(select))].max()/v.max()))
            assert p>1.
            gap.append([key,r['n'],r['order'],r['channel'],r['witness_r'],p])
            witness+=1
        elif pat not in seen:
            checks=[proof(q,b,select) for q,b in cs.values()]
            seen[pat]=max(w[1] for w in checks)
    assert max(seen.values())<=0
    out.append((key,len(rs),len(seen),witness,max(seen.values())))
    if (j+1)%100==0:print(j+1,flush=True)
assert len(out)==630
for n,cols,values in [('removal_proof','case trials unique_success_sets failure_witnesses normalized_residual',out),
                      ('removal_misses','case grid order channel witness_r loss_at_witness_pct',gap)]:
    with open(n+'.csv','w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(cols.split());w.writerows(values)
print('cases',len(out),'tested',sum(t[1] for t in out),'unique verified',sum(t[2] for t in out),'failures',len(gap),'equal17',sum(eq))
