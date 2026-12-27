"""Recalculate NEW21 as-labelled in-window PSA. Std NumPy, pandas, scipy. No deck or solver."""
from pathlib import Path as P
import os,sys,json,hashlib
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import numpy as np,pandas as pd
from scipy import signal
stage=P('../stage1_20261226')
sys.path.insert(0,str(stage.resolve()))
from levels_wave import pair,DT,rows,K
assert __debug__ and DT==.005
source=P('esm-long-period-literature-validation.json') # copy of the repository JSON under seismic-audit-20261224
sel=json.loads(source.read_text(encoding='utf-8'))
origin=json.loads((K/'source_manifest.json').read_text(encoding='utf-8'))
table=pd.read_csv(K/'modal_spectra630.csv')
assert len(table)==630
idx=pd.read_csv('../../review19/input_order63.csv').set_index('case_id')
full=rows(K/'input_manifest63.csv')
mo=pd.read_csv('mode30.csv').set_index('mode')
periods=sel['periods_s'];midx=[]
for T in periods:
 i,=mo.index[abs(mo.T_s-T)<1.e-8];midx.append(int(i))
assert len(idx)==len(full)==63 and idx.index.is_unique and midx==[1,2,4,6,7,9,10,14,16,19]
assert set(idx.release)=={'HOLD'}
assert len({r['source_record'] for r in full})==len({r['record_id'] for r in full})==21
def store(out,name):
 pd.DataFrame(out).to_csv(name+'.csv',index=False,float_format='%.11g',lineterminator='\n')
store([dict(column_no=j+1,original_name=('RotD50_T%d_mps2'%(j+1) if j<4 else 'json_only'),period_s=T,A100_mode=i,A100_Hz=mo.Hz[i],eff_X_kg=mo.eff_X_kg[i],eff_Z_kg=mo.eff_Z_kg[i]) for j,(i,T) in enumerate(zip(midx,periods))],'spectral_columns')
theta=np.radians(np.arange(180));proj=np.c_[np.cos(theta),np.sin(theta)]
lsim_errors=[]
def rd(g,T,z,verify=False,proj=proj):
    # exact oscillator state propagation for a piecewise linear input. Zero initial state and g(0)=0.
    w=2*np.pi/T;A=np.array([[0.,1.],[-w*w,-2*z*w]]);B=np.array([[0.],[-1.]])
    C=np.array([[1.,0.]]);D=np.array([[0.]])
    Ad,Bd,Cd,Dd,dt=signal.cont2discrete((A,B,C,D),DT,method='foh')
    b,a=signal.ss2tf(Ad,Bd,Cd,Dd)
    u=signal.lfilter(b[0],a,g,axis=0)
    if verify:
        u2=np.array([signal.lsim((A,B,C,D),x,DT*np.arange(len(g)),interp=True)[1] for x in g.T]).T
        err=np.max(abs(u-u2))/np.max(abs(u2));lsim_errors.append(err)
        assert err<1.e-7,err
    mx=np.concatenate([np.max(abs(q@u.T),axis=1) for q in np.split(proj,len(proj)//15)])*w*w
    return np.median(mx),mx.max(),mx.argmax()*180/len(proj),mx[0],mx[len(proj)//2]
alignment=[];allm=[];raw=[];suite=[];recheck=[];unique=[]
for record in sorted({r['record_id'] for r in full}):
 rows3=[r for r in full if r['record_id']==record];hi,=[r for r in rows3 if r['scenario'].startswith('I8')]
 rec=hi['source_record'];gg=pair(hi);meta=sel['actual_records'][rec]
 assert len(gg)==int(meta['n']) and len(rows3)==3 and float(meta['dt'])==DT
 period=float(hi['min_corner_period_s']);p=mo.T_s[1];fc=1./period
 psas={i:rd(gg,mo.T_s[i],.05,record=='D05' and i in (1,3,19)) for i in sorted(set(midx+[3]))}
 source=origin[rec];phi=np.deg2rad(source['azimuth_deg'])
 R=np.c_[np.sin(phi),-np.cos(phi)]
 assert abs(R@R.T-np.eye(2)).max()<1.e-10 and abs(R-source['rotation']).max()<1.e-10
 assert abs(max(source['hp_Hz'])*period-1)<1.e-8
 uv=gg@R.T
 assert abs(uv@R-gg).max()<1.e-10
 before=np.array([rd(uv,T,.05)[0] for T in periods])
 if record=='F07':
    arc=np.radians(np.arange(1800)/10);grid=np.c_[np.cos(arc),np.sin(arc)]
    for j,i in enumerate(midx):
        fine_xz=rd(gg,mo.T_s[i],.05,proj=grid)[0]
        fine_uv=rd(uv,mo.T_s[i],.05,proj=grid)[0]
        alignment.append(dict(case=hi['case_id'],mode=i,PSA_XZ_1deg=psas[i][0],PSA_UV_1deg=before[j],abs_1deg=abs(psas[i][0]-before[j]),PSA_XZ_0p1deg=fine_xz,PSA_UV_0p1deg=fine_uv,abs_0p1deg=abs(fine_xz-fine_uv)))
 alt=rd(gg,p,.01,record=='D05');as_run=rd(gg,p,mo.zeta_pct[1]*.01)
 unique.append(dict(record=record,event=rec.split('.')[0],source=rec,corner_s=period,f_hp_max_Hz=fc,margin_Tcorner_over_T1=period/p,
    margin_Tcorner_over_1p25T1=period/(1.25*p),margin_Tcorner_over_1p5T1=period/(1.5*p),
    prior_zip_match=source['archive_hash_matches_prior'],archive_numeric_compared=source['archived_numeric_pair_compared'],az_u=source['azimuth_deg'][0],az_v=source['azimuth_deg'][1],VS30_mps=source['vs30_mps'],D10_s=float(hi['D10_s']),D5_95_s=float(hi['D5_95_s']),n=len(gg),rotD100_over_50=psas[1][1]/psas[1][0],
    angle_RotD100_T1_deg=psas[1][2],PSA_1pct_over_5pct=alt[0]/psas[1][0],PSA_ERA_over_5pct=as_run[0]/psas[1][0]))
 for r in rows3:
    id=r['case_id'];z=idx.loc[id];g=pair(r);factor=float(r['scale'])/float(hi['scale'])
    assert r['source_record']==rec and r['input_sha256']==z.input_sha256 and z.scenario==r['scenario']
    assert abs(float(z.T1_s)-p)<1.e-8
    delta=np.max(abs(g-gg*factor));assert delta<2.e-8
    # Evaluate all three labels independently at T1, and audit linear scaling before using it for other periods.
    first=rd(g,p,.05)[0];slop=abs(first-psas[1][0]*factor)
    assert slop<1.e-7
    arr=np.array([psas[i][0] for i in midx])*factor
    hold=z.T1_target_mps2
    chk=table[table.case_id==id].sort_values('period_s',ascending=False)
    assert len(chk)==len(midx) and np.max(abs(chk.period_s.to_numpy()-periods))<1.e-9
    for ii,key in [(3,'PSA_X'),(4,'PSA_Z')]:
        assert np.max(abs(np.array([psas[i][ii] for i in midx])*factor-chk[key].values))<1.e-7
    for i,T,k,target,ref2 in zip(midx,periods,arr,chk.target_Tminus1,chk.target_GB50191_reference):
        allm.append(dict(scenario=r['scenario'],case=id,mode=i,T_s=T,ratio=k/target,ratio_alt=k/ref2,ratio_X=psas[i][3]*factor/target,ratio_Z=psas[i][4]*factor/target))
    recheck.append(dict(case=id,scale_ratio=factor,ag_err=delta,PSA_T1_err_scaled=slop,PSA_err_order4=max(abs(arr[:4]-[z[f'RotD50_T{i}_mps2'] for i in range(1,5)])),PSA_err_table10=max(abs(arr-chk.RotD50_global.to_numpy())),UV_err_table10=max(abs(before*factor-chk.RotD50_instrument.to_numpy())),UV_err_json10=max(abs(before*factor-np.array(meta['spec_actual'])*float(r['scale'])))))
    raw.append(dict(case=id,scenario=r['scenario'],record=record,scale=float(r['scale']),PGA_max_component=float(abs(g).max()),PSA_T1_ref=hold,PSA_T1_05=first,
             ratio=first/hold,PSA_T1_01=alt[0]*factor,PSA_T1_ERA=as_run[0]*factor,
             **{'PSA_mode%02d'%i:psas[i][0]*factor for i in sorted(psas) if i!=1}))
uf=pd.DataFrame(unique);df=pd.DataFrame(raw);qa=pd.DataFrame(recheck)
assert len(uf)==21 and len(df)==63 and uf.event.nunique()==14
store(alignment,'azimuth_grid')
gr=pd.DataFrame(allm).groupby(['scenario','mode','T_s'],as_index=False)
period_table=gr.agg(avg_ratio=('ratio','mean'),median_ratio=('ratio','median'),min_ratio=('ratio','min'),max_ratio=('ratio','max'),mean_50191_ref=('ratio_alt','mean'),mean_X=('ratio_X','mean'),mean_Z=('ratio_Z','mean'))
store(period_table,'suite_periods')
orig=pd.read_csv(K/'suite_diagnostics.csv').set_index('scenario')
store(uf,'frequency_band');store(df,'record_spectra');store(qa,'spectral_qa')
for sc,grp in df.groupby('scenario'):
 y=grp.ratio.to_numpy();n=len(y);assert n==7
 loo=(sum(y)-y)/(n-1)
 # H is held fixed at T=6 s. Compare flat, 1/T and 1/T**2 extensions at the actual first mode only.
 h=p/6
 sub=period_table[period_table.scenario==sc]
 def peakerr(col,oldkey):
    v=(sub[col]-1).abs().max()*100
    assert abs(v-orig.loc[sc,oldkey])<1e-6
    return v
 d0=peakerr('avg_ratio','global_RotD50_error_pct');dx=peakerr('mean_X','X_error_pct');dz=peakerr('mean_Z','Z_error_pct')
 suite.append(dict(scenario=sc,worst_avg50_error_pct=d0,worst_avgX_error_pct=dx,worst_avgZ_error_pct=dz,n=n,events=uf[uf.record.isin(grp.record)].event.nunique(),mean_flat=y.mean()/h,mean_1overT=y.mean(),mean_1overT2=y.mean()*h,
             min_ratio=min(y),median_ratio=np.median(y),max_ratio=max(y),top_record=grp.iloc[np.argmax(y)].record,
             top_share_pct=100*max(y)/sum(y),jack_min=min(loo),jack_max=max(loo)))
store(suite,'spectral_suite')
q=dict(cases=len(qa),records=len(uf),events=uf.event.nunique(),modes=midx,selected_T1_s=p,zeta1_estimated_pct=mo.zeta_pct[1],
       suites_XZ_within_project20=int(sum(max(d['worst_avgX_error_pct'],d['worst_avgZ_error_pct'])<=20 for d in suite)),
       record_pairs_Tcorner_lt_1p5T1=uf.loc[uf.margin_Tcorner_over_1p5T1<1,'record'].tolist(),lsim_relative_Linf_max=max(lsim_errors),
       maxima=qa.drop(columns=['case','scale_ratio']).max().to_dict(),max_F07_1deg_gap=max(d["abs_1deg"] for d in alignment),max_F07_0p1deg_gap=max(d["abs_0p1deg"] for d in alignment),min_1p25T1=uf.margin_Tcorner_over_1p25T1.min(),
       PSA_1pct_over_5pct=[uf.PSA_1pct_over_5pct.min(),uf.PSA_1pct_over_5pct.median(),uf.PSA_1pct_over_5pct.max()])
print(json.dumps(q,indent=2),flush=True)
assert max(q['maxima'].values())<1.e-7 and q['max_F07_0p1deg_gap']<1.e-7
P('spectral_check.json').write_text(json.dumps(q,indent=2)+'\n',encoding='utf-8')
