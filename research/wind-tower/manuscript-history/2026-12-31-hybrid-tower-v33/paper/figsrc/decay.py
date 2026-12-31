"""Compare three frequency estimators on a static-calibrated OpenFAST beam.

The file free_decay.npz contains numerical output only: YawBrTDxt (m), 20 Hz.
No solver input is needed. The tower in this record is not A100.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.signal import butter, detrend, find_peaks, sosfiltfilt
from scipy.optimize import least_squares

DATA=Path(__file__).resolve().parent.parent/'data'

def get():
    with np.load(DATA/'free_decay.npz',allow_pickle=False) as a:
        t,y=a['time'],a['raw']
    dt=t[1]-t[0]
    assert len(t)==12001 and np.allclose(t,np.arange(len(t))*.05)
    clean=detrend(y)
    w=np.fft.rfftfreq(len(y),dt)
    spectrum=abs(np.fft.rfft(clean*np.hanning(len(t))))
    ok=np.flatnonzero((w>=.07)&(w<=.25))
    ip=ok[spectrum[ok].argmax()]
    sos=butter(3,[.07,.25],btype='bandpass',fs=1/dt, output='sos')
    z=sosfiltfilt(sos,clean)
    i=find_peaks(z,distance=int(3/dt),prominence=abs(z).max()*.01)[0]
    i=i[(t[i]>10)&(t[i]<t[-1]-10)]
    return t,y,w,spectrum,ip,z,i

def model(p,s):
    c,a,b,h,f=p
    return c+np.exp(-h*s)*(a*np.cos(2*np.pi*f*s)+b*np.sin(2*np.pi*f*s))

def estimate(lo,hi,t,y):
    # The fit is on the raw record with a nonzero equilibrium offset.
    idx=(t>=lo)&(t<=hi)
    s=t[idx]-lo
    Y=y[idx]
    offset=y[-501:].mean()
    a=Y[0]-offset
    b=(Y[1]-Y[0])/((s[1]-s[0])*(2*np.pi*.132))
    res=least_squares(lambda p:model(p,s)-Y,[offset,a,b,.018,.132],
        bounds=([-np.inf,-np.inf,-np.inf,0.,.07],[np.inf,np.inf,np.inf,.3,.25]),
        max_nfev=300,ftol=1.e-13,xtol=1.e-13,gtol=1.e-13)
    c,a,b,h,f=res.x
    if not res.success:raise RuntimeError('decay fit')
    rms=np.sqrt(np.mean(res.fun**2))
    return dict(start_s=lo,end_s=hi,offset_m=c,a_m=a,b_m=b,h_per_s=h,f_d_Hz=f,
          f_undamped_Hz=np.hypot(f,h/(2*np.pi)),rms_m=rms,
          residual_to_centered_rms_pct=100*rms/np.std(Y))

def main():
    t,y,f,amp,k,b,ix=get()
    period=np.median(np.diff(t[ix]))
    assert len(ix)==36 and abs(period-7.55)<1.e-10
    peak=pd.DataFrame(dict(time_s=t[ix],amplitude_m=b[ix]))
    peak.to_csv(DATA/'decay_peaks.csv',index=False)
    out=pd.DataFrame([estimate(x,z,t,y) for x,z in [(0,600),(10,300),(20,200),(40,240),(60,260),(80,280),(100,300)]])
    out.to_csv(DATA/'decay_fit.csv',index=False)
    print('FFT peak (Hz)',f[k],'spacing',f[1],'peak period (s)',period, '1/T',1/period)
    print(out[['start_s','end_s','f_d_Hz','f_undamped_Hz','residual_to_centered_rms_pct']].round(7).to_string(index=False))
if __name__=='__main__':main()
