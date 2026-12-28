"""Same integration point, time and direction. Diagnostics, not a strength check.
Read only after compare_light.py. No Abaqus call. --probe checks available old data."""
import csv, sys, io, re, math
from pathlib import Path
import numpy as np
base=Path(__file__).resolve().parent
assert __debug__ and base.drive.upper()=='D:'
target=base/'summary'
ref=base.parents[1]/'stage1_synthesis_20261226/C48'
pt=base.parents[1]/'stage2_identification_20261226'
def read(f):
    with f.open('r',encoding='utf-8-sig',newline='') as inp:return list(csv.DictReader(inp))
def out(name,rr):
    if '--probe' in sys.argv:return
    with (target/name).open('x',encoding='utf-8-sig',newline='') as f:
        a=csv.DictWriter(f,fieldnames=list(rr[0]));a.writeheader();a.writerows(rr)
def check(a,b,tol=1.e-7):assert abs(a-b)<tol,(a,b)
def tensor(a):
    x,y,z,u,v,w=np.array(a,dtype=np.float64)*1.e-6
    return np.array([[x,u,v],[u,y,w],[v,w,z]])
def dev(m):return m-np.eye(3)*np.trace(m)/3.
def stress(m,mode):
    if mode=='vm':return math.sqrt(1.5)*np.linalg.norm(dev(m))
    return np.linalg.eigvalsh(m)[-1 if mode=='max' else 0]
def tangent(m,mode):
    if mode=='vm':return 1.5*dev(m)/stress(m,mode)
    v,w=np.linalg.eigh(m)
    assert min(np.diff(v))>1.e-5
    n=w[:,-1 if mode=='max' else 0]
    return np.outer(n,n)
fl='FLANGE_SOLID'
metrics={
 'S01_VM_MPa':('SSEG_01','vm'),
 'C31_tension_MPa':('CSEG_31','max'),
 'C31_compression_MPa':('CSEG_31','min'),
 'inner_sample_total_VM_MPa':(fl,'vm'),
 'outer_sample_total_VM_MPa':(fl,'vm')}
cases={'P100':ref,'P99':pt/'P99','P101':pt/'P101'}
pairs={'PT':('P99','P101')}
for k in ('ES01','EC31'):
    if '--probe' in sys.argv and not (base/(k+'_101')/'out/readback.json').exists():continue
    pairs[k]=(k+'_99',k+'_101')
    for j in pairs[k]:cases[j]=base/j/'out'
if '--probe' in sys.argv:
    import compare_light as c
    h,q,p=c.base_arrays()
    t,f,ii=c.light_metrics('P100',h,q,p)
    tables={('P100',k):v for k,v in t.items()}
    for job,folder in list(cases.items())[1:]:
        h,q=c.load(folder/'initial.npz'),c.load(folder/'local.npz')
        t,f,ii0=c.light_metrics(job,h,q,c.Plate(h),ii)
        tables.update({(job,k):v for k,v in t.items()})
else:
    tables={(r['job'],r['metric']):r for r in read(target/'peaks.csv')}
    assert len(cases)==7
def extract(folder,part,loc,tm):
    a,b=[int(x)-1 for x in loc.split('/IP')]
    with np.load(folder/'initial.npz',allow_pickle=False) as h:
        pre=tensor(h['PT_BALANCE_'+part][a,b])
        gravity=tensor(h['Gravity_'+part][a,b])
        if part==fl:
            hit=[i for i,x in enumerate(h['names']) if str(x).endswith('.%d Int Point %d'%(a+1,b+1))]
            assert len(hit)==1
            i=round(tm/.05);check(tm,min(i*.05,134.995))
            dyn=tensor(h['hist'][hit[0],i])
    if part!=fl:
        i=round(tm/.25);check(tm,min(i*.25,134.995))
        if folder==ref:dyn=tensor(np.load(folder/(part+'_dS.npy'),mmap_mode='r')[i,a,b])
        else:
            with np.load(folder/'local.npz',allow_pickle=False) as q:dyn=tensor(q[part+'_dS'][i,a,b])
    return np.stack([pre,gravity-pre,dyn])
records=[]; attribution=[]
for metric,(part,mode) in metrics.items():
    lookup=tables['P100',metric]
    t=float(lookup['t_s']);p=lookup['point']
    base_y=float(lookup['value'])
    states=extract(ref,part,p,t)
    g=tangent(states.sum(0),mode)
    check((g*states.sum(0)).sum(),base_y)
    results={}
    for job,folder in cases.items():
        a=states if job=='P100' else extract(folder,part,p,t)
        fixed=stress(a.sum(0),mode)
        peaks=tables[job,metric]
        check(fixed,float(peaks['at_reference']))
        peak=float(peaks['value'])
        mp=(a*g).sum(axis=(1,2))
        residual=fixed-mp.sum()
        shift=peak-fixed
        sign=-1 if mode=='min' else 1
        assert sign*residual>-1.e-7 and sign*shift>-1.e-7
        vec=np.r_[mp,residual,shift]
        check(vec.sum(),peak)
        results[job]=vec
        records.append(dict(metric=metric,job=job,reference_t_s=t,reference_IP=p,preload_MPa=mp[0],
             gravity_change_MPa=mp[1],dynamic_MPa=mp[2],direction_residual_MPa=residual,
             location_time_residual_MPa=shift,reference_eval_MPa=fixed,envelope_MPa=peak))
    for code,(l,r) in pairs.items():
        s=(results[r]-results[l])/(.02*base_y)
        total=(float(tables[r,metric]['value'])-float(tables[l,metric]['value']))/(.02*base_y)
        check(sum(s),total,1.e-9)
        if '--probe' not in sys.argv:
            u,=[x for x in read(target/'sensitivity.csv')if x['metric']==metric and x['variable']==code]
            check(total,float(u['S_center']))
            check(sum(s[:4]),float(u['S_fixed']))
        attribution.append(dict(metric=metric,variable=code,S_pt_balance=s[0],S_gravity_change=s[1],
              S_dynamic=s[2],S_direction_residual=s[3],S_peak_switch=s[4],S_envelope=total))
        print(metric,code,' '.join('%.6g'%x for x in list(s)+[total]))
out('components.csv',records)
out('contributions.csv',attribution)
