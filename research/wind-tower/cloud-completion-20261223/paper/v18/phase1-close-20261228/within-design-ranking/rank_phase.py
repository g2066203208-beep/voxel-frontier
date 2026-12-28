"""Run python -B rank_phase.py [--collect] with numpy. Default reads only evidence.zip."""
import csv, io, zipfile, sys, hashlib, itertools, math
from pathlib import Path
from collections import defaultdict
import numpy as np

root=Path(__file__).resolve().parent
collect='--collect' in sys.argv
out=root/'sen' if collect else root/'replay'
out.mkdir(exist_ok=True)
def table(rows):
    s=io.StringIO()
    w=csv.DictWriter(s,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader();w.writerows(rows)
    return s.getvalue().encode('utf-8-sig')
data=defaultdict(dict)
def put(g,m,keys,v,dt=''):
    k=(g,m,tuple(keys),dt)
    t=tuple(keys.values())
    assert t not in data[k], (g,m,t)
    data[k][t]=float(v)
if collect:
    files=[]
    def read(f):
        b=(root/f).read_bytes()
        files.append(dict(path=f,sha256=hashlib.sha256(b).hexdigest()))
        return list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'))))
    ref='../../paper_v18_20261227/'
    stage='../../stage1_20261226/'
    for r in read(ref+'inflow36_rows.csv'):
        for m in 'U_peak_m A_peak_mps2 M_peak_MNm M_mean_vector_MNm M_fluct_rms_MNm M_rms_MNm F_peak_MN thrust_peak_MN thrust_mean_MN'.split():
            put('OpenFAST',m,{k:r[k] for k in ['speed_mps','wind_type','seed']},r[m],'0.05')
    for r in read('ctrl6/events.csv'):
        u=r['speed']
        if r['family']=='wind25_fine' or (r['family']=='wind_common' and u in ('40','50')):
            f='wind_class' if u=='25' else 'yaw_deg'
            put('W'+u,r['metric'],{f:r[f],'seed':r['seed']},r['value'],r['dt_s'])
    for r in read(stage+'levels_peaks.csv'):
        s=r['scenario']
        for m in 'U_m A_abs_mps2 inner_VM_MPa outer_VM_MPa S01_VM_MPa C31_S1_MPa C31_S3_MPa'.split():
            put('E'+s[-1],m,dict(intensity=s[1],record=r['record']),r[m])
    for f,ms in [('rna7','U A'),('local7','inner outer S01 C31S1 C31S3'),('wind_eq','U A')]:
        for r in read(stage+'angles_'+f+'.csv'):
            w=r.get('wind','')
            for m in ms.split():
                keys=dict(deg=r['deg'],record=r['eq'])
                if w: keys['wind']=w
                put(('Dir'+w[1:3]) if w else 'DirR',m,keys,r[m])
    for r in read('../hazard_metrics/audit1/operating.csv'):
        if r['metric']!='plate48_VM_MPa':
            put('Op_'+r['window'],r['metric'],dict(wind=r['wind'],record=r['record']),r['WE'],r['dt_s'])
    cuts=('C31_dM','S01_dM','FL_dM')
    for i,f in enumerate(['../hazard_metrics/aligned/aligned.csv','yaw40r1/matched_frames.csv','yaw40q1/moments.csv']):
        for r in read(f):
            if i==0 and r['speed']!='50' or i==1 and r['metric'] in cuts:continue
            yaw=r.get('yaw_deg') or ('-8' if '_YM8_' in r['wind'] else '8')
            assert ('_Y'+('M' if int(yaw)<0 else 'P')+str(abs(int(yaw)))+'_') in r['wind']
            put('Park40' if i else 'Park50',r['metric'],dict(seed=r['seed'],yaw_deg=yaw,record=r['record'],polarity_deg=r['deg'],onset_s=r['onset_s']),r['WE'],r.get('dt_s','0.25'))
    check1=read(ref+'inflow36_effect.csv')
    check2=read('ctrl6/seismic_operating_effects.csv')
    assets={'inputs.csv':table([dict(grid=g,metric=m,dt_s=dt,axes='|'.join(f),levels='|'.join(t),value=v) for (g,m,f,dt),a in data.items() for t,v in a.items()]),
            'source_sha256.csv':table(files),'benchmark1.csv':table(check1),'benchmark2.csv':table(check2)}
else:
    with zipfile.ZipFile(root/'evidence.zip') as z:
        assert z.testzip() is None
        def get(f):return list(csv.DictReader(io.StringIO(z.read(f+'.csv').decode('utf-8-sig'))))
        for r in get('inputs'):
            put(r['grid'],r['metric'],dict(zip(r['axes'].split('|'),r['levels'].split('|'))),r['value'],r['dt_s'])
        check1=get('benchmark1');check2=get('benchmark2')
shapes={'OpenFAST':(3,2,6),'W25':(2,6),'W40':(2,2),'W50':(2,6),'DirR':(24,7),'Dir40':(24,7,3),'Dir50':(24,7,12),
        'Op_full':(3,7),'Op_prefix':(3,7),'Park40':(2,2,7,2,3),'Park50':(6,2,7,2,3),**{'E'+c:(3,7) for c in 'FDR'}}
def effects(y):
    v=y.var()
    assert v>0 and np.isfinite(y).all()
    axes=range(y.ndim)
    main=np.array([y.mean(axis=tuple(j for j in axes if i!=j)).var() for i in axes])*100/v
    total=np.array([y.var(axis=i).mean() for i in axes])*100/v
    return main,total
def all_terms(y):
    vals={}
    a=range(y.ndim)
    for n in range(1,y.ndim+1):
        for s in itertools.combinations(a,n):
            v=y.mean(axis=tuple(i for i in a if i not in s)).var()/y.var()*100
            vals[s]=v-sum(x for t,x in vals.items() if set(t)<set(s))
    assert abs(sum(vals.values())-100)<1e-7 and min(vals.values())>-1e-7
    return vals

results=[]; terms=[]; tests=[];lookup={}
for (g,m,f,dt),a in sorted(data.items()):
    levels=[sorted(set(t)) for t in zip(*a)]
    assert tuple(map(len,levels))==shapes[g],(g,m,dt,levels)
    y=np.array([a[t] for t in itertools.product(*levels)]).reshape(shapes[g])
    assert np.all(y>0) or np.all(y<0),(g,m,y.min(),y.max())
    y=abs(y)
    main,total=effects(y); ss=all_terms(y)
    assert np.allclose(total,[sum(v for t,v in ss.items() if i in t) for i in range(len(f))],atol=1e-7,rtol=0)
    for t,v in ss.items():terms.append(dict(grid=g,metric=m,term='*'.join(f[i] for i in t),pct=v))
    ix=int(main.argmax()); h=max(ss,key=ss.get)
    stats=dict(grid=g,metric=m,dt_s=dt,n=y.size,main_first=f[ix],main_pct=main[ix],total_first=f[total.argmax()],total_pct=max(total),interactions_pct=100-main.sum(),largest_term='*'.join(f[i] for i in h),largest_term_pct=ss[h],log_first=f[effects(np.log(y))[0].argmax()])
    for i,k in enumerate(f):
        lookup[g,m,k]=main[i],total[i]
        if k in ['record','seed'] and y.shape[i]>2:
            wins=[]
            for j,name in enumerate(levels[i]):
                b,_=effects(np.delete(y,j,axis=i))
                wins.append(ix==b.argmax())
                tests.append(dict(grid=g,metric=m,axis=k,drop=name,first=f[b.argmax()],pct=max(b),original_winner_pct=b[ix]))
            stats[k+'_wins']=str(sum(wins))+'/'+str(len(wins))
    results.append({**dict(seed_wins='',record_wins=''),**stats})
errs=[]
for r in check1:
    k='OpenFAST',r['response'],r['factor']
    if k in lookup:errs.extend(abs(x-float(r[z])) for x,z in zip(lookup[k],['main_pct','total_pct']))
for r in check2:
    if r['drop']!='none' or r['metric']=='plate48_VM_MPa':continue
    for k,z in [('wind','first_pct'),('record','second_pct')]:
        errs.append(abs(lookup['Op_'+r['window'],r['metric'],k][0]-float(r[z])))
assert len(errs)>=40 and max(errs)<1e-4,(len(errs),max(errs))
summary=table(results)
if collect:
    assets.update({'terms.csv':table(terms),'deletion.csv':table(tests)})
    with zipfile.ZipFile(out/'evidence.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for n,b in assets.items():z.writestr(n,b)
else:
    with zipfile.ZipFile(root/'evidence.zip') as z:
        for n,b in [('terms.csv',table(terms)),('deletion.csv',table(tests)),('summary.csv',summary)]:
            saved=(root/n).read_bytes() if n=='summary.csv' else z.read(n)
            old=list(csv.DictReader(io.StringIO(saved.decode('utf-8-sig'))))
            new=list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'))))
            assert len(old)==len(new)
            for r,s in zip(old,new):
                for k in r:
                    if r[k]!=s[k]:assert abs(float(r[k])-float(s[k]))<1e-6
(out/'summary.csv').write_bytes(summary)
print(len(results),len(terms),len(tests),len(errs),max(errs),sum(len(x) for x in data.values()))
