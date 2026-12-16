"""Analyze actual synchronized external force histories, excluding smooth startup.
No FE response inferred; PSD of external moment, not structural response.
"""
import json,hashlib,csv
from pathlib import Path
import numpy as np
from scipy.signal import welch,find_peaks
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
out=Path('wind-contribution');out.mkdir(exist_ok=False)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def one(root,n):
    fs=list(Path(root).rglob(n));assert len(fs)==1,(root,n,fs);return fs[0]
def read(p):return np.genfromtxt(p,delimiter=',',names=True)
result={};rows=[];series=[]
for kind in ('NTM','1ETM'):
    root=Path(kind);rec=json.loads(one(root,'receipt.json').read_text())
    assert rec['status']=='STATIC_DISTRIBUTED_FRAGMENTS_ONLY_ROTATING_FE_HOLD'
    f=one(root,'external_resultants.csv');r=one(root,'native_rotor_schedule.csv')
    assert sha(f)==rec['files']['external_resultants.csv']['sha256']
    assert sha(r)==rec['files']['native_rotor_schedule.csv']['sha256']
    v=read(f);s=read(r)
    assert np.allclose(v['time_s'],s['time_s'],rtol=0,atol=1e-9)
    t=v['time_s'];assert np.allclose(t,np.arange(12001)*.05,rtol=0,atol=1e-7)
    mask=t>=10-1e-8;tt=t[mask]
    q=np.stack([v['rotor_Fz_N'],v['tower_Fz_N'],v['total_Fz_N']],1)[mask]/1e3
    m=np.stack([v['rotor_Mx_Nm'],v['tower_Mx_Nm'],v['total_Mx_Nm']],1)[mask]/1e6
    assert np.max(abs(q[:,0]+q[:,1]-q[:,2]))<1e-8
    assert np.max(abs(m[:,0]+m[:,1]-m[:,2]))<1e-8
    def stats(x):
        return {'mean':float(x.mean()),'std':float(x.std(ddof=1)),'min':float(x.min()),'max':float(x.max()),'abs_peak':float(np.max(abs(x)))}
    def decomposition(x):
        a,b,c=x.T;cov=np.cov(a,b,ddof=1)
        assert abs(cov[0,0]+cov[1,1]+2*cov[0,1]-np.var(c,ddof=1))<1e-8*max(1,np.var(c,ddof=1))
        return {'rotor':stats(a),'tower':stats(b),'total':stats(c),'tower_fraction_mean':float(b.mean()/c.mean()),'correlation':float(np.corrcoef(a,b)[0,1]),'var_rotor':float(cov[0,0]),'var_tower':float(cov[1,1]),'twice_covariance':float(2*cov[0,1]),'variance_total':float(np.var(c,ddof=1)),'sum_independent_abs_peaks':float(np.max(abs(a))+np.max(abs(b))),'simultaneous_total_abs_peak':float(np.max(abs(c)))}
    rpm=s['rot_speed_rpm'][mask]
    fz,psd=welch(m,fs=20,nperseg=4096,noverlap=2048,axis=0,window='hann',detrend='constant',scaling='density')
    loc,_=find_peaks(psd[:,2]);loc=loc[(fz[loc]>=.05)&(fz[loc]<=2)]
    loc=sorted(loc,key=lambda k:-psd[k,2])[:5]
    result[kind]={'samples':len(tt),'start_s':float(tt[0]),'end_s':float(tt[-1]),'force_Z_kN':decomposition(q),'moment_X_MNm':decomposition(m),'rpm_mean':float(rpm.mean()),'rpm_min':float(rpm.min()),'rpm_max':float(rpm.max()),'oneP_mean_Hz':float(rpm.mean()/60),'threeP_mean_Hz':float(rpm.mean()/20),'welch_df_Hz':float(fz[1]-fz[0]),'dominant_external_moment_spectral_peaks_Hz':[float(fz[i]) for i in loc],'source_resultants_sha256':sha(f),'source_schedule_sha256':sha(r)}
    for typ,x,unit in [('Fz',q,'kN'),('Mx',m,'MN m')]:
        for i,name in enumerate(('rotor','tower','total')):
            st=stats(x[:,i]);rows.append([kind,typ,name,unit,len(x),st['mean'],st['std'],st['min'],st['max'],st['abs_peak']])
    series.append((kind,tt,q,m,fz,psd,rpm))
    print('LOAD_CONTRIBUTION',kind,json.dumps(result[kind]),flush=True)
with (out/'statistics.csv').open('w',newline='') as h:
    w=csv.writer(h);w.writerow(['case','quantity','part','unit','samples','mean','std','min','max','abs_peak']);w.writerows(rows)
(out/'receipt.json').write_text(json.dumps({'results':result,'scope':'external nominal-base aerodynamic resultant candidates, ramp removed, no structural response or resonance identification'},indent=2))
plt.rcParams.update({'font.family':'DejaVu Serif','font.size':9,'axes.linewidth':.8,'svg.fonttype':'none'})
fig,axs=plt.subplots(2,2,figsize=(10,6),layout='constrained')
colors=['#245a81','#bd692f','#222222']
for i,(kind,t,q,m,f,p,rpm) in enumerate(series):
    ax=axs[0,i];mask=(t>=100)&(t<=130)
    for k,l in enumerate(('Rotor','Tower','Sum')):ax.plot(t[mask],m[mask,k],lw=1.05,color=colors[k],ls='--' if k==2 else '-',label=l)
    ax.set(title=f'({chr(97+i)}) {kind}: synchronized external moment',xlabel='Load time (s)',ylabel=r'$M_X$ (MN m)')
    ax.grid(alpha=.2);ax.legend(frameon=False,ncol=3,loc='upper right',fontsize=8)
    ax=axs[1,i];sel=(f>=.01)&(f<=2)
    for k,l in enumerate(('Rotor','Tower','Sum')):ax.semilogy(f[sel],np.maximum(p[sel,k],1e-12),lw=1.05,color=colors[k],ls='--' if k==2 else '-',label=l)
    for n in (1,3):
        ax.axvspan(rpm.min()*n/60,rpm.max()*n/60,color='#9da7ad',alpha=.15)
        ax.axvline(rpm.mean()*n/60,lw=.7,color='#666',ls=':')
    ax.set(title=f'({chr(99+i)}) {kind}: external moment PSD',xlabel='Frequency (Hz)',ylabel=r'PSD ((MN m)$^2$/Hz)',xlim=(0,2))
    ax.grid(alpha=.2,which='major');ax.text(.98,.97,'Shaded: 1P, 3P speed ranges',ha='right',va='top',transform=ax.transAxes,fontsize=8)
fig.savefig(out/'V35-external-moment-history-psd.svg');plt.close(fig)
