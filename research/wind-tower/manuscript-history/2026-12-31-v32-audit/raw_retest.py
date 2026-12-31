"""Repeat all discrete lower bounds and continuous upper tests on the unscreened 48 point histories.
python raw_retest.py source_v32 supplement
No V32 stress candidate curves, and no V32 functions are used here.
"""
import numpy as np,sys,csv
from pathlib import Path
from collections import defaultdict
from second_check import dp_minimum,proof,ids,qval,rows
root,sup=map(Path,sys.argv[1:3])
with np.load(sup/'response_005.npz') as z:
    raw={k:z[k].astype(float)/1e6 for k in z if k not in ('g','inside')}
    ini=z['g'].astype(float)
    mask=z['inside']
with np.load(root/'inputs/moments.npz') as z:
    bend={k:z[k].astype(float) for k in z}
def vm2(a):
    x,y,z,h,i,j=np.moveaxis(a,-1,0)
    return .5*((x-y)**2+(x-z)**2+(y-z)**2)+3*(h*h+i*i+j*j)
def normalize(q):
    return q/np.max(np.abs(q))
def lengths(q,s):
    y=qval(q,s)
    return (y.max())**.5
def sets_from_row(row):
    a=ids(row['old_ids']);b=ids(row['joint_ids'])
    c=ids(row['extra_ids']);d=ids(row['both_ids'])
    assert not a&c
    return {'old':a,'joint':b,'keep':a|c,'both':d}
def build(name):
    wind,rec,ang,on=name.split('_');sgn=1 if ang=='000' else -1
    j=(int(on)-30)*4
    e=bend[rec]*sgn;w=bend[wind][j:j+len(e)]
    result={}
    for i,k in enumerate(('C31','FL','S01')):
        a=w[:,i]+.3125*e[:,i];b=.6875*e[:,i]
        coeff=np.column_stack(((a*a).sum(1),2*(a*b).sum(1),(b*b).sum(1)))
        result[k]=(normalize(coeff),np.arange(len(e)))
    se=sgn*raw[rec];sw=raw[wind][j*5:j*5+len(se)]
    assert len(se)==len(sw) and (len(se)+4)//5==len(e)
    # Recover squared-stress quadratic from evaluations at x=0,1/2,1.
    u=ini+sw
    lo=vm2(u+.3125*se);mid=vm2(u+.65625*se);hi=vm2(u+se)
    a=2*(lo+hi-2*mid)
    q=np.stack((lo,hi-lo-a,a),axis=-1)
    assert q.shape==(len(se),48,3)
    for region,idx in [('inner',mask),('outer',~mask)]:
        r=q[:,idx,:];n=r.shape[1]
        result[region]=(normalize(r.reshape(-1,3)),np.repeat(np.arange(len(se))//5,n))
        result['c_'+region]=(normalize(r[::5].reshape(-1,3)),np.repeat(np.arange(len(e)),n))
    return result,len(se)
if __name__=='__main__':
    cert=defaultdict(list)
    for v in rows('requirements.csv'):
        cert[v['case'],v['strategy']].append((v['channel'],float(v['normalized_coordinate']),ids(v['eligible_ids'])))
    for v in rows(root/'results/mixed_witness.csv'):
        if int(v['disjoint']):
            cert[v['case'],'joint'].append((v['channel'],(16*float(v['r'])-5)/11,ids(v['eligible'])))
    out=[]
    trials=rows('intervals.csv')
    assert len(trials)==len({v['case'] for v in trials})==630
    for j,row in enumerate(trials):
        key=row['case'];chan,nframes=build(key)
        group=sets_from_row(row)
        # Verify each reported old worst point directly, test the 1% certificate for old passes.
        k=row['worst_channel']
        q,b=chan[k];s=(float(row['r_old'])-.3125)/.6875
        actual=100*(1-lengths(q[np.isin(b,list(group['old']))],s)/lengths(q,s))
        assert abs(actual-float(row['old_pct']))<2.e-7,(key,actual,row['old_pct'])
        fail=actual>1.
        cache={};parts=[]
        for mode in ('old','joint','keep','both'):
            held=group['old'] if mode=='keep' else set()
            pick=group[mode]
            if mode=='old' and fail:
                continue
            if mode!='old':
                tests=[]
                for c,s,expect in cert[key,mode]:
                    q,b=chan[c]
                    yy=qval(q,s)
                    cand=set(b[yy>=yy.max()*.9801-2.e-13])
                    assert cand==expect and not cand&held and cand&pick,(key,mode,c,cand,expect)
                    tests.append(cand)
                assert dp_minimum(tests)==len(pick-held)
            for c,(q,b) in chan.items():
                if c.startswith('c_') and mode!='both':
                    continue
                use=(c,tuple(sorted(pick)))
                if use not in cache:
                    cache[use]=proof(q,b,pick)
                parts.append(cache[use])
        out.append((key,nframes,nframes*48,actual,int(fail),len(group['joint']),len(group['keep']),len(group['both']),
                    sum(i[0] for i in parts),max(i[1] for i in parts)))
        if (j+1)%50==0:print(j+1,flush=True)
    with open('raw_retest.csv','w',newline='',encoding='utf-8') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('case fine_times point_times old_witness_pct old_fails joint locked extended interval_tests max_normalized_residual'.split())
        w.writerows(out)
    print('cases',len(out),'point times',sum(x[2] for x in out),'largest normalized residual',max(x[-1] for x in out))
    print('old failures, joint, locked, extended, tests',*[sum(x[k] for x in out) for k in (4,5,6,7,8)])
