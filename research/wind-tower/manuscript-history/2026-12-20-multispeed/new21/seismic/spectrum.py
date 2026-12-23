"""Recheck paired earthquake motions on actual R4 frequencies and the archived BF8 reference.
Run make_inputs.py first. Inputs: archive zip, archived spec/ directory, K05/run.dat.
"""
from pathlib import Path
import sys,zipfile,json,csv
import numpy as np
from scipy.signal import lfilter
from scipy.spatial import ConvexHull
dst=Path(__file__).resolve().parent
sys.path.insert(0,str(dst))
from make_inputs import digest,load,old,check_files,read_ground,inputs
DT=.005
ZETA=.05
angle=np.deg2rad(np.arange(180))
directions=np.array([np.cos(angle),np.sin(angle)])
def write(name,rows):
    with (dst/name).open('w',encoding='utf8',newline='') as f:
        g=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        g.writeheader()
        g.writerows(rows)
def target(periods,s):
    a,tg=float(s['alpha_max']),float(s['tg_s'])
    t=np.minimum(periods,6.)
    factor=np.where(t<.1,.45+5.5*t,np.where(t<=tg,1.,np.where(t<=5*tg,(tg/np.maximum(t,.1))**.9,5**(-.9)-.02*(t-5*tg))))
    return 9.81*a*factor*(6/np.maximum(periods,6.))**2
def psa(a,t):
    # Exact convolution with exp(p*t) under a linearly changing acceleration.
    # u = -imag(convolution)/wd. Do not use scalar horizontal norms as inputs.
    if t==0:
        y=a
    else:
        w=2*np.pi/t
        wd=w*np.sqrt(1-ZETA**2)
        p=-w*ZETA+1j*wd
        z=p*DT
        factor=np.exp(z)
        new=DT*(np.expm1(z)-z)/(z*z)
        last=np.expm1(z)/p-new
        g=np.pad(a,((0,round(2*t/DT)),(0,0)))
        f=last*g[:-1]+new*g[1:]
        y=-lfilter([1],[1,-factor],f,axis=0).imag*(w*w/wd)
    hull=y[ConvexHull(y).vertices]
    mx=abs(hull@directions).max(axis=0)
    return np.array((mx[0],mx[90],np.median(mx)))
def dat_modes(dat):
    a=dat.read_text('latin1').splitlines()
    i=next(i for i,s in enumerate(a) if 'MODE NO      EIGENVALUE' in s)
    j=next(i for i,s in enumerate(a) if 'P A R T I C I P A T I O N   F A C T O R S' in s)
    modes=np.array([list(map(float,v.split())) for v in a[i+4:i+34]])
    part=np.array([list(map(float,v.split())) for v in a[j+4:j+34]])
    assert np.array_equal(modes[:,0],part[:,0]) and np.array_equal(modes[:4,3],[.14917,.14969,.52572,.57454])
    return modes[:,3],part[:,1],part[:,3]
def main(zpath,spec,dat):
    check_files(spec)
    assert digest(zpath.read_bytes())==old.ARCHIVE
    original_dat='9dd6ffe1ba2ad96f4f39f3b35a0ef25a55f4f631d5c4094c26e2dd1735e098c1'
    modal_excerpt='d1a1b05fd08b648cbdb1de3155bf479e0b19a04cb41fa4a364d6709dc1394a10'
    if digest(dat.read_bytes())==original_dat:
        snippet=dat.read_text('latin1').splitlines()[4221:4291]
    else:
        snippet=dat.read_text('latin1').splitlines()
    assert digest(('\n'.join(s.rstrip() for s in snippet)+'\n').encode())==modal_excerpt
    assert digest((spec/'histories.npz').read_bytes())==json.loads((inputs/'checks.json').read_bytes())['source_sha256']['2026-12-18-followup/spec/histories.npz']
    a=np.loadtxt(dst/'I7R_EQ07.csv',delimiter=',',skiprows=1)
    with np.load(spec/'histories.npz') as f:
        check_xz=abs(a[:,1:]-f['T1_CD'][:,:2]).max(axis=0)
        check_t=abs(a[:,0]+30-f['t_s']).max()
        assert max(check_xz)<1e-12 and check_t<1e-10
    freq,gx,gz=dat_modes(dat)
    tm=1/freq
    s={r['scenario']:r for r in load(spec/'site.csv')}
    BF=float(s['I7R']['T1_s'])
    anchors={(r['scenario'],r['eq']):float(r['raw_scale']) for r in load(spec/'anchors.csv') if r['branch']=='CD'}
    ref={(r['eq'],float(r['T_s'])):np.array([float(r[k]) for k in ('PSA_X','PSA_Z','RotD50')]) for r in load(spec/'raw_spectra.csv')}
    t0=np.array(sorted({k[1] for k in ref}))
    gt={(r['scenario'],float(r['T_s'])):float(r['CD_target']) for r in load(spec/'targets.csv')}
    assert len(t0)==83
    ts=np.unique(np.r_[tm,t0,.2*tm[0]])
    band=(ts>=.2*tm[0]) & (ts<=tm[0])
    mid=np.flatnonzero(band)
    np.testing.assert_allclose([target(t0,r) for r in s.values()],[[gt[sc,t] for t in t0] for sc in s],rtol=1e-13)
    stats=dict(source_commit='255a8f9c5ab4187ac61144dfd511aadcf413a33a',r4_dat_sha256=original_dat,modal_excerpt_sha256=modal_excerpt,bf8_history_sha256=digest((spec/'histories.npz').read_bytes()),I7R_EQ07_event_abs_diff_ms2=check_xz.tolist(),event_time_abs_diff_s=check_t,ref_t1_s=BF,R4_T1_s=tm[0],band_s=[ts[mid[0]],ts[mid[-1]]],band_n=len(mid),max_abs_psa_error_vs_legacy_ms2=0.,zeta=ZETA)
    per=[]; screening=[]; mod=[]; records=[]
    grid={t:i for i,t in enumerate(ts)}
    with zipfile.ZipFile(zpath) as z:
        items={r['case']:r for r in json.loads(z.read('receipt.json'))['records'] if r['scenario']=='K4_CAP5' and r['case'].startswith('EQ')}
        for eq,r in sorted(items.items()):
            t,ak=read_ground(z,r)
            raw=ak/r['candidate_raw_scale']
            spectra=np.array([psa(raw,tp) for tp in ts])
            err=max(np.max(abs(spectra[grid[tp]]-ref[eq,tp])) for tp in t0)
            print(eq,'max archived spectral abs. difference (m/s²)',err,flush=True)
            assert err<5e-9
            stats['max_abs_psa_error_vs_legacy_ms2']=max(err,stats['max_abs_psa_error_vs_legacy_ms2'])
            records.append(dict(eq=eq,n=len(t),end_s=t[-1],k4_raw_scale=r['candidate_raw_scale'],k4_inp_sha256=r['new_inp_sha256'],err_vs_83_legacy_points_ms2=err))
            for sc in ['I7F','I7D','I7R','I8D']:
                tar=target(ts,s[sc])
                scale=tar[grid[BF]]/spectra[grid[BF],2]
                assert abs(scale-anchors[sc,eq])<2e-9
                scale=anchors[sc,eq]
                resp=spectra*scale
                ratio=resp[:,2]/tar
                tg=float(s[sc]['tg_s'])
                use=.5<=scale<=5
                # Retain out-of-limit trials only as spectral infeasibility indicators.
                rr=ratio[band]-1
                wi=mid[np.argmax(abs(rr))]
                screening.append(dict(scenario=sc,eq=eq,raw_scale_BF8=scale,inside_bounds=bool(use),
                                     rotD50_BF8_ratio=ratio[grid[BF]],Tg_s=tg,ratio_at_Tg=ratio[grid[tg]],
                                     **{'ratio_at_R4_mode_'+str(i+1):ratio[grid[p]] for i,p in enumerate(tm[:4])},
                                     band_rms_pct=100*np.sqrt(np.mean(rr**2)),band_max_abs_pct=100*abs(rr).max(),worst_T_s=ts[wi],
                                     scale_needed_at_R4=scale/ratio[grid[tm[0]]]))
                if not use:continue
                for i,tp in enumerate(ts):
                    per.append(dict(scenario=sc,eq=eq,T_s=tp,in_band=bool(band[i]),CD_target_ms2=tar[i],rotD50_ms2=resp[i,2],ratio=ratio[i]))
                for i,tp in enumerate(tm):
                    ix=grid[tp]
                    mod.append(dict(scenario=sc,eq=eq,mode=i+1,freq_Hz=freq[i],period_s=tp,printed_GammaX=gx[i],printed_GammaZ=gz[i],target_ms2=tar[ix],PSA_X_ms2=resp[ix,0],PSA_Z_ms2=resp[ix,1],RotD50_ms2=resp[ix,2],ratio=ratio[ix]))
    assert len(records)==7 and len(screening)==28
    write('sources.csv',records)
    write('screen.csv',screening)
    write('R4_modes.csv',mod)
    write('spectrum.csv',per)
    (dst/'check.json').write_text(json.dumps(stats,indent=2)+'\n',encoding='utf8')
    print(stats)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
