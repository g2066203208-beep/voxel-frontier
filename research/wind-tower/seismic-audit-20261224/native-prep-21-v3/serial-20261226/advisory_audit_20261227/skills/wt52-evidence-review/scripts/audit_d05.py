"""Audit the archived D05 diagnostic tables. Read-only, Python 3 stdlib, no solver."""
from pathlib import Path
from itertools import product
from math import acos,degrees,hypot,isclose,isfinite
import argparse,csv,json
tags={'E':'E_D05','W':'W_114','WE':'WE_114_D05'}
sites={'RNA','R46_33_L','R46_33_U','R46_36_U'}
metrics={s+'_'+t for s in sites for t in ('U','Aabs')}
others=set('rings72_U rings72_Aabs base_dF base_dM PT_max PT_max_abs_delta PT_sum_max PT_sum_delta_abs plate_inner_VM plate_inner_dVMtensor plate_outer_VM plate_outer_dVMtensor C31_abs_S22 C31_tension C31_compression S01_abs_S22 S01_VM'.split())
def require(ok,msg):
    if not ok:raise ValueError(msg)
def close(a,b,eps=1e-6):
    require(isfinite(a) and isfinite(b) and isclose(a,b,rel_tol=eps,abs_tol=eps),f'{a} != {b}')
def rows(p,file,cols,keys):
    d={}
    with (p/(file+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            k=tuple(row[i] for i in cols)
            require(k not in d, f'duplicate {k}')
            d[k]=row
    require(set(keys)==set(d),f'{file} missing/extra {set(keys)^set(d)}')
    return d
def checkgrid(t,step):
    i=round(t*200)
    close(i*.005,t)
    require(0<=i<21000 and (i%step==0 or i==20999),f'bad sample {t}')
def audit(p):
    comp=rows(p,'compare90',['step','metric'],set(product(tags.values(),metrics|others)))
    sample=rows(p,'sample90',['step','metric'],set(product(tags.values(),metrics)))
    vec=rows(p,'paired_vectors',['site','controlled_by','grid_ms'],set(product(sites,tags,['5','250'])))
    for k,r in comp.items():
        a,b=map(float,[r['peak30'],r['peak90']])
        close(100*(b/a-1),float(r['pct_90_over_30']))
        close(float(r['t0_eq_s']),0)
        close(float(r['end_eq_s']),104.995)
        require(int(r['locations'])>0 and isfinite(float(r['relative_L2'])),str(k))
        for col in ('t30_eq_s','t90_eq_s'):checkgrid(float(r[col]),1)
    for k,r in sample.items():
        require(int(r['n_fine'])==21000 and r['unit']==comp[k]['unit'],str(k))
        a,b=float(r['peak_5ms']),float(r['peak_250ms_plus_end'])
        require(a>=b>0,str(k))
        close(float(r['miss_pct']),100*(1-b/a))
        # RNA uses the full history. Rings in the order test use the common sparse grid.
        close(a if k[1].startswith('RNA_') else b,float(comp[k]['peak90']),1e-5)
        for step,col in [(1,'t5_eq_s'),(50,'t250_eq_s')]:checkgrid(float(r[col]),step)
    maxres=0
    for (s,tag,ms),r in vec.items():
        t=float(r['since_eq_s']);checkgrid(t,int(ms)//5)
        close(float(r['global_s'])-t,30)
        u=sample[(tags[tag],s+'_Aabs')]
        close(t,float(u['t'+ms+'_eq_s']))
        close(float(r[tag+'_abs']),float(u['peak_5ms' if ms=='5' else 'peak_250ms_plus_end']))
        def v(k):return [float(r[k+'_'+c]) for c in 'XZ']
        for k in tags:close(hypot(*v(k)),float(r[k+'_abs']))
        e,w,y=map(v,tags)
        res=hypot(*(a+b-c for a,b,c in zip(e,w,y)))
        maxres=max(res,maxres)
        close(res,0,2e-6)
        dot=sum(a*b for a,b in zip(e,w))
        close(float(r['cross_term']),2*dot)
        close(float(r['theta_deg']),degrees(acos(max(-1,min(1,dot/(hypot(*e)*hypot(*w)))))),1e-5)
    key='R46_33_U_Aabs'
    controls=[max(tags,key=lambda k:float(sample[(tags[k],key)][col])) for col in ('peak_250ms_plus_end','peak_5ms')]
    return dict(mode_rows=len(comp),sampling_rows=len(sample),paired_vectors=len(vec),max_vector_residual_mps2=maxres,controls_250ms_then_5ms=controls)
if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('source',type=Path,help='Folder containing the original diagnostic CSV files')
    print(json.dumps(audit(arg.parse_args().source),indent=2))
