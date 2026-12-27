"""Three reference speeds, two turbulence models and six matched seeds.
Decode the archived OpenFAST v3.5.3 output directly. Only file type 4 is supported.
Usage: python -B inflow36.py CASES [--witness /directory/with/fast_output_file.py]
Run in a fresh copy of the paper folder alongside the three historical CSVs.
"""
from pathlib import Path as P
import struct,hashlib,json,sys,argparse
import numpy as np,pandas as pd
from factor_effects import write,components,quantities
assert __debug__
ap=argparse.ArgumentParser()
ap.add_argument('cases',type=P)
ap.add_argument('--witness',type=P)
args=ap.parse_args()
ROOT=args.cases
def sha(b):return hashlib.sha256(b).hexdigest()
if args.witness:
    fn=(args.witness/'fast_output_file.py').resolve()
    assert sha(fn.read_bytes())=='96be618117fe5002aad68dc3edb7e987a5478432e29c1d314474aabe5a63232a'
    sys.path.insert(0,str(fn.parent))
    import fast_output_file as reader
    assert P(reader.__file__).resolve()==fn
sources={"historical_36_samples.csv":"29a3ab6a7824e4daa29a675e8eb489ebd1e9bbfc","openfast_36_resultants.csv":"9b7972cddb31f2cc8d2c18ad9623d543459d028a","openfast_36_tower_base_loads.csv":"d840845edf719165d6492a837b73658d1c795c51"}
def get(n):
    data=P(n).read_bytes()
    assert hashlib.sha1(('blob %d\0'%len(data)).encode()+data).hexdigest()==sources[n]
    return pd.read_csv(n).set_index('case',verify_integrity=True).sort_index()
hist,res,base=[get(n) for n in sources]
assert set(hist.index)==set(res.index)==set(base.index) and len(hist)==36
assert not hist.full_rna_and_tower_load.any()
dims=['speed_mps','wind_type','seed']
assert hist.groupby(dims).size().eq(1).all() and [hist[q].nunique()for q in dims]==[3,2,6]
def decode(buf):
    fmt,w,n,nt,t0,step=struct.unpack_from('<hhii2d',buf)
    assert (fmt,w,n,nt,t0,step)==(4,9,295,12001,100.,.05)
    scales,offsets=np.frombuffer(buf,dtype='<f4',offset=28,count=2*n).astype('f8').reshape(2,n)
    i=28+8*n;L,=struct.unpack_from('<i',buf,i);i+=4
    assert 0<L<3000 and b'v3.5.3' in buf[i:i+L]
    i+=L
    names,units=np.frombuffer(buf,dtype='S%d'%w,offset=i,count=(n+1)*2).astype('U').reshape(2,n+1)
    i+=2*w*(n+1)
    assert len(buf)-i==2*n*nt
    keys=[s.strip() for s in names]
    units=[s.strip()[1:-1] for s in units]
    assert keys[0]=='Time' and units[0]=='s'
    raw=np.frombuffer(buf,dtype='<i2',offset=i).reshape(nt,n)
    assert np.all(np.isfinite(offsets)) and np.all(np.isfinite(scales)) and np.all(scales!=0)
    decoded=(raw-offsets)/scales
    return keys,units,t0+step*np.arange(nt),decoded
def rms(x):return np.sqrt(np.mean(x*x))
def maxabs(x):return np.max(np.abs(x))
records=[];inspection=[]
for case,row in hist.iterrows():
    f=ROOT/case/'DTU_10MW_RWT.outb'
    b=f.read_bytes()
    k,u,t,arr=decode(b)
    cols={}
    def x(name,unit):
        assert k.count(name)==1 and u[k.index(name)]==unit
        j=k.index(name)-1
        cols[name]=arr[:,j]
        return arr[:,j]
    cross=None
    if args.witness:
        ref,refmeta=reader.load_binary_output(str(f))
        assert refmeta['attribute_names']==k and refmeta['attribute_units']==u and np.allclose(ref[:,0],t,atol=1e-10,rtol=0)
        cross=float(np.max(abs(ref[:,1:]-arr)))
        assert np.allclose(ref[:,1:],arr,atol=1e-8,rtol=2e-7)
    v=x('Wind1VelX','m/s');ft=x('RotThrust','kN')/1000
    rot=x('RotSpeed','rpm');pitch=x('BldPitch1','deg');ct=x('RtAeroCt','-');pwr=x('GenPwr','kW')/1e3
    ux=x('YawBrTDxp','m');uy=x('YawBrTDyp','m')
    ax=x('YawBrTAxp','m/s^2');ay=x('YawBrTAyp','m/s^2')
    fx=x('TwrBsFxt','kN')/1e3;fy=x('TwrBsFyt','kN')/1e3
    mx=x('TwrBsMxt','kN-m')/1e3;my=x('TwrBsMyt','kN-m')/1e3
    mz=x('TwrBsMzt','kN-m')/1e3
    U=np.hypot(ux,uy);A=np.hypot(ax,ay);V=np.hypot(fx,fy);M=np.hypot(mx,my)
    sm=np.sqrt(mx.var()+my.var());m0=np.hypot(mx.mean(),my.mean());em=abs(rms(M)**2-sm**2-m0**2)
    assert em<1e-9
    z=res.loc[case];y=base.loc[case]
    assert int(y.samples)==len(t)
    compare=[(z.H_force_max_kN,V.max()*1e3),(z.M_bend_max_kNm,M.max()*1e3),(z.M_bend_rms_kNm,rms(M)*1e3),(z.T_abs_max_kNm,maxabs(mz)*1e3),(row.rotor_thrust_abs_peak_kN,maxabs(ft)*1e3),(row.wind_mean_mps,v.mean()),(row.base_Mx_abs_peak_MNm,maxabs(mx)),(row.base_My_abs_peak_MNm,maxabs(my))]
    for chan in ['TwrBsFxt','TwrBsFyt','TwrBsFzt','TwrBsMxt','TwrBsMyt','TwrBsMzt']:
        vec=x(chan,'kN' if chan[5]=='F' else 'kN-m')
        compare.extend((y[chan+'_'+op],val)for op,val in zip(('min','max','rms'),(vec.min(),vec.max(),rms(vec))))
    worst=max(abs(ab-a)/max(1e-8,abs(a)) for a,ab in compare)
    assert worst<1e-7, (case,worst,max(compare,key=lambda z:abs(z[0]-z[1])/max(abs(z[0]),1e-8)))
    inspection.append(dict(case=case,sha256=sha(b),bytes=len(b),points=len(t),channels=len(k),t1=t[0],t2=t[-1],historical_metrics=len(compare),max_relative_error=worst,max_channel_difference=cross,identity_err=em))
    data=dict(case=case,speed_mps=row.speed_mps,wind_type=row.wind_type,seed=row.seed,wind_mean_mps=v.mean(),wind_std_mps=v.std(),pitch_deg=pitch.mean(),rpm=rot.mean(),power_MW=pwr.mean(),Ct=ct.mean(),thrust_mean_MN=ft.mean(),M_mean_vector_MNm=m0,M_fluct_rms_MNm=sm,M_rms_MNm=rms(M),M_fluct_share_pct=100*sm**2/rms(M)**2)
    for n,w in [('U_peak_m',U),('A_peak_mps2',A),('F_peak_MN',V),('thrust_peak_MN',abs(ft)),('M_peak_MNm',M),('T_peak_MNm',abs(mz))]:
        h=w.argmax()
        data[n]=w[h];data[n.split('_')[0]+'_time_s']=t[h]
    records.append(data)

df=pd.DataFrame(records).sort_values(dims)
assert df.loc[df.M_peak_MNm.idxmax(),'case']==df.loc[df.U_peak_m.idxmax(),'case']=='U09p343881_ETM_S06'
assert df.loc[df.M_rms_MNm.idxmax(),'case']=='U11p4_NTM_S02'
assert np.allclose([df.U_peak_m.max(),df.M_peak_MNm.max(),df.M_rms_MNm.max()],[2.187647,344.012746,202.935175],rtol=0,atol=0.000000501)
assert len(set(r['sha256'] for r in inspection))==36
write('inflow36_rows',df);write('inflow36_proof',inspection)
metrics=['U_peak_m','A_peak_mps2','F_peak_MN','thrust_peak_MN','thrust_mean_MN','M_peak_MNm','M_rms_MNm','M_mean_vector_MNm','M_fluct_rms_MNm','T_peak_MNm']
results=[];parts=[];paired=[];focus=[];means=[]
for (v,typ),block in df.groupby(dims[:2]):
    rec=dict(speed_mps=v,wind_type=typ,n=len(block))
    for n in metrics+['pitch_deg','rpm','power_MW','Ct','wind_mean_mps','wind_std_mps','M_fluct_share_pct']:
        rec[n]=block[n].mean();rec[n+'_sd']=block[n].std(ddof=1)
    means.append(rec)
for n in metrics:
    grid=df[n].to_numpy().reshape(3,2,6)
    assert np.isfinite(grid).all() and np.min(grid)>0
    assert sorted(df.wind_type.unique())==['ETM','NTM']
    vs,vq,e1,e2=components(grid)
    for u,v in vs.items():
        parts.append(dict(response=n,term='*'.join(dims[j]for j in u),share_pct=100*v/vq,relative_RMS_pct=100*np.sqrt(v)/grid.mean(),reconstruction_err=e1,variance_err=e2))
    drop=np.array([list(quantities(np.delete(grid,j,axis=2)))for j in range(6)])
    for i,(s,st,c,ct) in enumerate(quantities(grid)):
        assert abs(s-100*vs[(i,)]/vq)<1e-8 and abs(st-100*sum(v for u,v in vs.items() if i in u)/vq)<1e-8
        results.append(dict(response=n,factor=dims[i],main_pct=s,total_pct=st,relative_RMS_pct=ct,main_LOO_min=drop[:,i,0].min(),main_LOO_max=drop[:,i,0].max(),relative_LOO_min=drop[:,i,-1].min(),relative_LOO_max=drop[:,i,-1].max()))
    for j,v in enumerate(sorted(df.speed_mps.unique())):
        et,nt=grid[j];d=100*(et/nt-1)
        assert np.isclose(list(quantities(grid[j]))[0][-1],100*rms((et-nt)/2)/grid[j].mean())
        paired.append(dict(response=n,speed_mps=v,NTM=nt.mean(),ETM=et.mean(),ratio_means_pct=100*(et.mean()/nt.mean()-1),paired_median_pct=np.median(d),paired_min_pct=d.min(),paired_max_pct=d.max(),ETM_gt_NTM_count=int((d>0).sum()),C_turbulence_pct=list(quantities(grid[j]))[0][-1],C_seed_pct=list(quantities(grid[j]))[1][-1]))
        focus.extend(dict(response=n,speed_mps=v,seed=s,NTM=a,ETM=b,change_pct=z)for s,a,b,z in zip(sorted(df.seed.unique()),nt,et,d))
write('inflow36_effect',results);write('inflow36_terms',parts);write('inflow36_matched',paired);write('inflow36_codes',focus);write('inflow36_groups',means)
print('distinct',df.shape[0],'checked',len(inspection)*len(compare),'max historical relative difference',max(z['max_relative_error']for z in inspection))
print('max decoder difference',max(z['max_channel_difference']or 0 for z in inspection),'(witness enabled:',bool(args.witness),')')
print('closure',max(z['variance_err'] for z in parts))
