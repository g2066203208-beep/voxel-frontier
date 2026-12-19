"""Offline audit of the archived 81-point spectra and selected response vectors."""
from pathlib import Path
import hashlib, csv, json, itertools
import numpy as np
from scipy.optimize import linprog
P=Path(__file__).resolve().parent
data=(P/'input.json').read_bytes()
d=json.loads(data)
def write(name,rows):
    with (P/name).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
T=np.asarray(d['periods'])
rec=d['records']
R=np.asarray([r['RotD50'] for r in rec]).T
idx={r['id']:i for i,r in enumerate(rec)}
groups=[s for s in itertools.combinations(range(len(rec)),7) if len({rec[i]['event'] for i in s})==7]
assert R.shape==(81,11) and len(groups)==52 and len(set(rec[i]['event'] for i in range(11)))==8
t1=float(d['levels'][0]['T1_s']); i1=np.where(T==t1)[0].item()
def shape(tg):
    x=np.minimum(6.,T)
    return 9.81*np.where(x<=tg,1.,np.where(x<=5*tg,(tg/x)**.9,5**(-.9)-.02*(x-5*tg)))*(x/T)**2
# Treat alpha as a continuous scale of the target SHAPE, not as an intensity.
# For each suite s, the joint linear feasible set in (a1,...,a7,alpha)
# projects onto a single closed interval on the alpha axis, or is empty.
allsets=[];bounds={}
def key(s):return '|'.join(rec[i]['id'] for i in s)
for tg in [.35,.40]:
    F=shape(tg); q=[]
    for s in groups:
        B=R[:,s]/(7*F[:,None])
        A=np.vstack([np.column_stack([B,np.full(len(T),-1.2)]),np.column_stack([-B,np.full(len(T),.8)])])
        endpoints=[]
        for sign in [1.,-1.]:
            sol=linprog(np.r_[np.zeros(7),sign],A_ub=A,b_ub=np.zeros(len(A)),bounds=[(.5,5.)]*7+[(0,None)],method='highs')
            if sol.status==2: break
            assert sol.success, sol.message
            a=sol.x[:7]; al=float(sol.x[7]); rel=B@a/al-1
            assert max(abs(rel))<.2000001 and np.min(a)>=.4999999 and np.max(a)<=5.0000001
            endpoints.append((al,'|'.join('%.14g'%v for v in a),'|'.join('%+.9g'%(np.sign(y)*x) for x,y in zip(T,rel) if abs(abs(y)-.2)<1e-7)))
        assert len(endpoints) in (0,2)
        if endpoints:
            lo,hi=endpoints
            assert lo[0]<=hi[0]+1e-9
            q.append((lo[0],hi[0],key(s)))
        else:lo=hi=('','','')
        allsets.append(dict(Tg_s=tg,records=key(s),alpha_min=lo[0],alpha_max=hi[0],scales_at_min=lo[1],scales_at_max=hi[1],signed_active_periods_at_min_s=lo[2],signed_active_periods_at_max_s=hi[2]))
    union=[]
    for lo,hi,k in sorted(q):
        if not union or lo>union[-1][1]+1e-9: union.append([lo,hi])
        else: union[-1][1]=max(hi,union[-1][1])
    bounds[tg]=q
    print('Tg',tg,'nonempty',len(q),'union',union)
write('suite_bounds.csv',allsets)
tab=d['printed']; results=[]
for i,r in enumerate(d['levels']):
    k=r['scenario'];a=float(r['alpha_max']);tg=float(r['tg_s']); target=shape(tg)*a
    assert tg==(.40 if k[-1]=='R' else .35) and r['site']=='II' and r['group']=='1'
    tr=tab['r52-site-tab'][int(k[1])-5]
    assert float(tr[1].strip('g'))==float(r['design_basic_g']) and a==float(tr[2+'FDR'.index(k[-1])])
    assert np.max(abs(target-r['CD']))<1e-12
    assert abs(target[i1]-float(r['CD_at_T1']))<1e-12 and abs(target[i1]*t1/6-float(r['CV_at_T1']))<1e-12
    assert abs(target[T==6].item()-float(r['target_at_6']))<1e-12
    fit=d['minimax'][i]; assert fit['scenario']==k
    s=tuple(idx[v] for v in fit['record_ids'].split(';')); assert tuple(sorted(s)) in groups
    mult=np.array(list(map(float,fit['scales'].split(';')))); assert np.all((mult>=.5)&(mult<=5))
    vals=R[:,s]@mult/(7*target)
    err=max(abs(vals-1.))
    assert abs(err-float(fit['minimax_error']))<1e-8
    upper=np.max([R[:,s].mean(axis=1)*5. for s in groups],axis=0)/target
    j=upper.argmin()
    eligible=[g for lo,hi,g in bounds[tg] if lo-1e-9<=a<=hi+1e-9]
    sr=tab['r53-spectrum-tab'][i+1]
    assert bool(eligible)==(err<.20)==(sr[-1]=='可达')
    assert '%.3f'%upper[i1]==sr[2] and '%.2f'%(100*err)==sr[3]
    results.append(dict(scenario=k,Tg_s=tg,alpha_max=a,target_6=target[T==6].item(),target_T1=target[i1],single_period_upper_T1_ratio=upper[i1],weakest_upper_T_s=T[j],weakest_upper_ratio=upper[j],minimax_T1_ratio=vals[i1],minimax_error=err,eligible_groups=len(eligible),eligible_records=' || '.join(eligible)))
    print(k,len(eligible),'single upper',T[j],upper[j],'best first',vals[i1])
write('nine_checks.csv',results)
# The 8-degree design-level counterexample within 6 s. Impose only the
# upper bound at 1 s. Independently check the exact greedy optimum by LP.
tar=shape(.35)*.45
two=[]
for s in groups:
    ratio=R[:,s]/(7*tar[:,None])
    x=ratio[T==1].ravel();y=ratio[T==6].ravel()
    a=np.full(7,.5)
    assert x@a<=1.2
    for j in np.argsort(-y/x):
        a[j]+=np.clip((1.2-x@a)/x[j],0,4.5)
    sol=linprog(-y,A_ub=x[None,:],b_ub=[1.2],bounds=(.5,5.),method='highs')
    assert sol.success and abs(sol.fun+y@a)<1e-9
    two.append(dict(records=key(s),ratio_1s=x@a,max_ratio_6s=y@a,max_mean_6s=y@a*tar[T==6].item(),scales='|'.join('%.14g'%n for n in a),unconstrained_upper_mean_9s=5*R[T==9][:,s].mean(),unconstrained_upper_ratio_9s=5*ratio[T==9].sum()))
write('I8D_bounds.csv',two)
for col in ['max_ratio_6s','unconstrained_upper_ratio_9s']:
    r=max(two,key=lambda row:row[col])
    print(col,r)
    assert r[col]<.8
assert abs(5*max(R[T==9][:,s].mean() for s in groups)-.22598383576065467)<1e-10
# Extracted vectors are a fixed-time check. Separate peaks and full histories
# remain documented by the archived primary study, with no ODE being run here.
for u,z in zip(d['combined'],tab['r52-combined-tab'][1:]):
    assert float(u['damping'])==float(z[1].strip('%'))/100
    assert ['%.4f'%float(u['U_m']),'%.4f'%float(u['A_ms2']),'%.3f'%float(u['tendon_delta_MPa'])]==z[2:]
peaks={(r['scenario'],r['case']):r for r in d['peaks']}
v={float(z['t']):z for z in d['vectors']}
wind=peaks['wind','1ETM'];ref=peaks['I7R','EQ07']; vr=[]
for k in ['I6D','I7D','I8D','I7R']:
    eq,w=peaks[k,'EQ07'],peaks[k,'1ETM+EQ07']
    ratio=float(w['raw_scale'])/float(ref['raw_scale'])
    assert abs(float(w['raw_scale'])*R[i1,idx['EQ07']]-next(r['target_T1'] for r in results if r['scenario']==k))<1e-12
    if k.endswith('D'):
        row=tab['r52-levels-tab'][int(k[1])-5]
        assert [row[1],*row[2:]]==['%.6f'%float(w['raw_scale']),*['%.4f'%float(r[c]) for c in ['U_m','A_ms2'] for r in [eq,w]],'%.3f'%float(w['tendon_delta_MPa'])]
    for typ,col in [('U','U_m'),('A','A_ms2')]:
        for label,r in [('wind',wind),('earthquake',eq),('combined',w)]:
            t=float(r[typ+'_time_s']);x=np.asarray(v[t]['W_'+typ]);y=ratio*np.asarray(v[t]['E_'+typ])
            W,E,C=map(np.linalg.norm,[x,y,x+y]);dot=x@y
            assert abs(dict(wind=W,earthquake=E,combined=C)[label]-float(r[col]))<1e-9
            vr.append(dict(scenario=k,quantity=typ,peak_of=label,t_s=t,wind=W,quake=E,dot_product=dot,cos_direction=dot/(W*E),combined=C,peak_sum=float(wind[col])+float(eq[col])))
write('at_peak.csv',vr)
print('input_sha256',hashlib.sha256(data).hexdigest())
