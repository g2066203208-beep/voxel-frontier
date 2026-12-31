"""Independent reconstruction of both direct comparison tables.
python direct_verify.py <WT52-root> source_v32 supplement replay_full external_checks
Uses .005, .05, .25 s series, with independently checked lengths and time axes.
No solver call. Source archives are opened read-only. Run without python -O.
"""
import numpy as np
import pandas as pd
import io,zipfile,json,sys,hashlib
from pathlib import Path as P
base,src,supp,run,out=map(P,sys.argv[1:6])
out.mkdir(exist_ok=True,parents=True)
d0=base/'Release7_20261229/evidence'
eq=base/'I8R/NEW21_pilot_20261226/NEW21_I8R_R05_A100/NEW21_I8R_R05_A100_pilot.zip'
p=src/'inputs'
motion=np.load(supp/'response_005.npz')
m=pd.read_csv(p/'monitors48.csv')
mom=np.load(p/'moments.npz')
samp=pd.read_csv(run/'sampling.csv')
col=['S11','S22','S33','S12','S13','S23']
groups=motion['inside']
assert np.array_equal(groups,(m.r_m<2.35).to_numpy()) and len(m)==48
assert len(set(m.full_ip))==len(m)
hashes={}
def srcfile(z):
    if z not in hashes:
        with z.open('rb') as f:
            hashes[z]=hashlib.file_digest(f,'sha256').hexdigest()
    return zipfile.ZipFile(z,'r')
def get(z,n):
    with srcfile(z) as f:
        return pd.read_csv(f.open(n))
def npz(z,n):
    with srcfile(z) as f:
        return np.load(io.BytesIO(f.read(n)))
def mx(x):
    return np.max(np.abs(x))
def check_time(v,t0,step,n):
    assert len(v)==n
    err=mx(np.asarray(v)-(t0+step*np.arange(n)))
    assert err<2.0e-5,(err,n)
def vm(s):
    x,y,z,a,b,c=np.moveaxis(s,-1,0)
    return np.sqrt(((x-y)**2+(x-z)**2+(y-z)**2)*.5+3*(a*a+b*b+c*c))
checks=[];peaks=[];diagnostics=[]
def check(metric,r,z):
    assert r.shape==z.shape and np.all(np.isfinite(r)) and np.all(np.isfinite(z))
    err=mx(r-z)
    checks.append(dict(case=case,metric=metric,entries=r.size,absolute_error_max=err,
                       relative_to_max_pct=100*err/mx(r),reference_absmax=mx(r),sign_flipped_max=mx(r+z)))
def scalar(path0,name,offset,step,n,cols,filt=None):
    df=get(path0,'verified/'+name+'.csv')
    if filt is not None:
        df=df[filt(df)]
    L=round(offset/step)
    df=df.iloc[L:L+n]
    check_time(df.t_s,offset,step,n)
    return df[cols].to_numpy(dtype=float)
def rna(z,t0):
    return scalar(z,'RNA_reference',t0,.005,30000,
     ['U1_rel_m','U3_rel_m','A1_rel','A3_rel','ground_AX','ground_AZ','A1_abs','A3_abs'])
def quarter(z,t0):
    u=scalar(z,'ring_history',t0,.25,600,['U1_rel_m','U3_rel_m'],lambda x:(x.ring=='R46_36_U')&(x.height_m==158))
    mb=scalar(z,'base_reactions',t0,.25,600,['delta_Mx_Nm','delta_Mz_Nm'],lambda x:x.support_group=='ALL')
    return u,mb
def miss(v,z):
    return 100*(v-z)/v
def grab(y):
    return float(max(y)),float(on+.05*np.argmax(y))
e_rna=rna(eq,0);e_u,e_m=quarter(eq,0)
ground=get(eq,'base_motion.csv')
check_time(ground.t_s,0,.005,30000)
command=ground[['A_X_mps2','A_Z_mps2']].to_numpy()
for case,wind,on in [('W01','W50S01P',50),('W06','W50S06P',30)]:
    w=base/'W98'/('U50_1EWM50_S'+case[1:]+'_YP8_A100.zip')
    a=d0/(case+'_peaks.zip');h=d0/(case+'_structure.zip')
    t=npz(a,'tower.npz')
    raw=npz(h,'history.npz')
    with srcfile(h) as f:
        locations=json.loads(f.read('meta.json'))['history']
    # Use integration-point identities, not accidental archive ordering.
    ident={(v[1],v[2]):k for k,v in locations.items() if k.startswith('r3_') and v[2] in col}
    assert len(ident)==48*6
    ss=slice(on*20,on*20+3000)
    q=slice(on*20,on*20+3000,5)
    check_time(t['time_s'][ss],on,.05,3000)
    check_time(t['t_RNA'][on*200:],on,.005,30000)
    assert t['ring_h'][-1]==158.
    x=np.empty((3000,48,6))
    for j,name in enumerate(m.full_ip):
        for k,key in enumerate(col):
            seq=raw[ident[name,key]][ss]
            check_time(seq[:,0],on,.05,3000)
            x[:,j,k]=seq[:,1]
    x/=1.e6
    ix=((m.element-1)*8+m.ip-1).to_numpy()
    g=npz(h,'preload.npz')['Gravity_S_b035'][ix].astype(float)/1.e6
    delta=20*(on-30)
    # R05 times are aligned after wind start. Rotation by 180 degrees reverses both components.
    # The comparison table used earthquake increments from convolution; retain the alternative direct source too.
    wind_mp=motion[wind][delta:delta+3000].astype(float)/1.e6
    alt=wind_mp-motion['R05'].astype(float)/1.e6
    est=wind_mp-np.load(supp/'R05_pulse_MPa.npy')
    v=vm(g+x);vg=vm(motion['g']+est)
    check('G_MPa',g,motion['g'])
    check('increment_MPa',x,est)
    check('total_VM_MPa',v,vg)
    u_w,m_w=quarter(w,on)
    check('U158_m',t['ring'][q,-1,:][:,[0,2]],u_w-e_u)
    check('Mbase_MNm',t['support_force_moment_increment'][q][:,[3,5]]/1.e6,(m_w-e_m)/1.e6)
    w_rna=rna(w,on)
    def native3(key):
        return np.stack([t[key+c] for c in ('1','3')],axis=1)[on*200:]
    assert mx(w_rna[:,4:6])==0
    check('U160_m',native3('U'),w_rna[:,:2]-e_rna[:,:2])
    ar=native3('A')
    check('A160_abs_source_mps2',e_rna[:,6:],e_rna[:,2:4]+command)
    check('A160_rel_mps2',ar,w_rna[:,2:4]-e_rna[:,2:4])
    check('A160_abs_pilot_mps2',ar-e_rna[:,4:6],w_rna[:,6:]-e_rna[:,6:])
    check('A160_mps2',ar-e_rna[:,4:6],w_rna[:,2:4]-e_rna[:,2:4]-command)
    # Recompute the moment clock from the two signed horizontal components.
    m0=(on-30)*4
    M=mom[wind][m0:m0+600,1]-mom['R05'][:,1]
    fl=int(np.linalg.norm(M,axis=1).argmax())
    key=wind+'_R05_180_'+str(on)
    selection=samp[samp.case==key].set_index('method')
    series=get(a,'per_frame.csv').iloc[ss]
    check_time(series.t_s,on,.05,3000)
    for field in ('inner','outer','S01','C31','compression','strand'):
        y=series[field+'_total_MPa'].to_numpy() * (-1 if field=='compression' else 1)
        full,tm=grab(y)
        df=dict(case=case,metric=field,n_steps=len(y),full_peak=full,full_time=tm,quarter_peak=max(y[::5]),
                moment_eq_time=on+.25*fl,at_fl_eq=y[5*fl],miss_at_fl=miss(full,y[5*fl]))
        for method in ('min1','exact','grid9','grid3'):
            idx=np.array(list(map(int,selection.loc[method,'frames'].split())))
            assert len(idx)==selection.loc[method,'n_pick'] and idx.min()>=0 and idx.max()<600
            best=max(y[5*idx])
            df['peak_'+method]=best
            df['loss_'+method]=miss(full,best)
        if field in ('inner','outer'):
            reg=groups if field=='inner' else ~groups
            mon=v[:,reg].max(1)
            ref,ts=grab(mon)
            rebuilt,tr=grab(vg[:,reg].max(1))
            df.update(heart_monitor=ref,monitor_time=ts,reconstructed_monitor=rebuilt,
                      reconstructed_time=tr,monitor_miss=miss(full,ref),quarter_monitor=max(mon[::5]),
                      full_above_mon=int(sum(y+1.e-6>=mon)))
            diagnostics.append(dict(case=case,metric=field,records=len(y),max_mon_minus_full_MPa=max(mon-y),
                                    full_at_monitor_peak=y[mon.argmax()],time_offset_s=tm-ts,
                                    raw_eq_increment_difference_MPa=mx(x-alt),convolved_eq_increment_difference_MPa=mx(x-est),
                                    raw_eq_total_VM_difference_MPa=mx(v-vm(motion['g']+alt)),
                                    convolved_eq_total_VM_difference_MPa=mx(v-vg),
                                    max_ground_mismatch_mps2=mx(e_rna[:,4:6]-command)))
        peaks.append(df)
pd.DataFrame([dict(file=z.name,sha256=h) for z,h in hashes.items()]).to_csv('direct_sources.csv',index=False)
pd.DataFrame(diagnostics).to_csv('direct_diagnostics.csv',index=False)
audit=[]
for title,values in [('direct_check',checks),('direct_peaks',peaks)]:
    id=['case','metric']
    new=pd.DataFrame(values)
    new.to_csv(out/(title+'.csv'),index=False)
    rec=pd.read_csv(src/'results'/(title+'.csv'))
    assert list(rec.columns)==list(new.columns)
    new=new.set_index(id,verify_integrity=True).sort_index()
    rec=rec.set_index(id,verify_integrity=True).sort_index()
    assert new.index.equals(rec.index) and new.isna().equals(rec.isna())
    for k in rec.columns:
        delta=(rec[k]-new[k]).abs()
        ok=delta.max()<=1.e-8
        audit.append(dict(table=title,field=k,n=int(delta.count()),maximum_absolute_difference=delta.max(),tolerance=1.e-8,passed=ok))
        if not ok:
            key=delta.idxmax()
            print(title,k,key,rec.loc[key,k],new.loc[key,k],delta.max())
pd.DataFrame(audit).to_csv('direct_receipt.csv',index=False)
assert all(v['passed'] for v in audit)
print('Direct tables verified. Numerical cells:',sum(v['n'] for v in audit),'max difference',max(v['maximum_absolute_difference'] for v in audit))
