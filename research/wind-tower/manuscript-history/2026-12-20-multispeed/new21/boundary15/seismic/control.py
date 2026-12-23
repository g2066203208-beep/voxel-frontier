"""Five-point RotD50 diagnostics using the archived R4 controls only.
Python 3 + NumPy + scipy.optimize.linprog. No input record, ODB or solver is modified.
Run python -B control.py from any directory. Outputs stay next to this file.
"""
from pathlib import Path
import csv, hashlib, json, sys
import numpy as np
import scipy
from scipy.optimize import linprog
O=Path(__file__).resolve().parent
N=O.parents[1]
S=N/'seismic'
P=N/'paper/v14/manuscript-advisor-v31.json'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):
    with p.open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def save(name,rows):
    with (O/name).open('w',encoding='utf8',newline='')as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
inputs=[S/x for x in ('screen.csv','R4_modes.csv','spectrum.csv','K05_modal_excerpt.txt','check.json','sources.csv','spectrum.py')]+[P]
sha={p.relative_to(N).as_posix():digest(p)for p in inputs}
source=json.loads((S/'check.json').read_bytes())
freq=np.array([float(l.split()[3])for l in (S/'K05_modal_excerpt.txt').read_text('latin1').splitlines()[4:8]])
T=1./freq
assert len(T)==4 and source['zeta']==.05 and abs(T[0]-source['R4_T1_s'])<1e-12
paper={b['id']:b for c in json.loads(P.read_bytes())['chapters'] for b in c['blocks']}
levels=paper['r52-site-tab']['rows']
assert '0.35' in paper['r52-site']['text'] and '0.40' in paper['r52-site']['text']
models=['I6D','I7D','I8D','I7F','I7R']
titles=['6度设防','7度设防','8度设防','7度多遇','7度罕遇']
events=[r['eq']for r in load(S/'sources.csv')]
assert events==['EQ%02d'%k for k in range(1,8)]
base={(r['scenario'],r['eq']):r for r in load(S/'screen.csv')}
assert len(base)==28
def params(code):
    return float(levels[int(code[1])-5][{'F':2,'D':3,'R':4}[code[2]]]),(.4 if code[2]=='R' else .35)
assert [params(x)[0]for x in models]==[.12,.23,.45,.08,.5]
def tar(t,code):
    amp,tg=params(code)
    assert t>=.1
    u=min(t,6.)
    val=1. if u<=tg else (tg/u)**.9 if u<=5*tg else 5.**(-.9)-.02*(u-5*tg)
    return 9.81*amp*val*(u/t)**2
labels=['T1','T2','T3','T4','Tg']
def src(r):
    v=[float(r['ratio_at_R4_mode_'+str(k)])for k in range(1,5)]+[float(r['ratio_at_Tg'])]
    return np.asarray(v)
def per(code):return [*T,params(code)[1]]
def target(code):return np.array([tar(t,code)for t in per(code)])
def unscale(code,ev):
    q=base[code,ev]
    assert params(code)[1]==float(q['Tg_s'])
    return src(q)*target(code)/float(q['raw_scale_BF8'])
def err(q):return float(max(abs(q-1)))
# Rebuild absolute spectra from the stored pre-screen before any multiplier cap.
# I6D was not tabulated there. It has the same Tg and shape as I7D, not the same amplitude.
raw={}
for eq in events:
    for code in models[1:]:
        for t,x in zip(per(code),unscale(code,eq)):
            assert abs(x-raw.setdefault((t,eq),x))<1e-10
        q=base[code,eq]
        assert abs(float(q['raw_scale_BF8'])/src(q)[0]-float(q['scale_needed_at_R4']))<1e-12
residual=[]
for rec in load(S/'R4_modes.csv')+load(S/'spectrum.csv'):
    eq,code=rec['eq'],rec['scenario']
    t=float(rec.get('T_s',rec.get('period_s')))
    if t not in per(code):continue
    residual.append(abs(float(rec.get('RotD50_ms2',rec.get('rotD50_ms2')))/float(base[code,eq]['raw_scale_BF8'])-raw[t,eq]))
assert len(residual)==90 and max(residual)<1e-10
def LP(M,bounds,anchor=False):
    # M maps nonnegative common horizontal scale(s) into response / target.
    n=M.shape[1]
    a=np.vstack((M,-M))
    b=np.r_[np.ones(5),-np.ones(5)]
    kw={'A_eq':[np.r_[M[0],0.]],'b_eq':[1.]}if anchor else {}
    sol=linprog(np.r_[np.zeros(n),1.],A_ub=np.column_stack((a,-np.ones(10))),b_ub=b,
          bounds=[bounds]*n+[(0,None)],method='highs',**kw)
    if sol.status==2:
        assert anchor and (bounds[0]*M[0].sum()>1 or (bounds[1] is not None and bounds[1]*M[0].sum()<1))
        return None
    assert sol.success,sol.message
    x=sol.x[:-1]
    assert abs(err(M@x)-sol.fun)<1e-8 and (not anchor or abs(M[0]@x-1)<1e-8)
    return x
def summary(q):
    return dict(max_abs_pct=err(q)*100,worst=labels[np.argmax(abs(q-1))],
            **{lab+'_error_pct':float(100*(v-1))for lab,v in zip(labels,q)})
def detail(r,kind,cap,scale):
    q=scale*r
    return dict(rule=kind,limit=cap,scale=float(scale),in_legacy_range=bool(.5<=scale<=5),**summary(q))
def dotree(code):
    return np.array([[raw[t,ev]for ev in events]for t in per(code)])/target(code)[:,None]
result=[];groups=[];check=[];tab=[];brief=[]
for title,code in zip(titles,models):
    A=dotree(code)
    alpha,tg=params(code)
    for j,ev in enumerate(events):
        rat=A[:,j]
        lo,hi=min(rat),max(rat)
        bf=float(base['I7D' if code=='I6D' else code,ev]['raw_scale_BF8'])*(.12/.23 if code=='I6D' else 1.)
        anchor=1./rat[0]
        best=2./(lo+hi)
        assert abs(err(best*rat)-(hi-lo)/(hi+lo))<1.e-10
        for k,z,t in zip(labels,rat,per(code)):
            check.append(dict(scenario=code,eq=ev,point=k,period_s=t,target_ms2=tar(t,code),
               unscaled_RotD50_ms2=raw[t,ev],ratio_per_unit_scale=z))
        opts=[detail(rat,'BF8_T1','positive',bf),detail(rat,'R4_T1','positive',anchor)]
        for tag,lim,k in [('positive',(0.,None),best),('legacy',(.5,5.),float(np.clip(best,.5,5.)))]:
            test=LP(rat[:,None],lim)
            assert abs(test[0]-k)<1e-8
            opts.append(detail(rat,'minimax',tag,k))
        for q in opts:
            result.append(dict(scenario=code,eq=ev,**q))
    # Secondary check. Equal-weight average of the same seven records, different multiplier per record.
    for anchor in (False,True):
        for tag,lim in [('nonnegative_relaxation',(0.,None)),('legacy',(.5,5.))]:
            M=A/len(events)
            vals=LP(M,lim,anchor)
            y=dict(scenario=code,require_R4_T1=anchor,limit=tag,feasible=vals is not None,T1_min=float(lim[0]*sum(M[0])),T1_max=float(lim[1]*sum(M[0])) if lim[1] else '')
            if vals is not None:
                y.update(summary(M@vals));y.update({ev:float(k)for ev,k in zip(events,vals)})
            groups.append(y)
    R=[q for q in result if q['scenario']==code]
    anch=[q for q in R if q['rule']=='R4_T1' and q['in_legacy_range']]
    one=min(anch,key=lambda q:q['max_abs_pct'])
    mm=[min([q for q in R if q['rule']=='minimax' and q['limit']==lm],key=lambda q:q['max_abs_pct'])for lm in ['positive','legacy']]
    free,capped=mm
    grp=next(q for q in groups if q['scenario']==code and not q['require_R4_T1']and q['limit']=='legacy')
    fixed=next(q for q in groups if q['scenario']==code and q['require_R4_T1']and q['limit']=='legacy')
    tab.append(dict(scenario=code,alpha=alpha,Tg_s=tg,R4_T1_available=len(anch),R4_T1_best=one['eq'],R4_T1_err=one['max_abs_pct'],
                  unconstrained_best=free['eq'],unconstrained_err=free['max_abs_pct'],bounded_best=capped['eq'],bounded_scale=capped['scale'],
                  bounded_err=capped['max_abs_pct'],group_err=grp['max_abs_pct'],group_anchor_err=fixed.get('max_abs_pct','infeasible')))
    print(tab[-1])
save('single_record.csv',result)
save('control_values.csv',check)
save('group.csv',groups)
save('summary.csv',tab)
(O/'audit.json').write_text(json.dumps(dict(source_sha256=sha,python=sys.version.split()[0],numpy=np.__version__,scipy=scipy.__version__,
    ref_BF8_s=source['ref_t1_s'],R4_periods_s=T.tolist(),cross_checked_values=len(residual),max_abs_RotD50_difference_ms2=max(residual),
    n_control_rows=len(check),single_LP_cross_checks=70,group_LPs=len(groups)),ensure_ascii=False,indent=2)+'\n','utf8')
