"""Read only saved A100 numerical response frames. No solver or ODB calls.
Usage: python -B frame_inputs.py --source <root above operating_20261226> --wind <W98/screen>
Explicitly compare to earlier, independent event ledgers before scoring proxies.
"""
from pathlib import Path as P
import re, argparse, os, hashlib, json, sys
import numpy as np, pandas as pd
base=P(__file__).resolve().parent
a=argparse.ArgumentParser()
a.add_argument('--source',type=P,default=base.parent)
a.add_argument('--wind',type=P,default=P('D:/WT52/W98/screen'))
a.add_argument('--out',type=P,default=base/'selection')
o=a.parse_args(); out=o.out;out.mkdir(exist_ok=True,parents=True)
s=o.source/'stage1_synthesis_20261226'
oper=o.source/'operating_20261226'
hashes=[]; audit=[]; total=[];all_data=[]
def read(p,ref,cols=None):
    with p.open('rb') as h: sha=hashlib.file_digest(h,'sha256').hexdigest()
    hashes.append((ref,p.name,p.stat().st_size,sha))
    return pd.read_csv(p,usecols=cols)
def save(d,name):
    d.to_csv(out/(name+'.csv'),float_format='%.12g',index=False,encoding='utf-8-sig')
wind_ev=read(s/'wind_events.csv','wind').pivot(index='case',columns='metric',values='value')
i8_ev=read(s/'eq_native7.csv','I8R')
op_ev=read(oper/'native_frames.csv','operating')
def check(key,x,y,col,code,rtol=1.e-6):
    x,y=np.asarray(x),np.asarray(y)
    err=np.abs(x-y).max()
    audit.append([key,col,code,x.size,float(err),float(rtol)])
    if not np.allclose(x,y,rtol=rtol,atol=5e-6): raise AssertionError([key,col,code,err,x.max(),y.max()])
def loadone(path,key,grp,block,yaw):
    def fetch(fn,cols):
        return read(path/(fn+'.csv'),key,['frame','t_s']+cols.split())
    rr=fetch('ring_history','ring height_m U1_rel_m U3_rel_m theta_X_rad theta_Z_rad fit_RMS_m')
    def ring(which,h):
        z=rr[rr.ring==which].reset_index(drop=True)
        assert np.allclose(z.height_m,h,atol=1e-5) and len(z)>100
        return z
    u=ring('R46_36_U',158)
    n=len(u); time=u.t_s.to_numpy(); ix=np.arange(n)
    assert np.array_equal(ix,u.frame) and np.isfinite(time).all() and time[0]==0
    def align(z):
        assert len(z)==n and np.array_equal(z.frame,ix) and np.allclose(z.t_s,time,atol=1e-7,rtol=0), (key,len(z),n)
        return z.reset_index(drop=True)
    lo=align(ring('R46_31_L',109.2));hi=align(ring('R46_33_U',123.5))
    z=fetch('base_reactions','support_group delta_Mx_Nm delta_Mz_Nm')
    b=align(z[z.support_group.astype(str)=='ALL'])
    z=fetch('section_resultants','cut part height_m delta_Mx_Nm delta_Mz_Nm')
    m=align(z[z.cut=='CUT125'])
    assert np.allclose(m.height_m,112.05) and set(m.part)=={'FLANGE_SOLID'}
    q=fetch('region_stress_frames','region VM_max_MPa S1_max_MPa S3_min_MPa')
    c=align(q[q.region=='CSEG_31']); steel=align(q[q.region=='SSEG_01']); f=align(q[q.region=='FLANGE_SOLID'])
    pt=align(fetch('PT_stress_frames','max_total_MPa'))
    v=pd.DataFrame(dict(case=key,group=grp,block=block,yaw=yaw,frame=ix,t=np.round(time,4),
        U=np.hypot(u.U1_rel_m,u.U3_rel_m),B=np.hypot(b.delta_Mx_Nm,b.delta_Mz_Nm)*1e-6,M=np.hypot(m.delta_Mx_Nm,m.delta_Mz_Nm)*1e-6,
        K=np.hypot(hi.theta_X_rad-lo.theta_X_rad,hi.theta_Z_rad-lo.theta_Z_rad)/14.3,
        S=steel.VM_max_MPa,C=np.clip(c.S1_max_MPa,0,None),F=f.VM_max_MPa,D=np.clip(-c.S3_min_MPa,0,None),P=pt.max_total_MPa))
    assert np.isfinite(v.select_dtypes('number')).all().all() and np.all(np.diff(v.t)>0)
    assert (np.max(abs(np.diff(v.t)[:-1]-.25))<=.0051 and .00001<=float(np.diff(v.t)[-1])<=.26),(key,np.unique(np.round(np.diff(v.t),4)))
    if grp.startswith('W'):
        assert n==2401 and np.isclose(time[-1],599.95)
        for k,h in zip('UBMSCDP','U158_m base_dM_MNm FL_dM_MNm S01_VM_MPa C31_S1_MPa C31_S3_MPa PTmax_MPa'.split()):
            check(key,v[k].max(),abs(wind_ev.loc[key,h]),k,'wind')
        check(key,v.F.max(),wind_ev.loc[key,['inner_VM_MPa','outer_VM_MPa']].max(),'F','wind')
    elif grp=='EQ':
        e=i8_ev.pivot(index='record',columns='metric',values='value').loc[key]
        for k,h in zip('UBMSCDP','top158_U_m base_dM_MNm flange_dM_MNm S01_VM_MPa C31_S1_MPa C31_S3_MPa PTmax_MPa'.split()):
            check(key,v[k].max(),abs(e[h]),k,'eq')
        check(key,v.F.max(),max(e.in_VM_MPa,e.out_VM_MPa),'F','eq')
    elif grp=='OP':
        if key=='E':v['t']+=30
        v=v[v.t>=30].copy()
        e=op_ev[op_ev.step==key]
        assert len(e)==len(v)==421
        for k,h in zip(['t']+list('UBMSCDP'),'global_s T158_U Base_dM FL_dM S01_VM C31_P1 C31_P3 PTmax'.split()):
            check(key,v[k],np.abs(e[h]),k,'op')
        check(key,v.F,np.maximum(e.in_VM,e.out_VM),'F','op')
    assert (v[list('UBMKSCDPF')].max()>0).all()
    total.append([key,grp,block,len(v),v.t.min(),v.t.max(),lo.fit_RMS_m.max(),hi.fit_RMS_m.max()])
    all_data.append(v)
    print(key,len(v),'aligned',flush=True)
for key,p in [('W','W_114'),('E','E_D05'),('WE','WE_114_D05')]:
    loadone(oper/p,key,'OP',key,'NA')
for j in range(1,8):
    k='R%02d'%j;loadone(o.source/('NEW21_I8R_'+k+'_A100')/'verified',k,'EQ',k,'NA')
for p in sorted(o.wind.glob('U[45]0_*_A100')):
    g=re.fullmatch(r'U(40|50)_1EWM(?:1|50)_S(\d\d)_Y([MP])(\d+)_A100',p.name)
    if not g:continue
    speed,seed,sign,yaw=g.groups()
    loadone(p/'verified',p.name,'W'+speed,speed+'S'+seed,{'P':1,'M':-1}[sign]*int(yaw))
r=pd.concat(all_data,ignore_index=True)
assert r.groupby('group').case.nunique().to_dict()=={'W40':3,'W50':12,'OP':3,'EQ':7}
assert r[r.group=='W50'].groupby('block').case.nunique().eq(2).all()
assert r[r.group=='EQ'].shape[0]==3834
save(pd.DataFrame(hashes,columns=['case','source','bytes','sha256']),'input_hashes')
save(pd.DataFrame(audit,columns=['case','indicator','reference','n','max_abs_difference','rtol']),'reference_checks')
save(pd.DataFrame(total,columns=['case','group','block','n','start','end','max_C31L_ring_fit_RMS_m','max_S01U_ring_fit_RMS_m']),'cases')
save(r,'saved_frames')
print('PASS',len(total),len(r),len(audit),len(hashes))