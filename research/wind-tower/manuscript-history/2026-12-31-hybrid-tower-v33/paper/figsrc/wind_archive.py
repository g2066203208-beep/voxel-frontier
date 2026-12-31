"""Read the archived TurbSim and R2 OpenFAST time series.
Usage: python paper/figsrc/wind_archive.py --from-checkout PATH
or --cached PATH containing t1.zip..t18.zip, o1.zip..o36.zip and both reference CSVs.
No simulation is launched. Time is reconstructed from step number, not the rounded
TurbSim time stamp, then checked against the stored time to within 0.00501 s.
"""
from pathlib import Path
import sys, argparse, io, hashlib, struct, zipfile
import numpy as np
import pandas as pd
from scipy.signal import welch
root=Path(__file__).resolve().parents[2]
DEST=root/'paper/data'
COMMIT='0ea88380ec8889825d11259fbee9cb8e0ed2822c'
ARCH='research/wind-tower/archive/'
SITE='public/thesis-studio/wind-figures/wind36-review/'
REF=['turbsim-36.csv','openfast-36.csv']
TAGS=['NTM','ETM']
SPEEDS=['09p343881','11p4','19p202140']
NAMES=['Wind1VelX','RotThrust','YawBrTDxp','TwrBsMyt','TwrBsMxt','GenPwr','RotSpeed','BldPitch1']
UNITS=['m/s','kN','m','kN-m','kN-m','kW','rpm','deg']
def name(k,i):
    return ARCH+dict(t='local-assets-20261004/turbSim-36/',o='local-assets-20261004-supplement/openfast-36-r2/')[k]+f'part-{i:03}.zip'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def outb(d):
    stream=io.BytesIO(d)
    fmt,w,n,k,start,dt=struct.unpack('<hhiidd',stream.read(28))
    assert (fmt,w,n,k,start,dt)==(4,9,295,12001,100.,.05)
    a,b=[np.frombuffer(stream.read(n*4),'<f4').astype('f8')for _ in range(2)]
    des=stream.read(int.from_bytes(stream.read(4),'little'))
    assert b'v3.5.3' in des
    tags,units=([stream.read(w).decode('ascii').strip()for j in range(n+1)]for _ in range(2))
    idx=[tags.index(t)-1 for t in NAMES]
    assert tags[0]=='Time' and units[0]=='(s)' and [units[z+1][1:-1] for z in idx]==UNITS
    raw=np.frombuffer(stream.read(),'<i2').reshape(k,n)[:,idx]
    y=(raw-b[idx])/a[idx]
    assert np.isfinite(y).all()
    return start+dt*np.arange(k),y
def dat(d):
    a=np.loadtxt(io.BytesIO(d),skiprows=4,usecols=(0,1,4,5))
    assert a.shape==(28000,4) and abs(a[:,0]-.025*np.arange(len(a))).max()<=.00501
    u=a[4000:,1:]
    assert abs(u*1000-np.rint(u*1000)).max()<1e-8
    return u
def psd(u):
    # u: type, seed, time. One-sided PSD in (m/s)^2 per Hz.
    f,s=welch(u,fs=40,window='hann',nperseg=8000,noverlap=4000,
              nfft=8000,detrend='constant',scaling='density',average='mean',axis=-1)
    assert len(f)==4001 and f[1]==.005 and f[-1]==20
    # Independent DFT and Parseval test, including the zero-frequency bin and Nyquist.
    frames=np.lib.stride_tricks.sliding_window_view(u,8000,axis=-1)[...,::4000,:]
    window=np.hanning(8001)[:-1];x=(frames-frames.mean(-1,keepdims=True))*window
    assert x.shape[-2:]==(5,8000)
    p=(np.abs(np.fft.rfft(x,axis=-1))**2).mean(-2)/(40*np.sum(window**2))
    p[...,1:-1]*=2
    np.testing.assert_allclose(p,s,rtol=3e-10,atol=1e-10)
    np.testing.assert_allclose(.005*s.sum(-1),(x*x).sum(-1).mean(-1)/(window@window),rtol=1e-11)
    # Equation (3-9) averaged over sample variances. Plot positive frequencies only.
    S=4*u.var(-1,ddof=1).mean(-1)[:,None]*340.2/11.4/(1+6*f*340.2/11.4)**(5/3)
    return f[1:],s[...,1:],S[...,1:]
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    g=ap.add_mutually_exclusive_group(required=True);g.add_argument('--from-checkout',type=Path);g.add_argument('--cached',type=Path)
    ap.add_argument('--dest',type=Path,default=DEST);args=ap.parse_args()
    dest=args.dest;dest.mkdir(exist_ok=True,parents=True)
    files=[];source=DEST/'wind_sources.csv'
    old=pd.read_csv(source).set_index('path').sha256.to_dict()if source.exists()else {}
    def read(rel,key):
        p=(args.from_checkout/rel)if args.from_checkout else (args.cached/key)
        h=digest(p)
        if old:assert old[rel]==h,rel
        files.append(dict(commit=COMMIT,path=rel,sha256=h,bytes=p.stat().st_size))
        return p
    tr=pd.read_csv(read(SITE+REF[0],REF[0])).set_index('case')
    ref=pd.read_csv(read(SITE+REF[1],REF[1])).set_index(['case','channel'])
    w={};o={};provenance={}
    for t,end in [('t',18),('o',36)]:
        for i in range(1,end+1):
            src=name(t,i);path=read(src,t+str(i)+'.zip')
            with zipfile.ZipFile(path)as z:
                for h in z.namelist():
                    if not h.lower().endswith(('.dat','.outb')):continue
                    s=Path(h).stem if t=='t' else Path(h).parent.name
                    raw=z.read(h)
                    if t=='t':
                        assert s not in w
                        u=w[s]=dat(raw)
                        r=tr.loc[s]
                        assert r.dt_s==.025 and r.samples==len(u)
                        assert str(int(r.random_seed)).encode()+b'  Random seed #1' in z.read(h[:-3]+'sum')
                        for a,k in enumerate('uvw'):
                            np.testing.assert_allclose([u[:,a].mean(),u[:,a].std(ddof=1)],[r[k+'_mean_mps'],r[k+'_std_mps']],atol=5.1e-7,rtol=0.)
                    else:
                        assert s not in o
                        time,y=outb(raw);o[s]=y
                        for j in range(5):
                            r=ref.loc[(s,NAMES[j])]
                            assert r.unit==UNITS[j]
                            m=y[:,j];peak=int(abs(m).argmax())
                            np.testing.assert_allclose([m.mean(),m.std(ddof=1),m.min(),m.max(),m[peak],time[peak]],[r['mean'],r.sample_std,r['min'],r['max'],r.signed_at_peak,r.peak_time_s],atol=1e-8,rtol=1e-9)
                    provenance[s,t]=(src.split('/')[-1],h,hashlib.sha256(raw).hexdigest())
    assert len(w)==len(o)==len(tr)==36 and set(w)==set(o)==set(tr.index)
    rows=[];pairs=[];claimed=[]
    def case(speed,cat,j):return 'U'+speed+'_'+cat+'_S0'+str(j)
    for speed in SPEEDS:
        for j in range(1,7):
            keys=[case(speed,c,j) for c in TAGS]
            seed=int(tr.loc[keys[0],'random_seed'])
            assert int(tr.loc[keys[1],'random_seed'])==seed
            x,y=(w[k]-w[k].mean(0) for k in keys)
            slope=(x*y).sum(0)/(x*x).sum(0)
            corr=(x*y).sum(0)/np.sqrt((x*x).sum(0)*(y*y).sum(0))
            rmse=np.sqrt(((y-x*slope)**2).mean(0))
            for ix,c in enumerate('uvw'):
                pairs.append(dict(speed=tr.loc[keys[0],'ref_mps'],seed=seed,component=c,corr=corr[ix],ETM_per_NTM=slope[ix],centered_RMSE_mps=rmse[ix]))
            for k,cat in zip(keys,TAGS):
                v=w[k][:,0];a=o[k];speedx=a[:,0]
                F=a[:,1]/1000
                M=np.hypot(a[:,3],a[:,4])/1000
                i=speedx.argmax()
                t1,h1,hash1=provenance[k,'t'];t2,h2,hash2=provenance[k,'o']
                rows.append(dict(case=k,speed=tr.loc[k,'ref_mps'],turbulence=cat,seed=seed,mean_mps=v.mean(),std_mps=v.std(ddof=1),
                   mean_F_MN=F.mean(),max_F_MN=F.max(),max_M_MNm=M.max(),F_peak_s=time[F.argmax()],M_peak_s=time[M.argmax()],
                   OpenFAST_Umax_mps=speedx[i],OpenFAST_Umax_s=time[i],GenPwr_at_Umax_kW=a[i,5],rpm_at_Umax=a[i,6],pitch_at_Umax_deg=a[i,7],
                   DAT_part=t1,DAT_path=h1,DAT_sha256=hash1,OUTB_part=t2,OUTB_path=h2,OUTB_sha256=hash2))
    wind=np.stack([[w[case('11p4',c,j)] for j in range(1,7)]for c in TAGS])
    sync=np.stack([o[case('11p4',c,1)][:,:4] for c in TAGS])
    df=pd.DataFrame(rows);dp=pd.DataFrame(pairs)
    for (speed,cat),g in df.groupby(['speed','turbulence'],sort=False):
        assert len(g)==6
        claimed.append([f'{speed:.3f}',cat,f'{g.mean_F_MN.mean():.3f}',f'{g.max_F_MN.mean():.3f} ± {g.max_F_MN.std():.3f}',f'{g.max_M_MNm.mean():.2f} ± {g.max_M_MNm.std():.2f}'])
    import json
    book=json.load(open(root/'source/manuscript.json',encoding='utf8'))
    tt=next(b['rows'][1:]for b in book['chapters'][3]['blocks']if b['id']=='s2-wind-stat-table')
    assert claimed==tt,(claimed,tt)
    print('Table 3-5, all 6 groups match.',flush=True)
    print(df.loc[df.max_M_MNm.idxmax(),['case','max_M_MNm']].to_dict())
    print(df.loc[df.OpenFAST_Umax_mps.idxmax(),['case','OpenFAST_Umax_mps','GenPwr_at_Umax_kW','rpm_at_Umax','pitch_at_Umax_deg']].to_dict())
    print(dp.groupby('speed')[['corr','ETM_per_NTM','centered_RMSE_mps']].agg(['min','max']).to_string(float_format='%.10f'))
    p=df.pivot(index=['speed','seed'],columns='turbulence',values=['mean_F_MN','max_F_MN','max_M_MNm'])
    for col in ['mean_F_MN','max_F_MN','max_M_MNm']:
        q=p[col]['ETM']/p[col]['NTM']-1
        print(col,q.groupby(level=0).agg(['min','max','median',lambda y:(y>0).sum()]).to_dict())
    print('Peak times of S01 records at rated speed', df.query('speed==11.4 and seed==104729')[['turbulence','F_peak_s','M_peak_s','OpenFAST_Umax_s']].values.tolist())
    print('longitudinal',dp.query('speed==11.4 and component=="u"').agg({'corr':'min','ETM_per_NTM':'mean','centered_RMSE_mps':'max'}))
    assert abs(wind).max()<32
    psd(wind[...,0])
    for thing,fn in [(df,'wind36_check'),(dp,'wind_pairs'),(pd.DataFrame(files),'wind_sources')]:
        thing.to_csv(dest/(fn+'.csv'),index=False,encoding='utf8',float_format='%.14g',lineterminator='\n')
    np.savez_compressed(dest/'wind114.npz',uvw_mmps=np.rint(wind*1000).astype('<i2'),sync=sync,t=time)
    print('Checked 36 DAT, 36 OUTB and 12 spectra. One-sided PSD quadrature passed.')
if __name__=='__main__':main()
