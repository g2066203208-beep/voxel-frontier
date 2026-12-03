from pathlib import Path
import subprocess
import fitz
import numpy as np
import pandas as pd
from scipy.linalg import eigh
from scipy.signal import cont2discrete, ss2tf, lfilter
from scipy.optimize import minimize_scalar, least_squares
import matplotlib.pyplot as plt

w=Path(__file__).resolve().parent
def locate(name,local):
    adjacent=w.parent/name
    return adjacent if adjacent.exists() else Path(local)
native=locate('r57-native','work/he_modal')
static=locate('static-dynamic','work/he_stiff')
doc=fitz.open(stream=subprocess.check_output(['git','show','d98bc0c:public/thesis-studio/documents/He_Zeyu_2024_hybrid_tower_thesis.pdf'],cwd=next((p for p in [Path('work/r57repo'),w] if (p/'.git').exists()),w)))
def blue(xref):
    pix=fitz.Pixmap(doc,xref)
    r,g,b=np.frombuffer(pix.samples,dtype='uint8').reshape(pix.height,pix.width,pix.n)[:,:,:3].astype(int).transpose(2,0,1)
    return (b-r>65)&(g-r>25)
def ordinates(mask,xs,method):
    col=[np.flatnonzero(mask[:,x]) for x in xs]
    return np.array([np.median(c) if method=='median' else .5*(c[0]+c[-1]) if method=='midrange' else np.mean(c) for c in col])
with np.load(static/'beam1.npz') as bm:
    K,M=bm['K'],bm['M']
scale=pd.read_csv(static/'predictions.csv').query('steel_factor==1 and cutoff_m==0.5').stiffness_scale.iloc[0]
e,V=eigh(K*scale,M,subset_by_index=[0,29])
s=pd.read_csv(native/'modal_inputs.csv').sort_values('mode')
beam=(np.sqrt(e),V[-2],V.T@M@np.tile([1.,0.],len(M)//2))
r57=(2*np.pi*s.freq,s.rna_ux,s.participation_x)
dt=.02
t=np.arange(0,100+dt/2,dt)
def motion(acc,modes):
    disp=np.zeros_like(acc)
    for om,obs,gam in zip(*modes):
        a,b,c,d,_=cont2discrete((np.array([[0,1],[-om**2,-2*.01438470*om]]),np.array([[0.],[-gam]]),np.array([[1.,0.]]),np.zeros((1,1))),dt,method='foh')
        num,den=ss2tf(a,b,c,d)
        disp+=obs*lfilter(num[0],den,acc)
    return disp
rows=[];series=[];decays=[]
fig,axes=plt.subplots(3,2,figsize=(9,7),layout='constrained')
for j,(xref,x0,x20,y0,dy) in enumerate([(649,140,584,203,165.5),(650,139,578,193,156),(651,139,578,201.5,163.5)],1):
    xs=np.arange(x0,x20+1);time=(xs-x0)*20/(x20-x0);mask=blue(xref)
    for method in ['mean','pga_rescaled']:
        ag=(y0-ordinates(mask,xs,'mean'))*3.1/dy
        vals=np.interp(t,time,ag);vals[t>19]=0
        if method=='pga_rescaled': vals*=3.1/max(abs(vals))
        for m,modal in [('beam',beam),('R57',r57)]:
            u=motion(vals,modal)
            rows.append([j,method,m,np.max(abs(vals)),u.min(),u.max(),np.ptp(u)])
            if method=='mean':
                series.append(pd.DataFrame(dict(case=j,model=m,time_s=t,ag_m_s2=vals,displacement_m=u)))
                axes[j-1,1].plot(t,u,label=m,lw=.8)
        if method=='mean':axes[j-1,0].plot(time,ag,lw=.8)
    axes[j-1,0].set_ylabel(f'Wave {j} (m/s²)');axes[j-1,1].set_ylabel('Response (m)')
    axes[j-1,1].legend(fontsize=7)
for k,(xref,x100,x700) in enumerate([(586,78,531),(587,91,529),(588,89,516),(589,90,522),(590,94,546),(591,97,563)]):
    x200=x100+(x700-x100)/6
    mask=blue(xref)
    for low,high in [(230,290),(240,320),(240,300)]:
        xs=np.arange(np.ceil(x100+(low-100)*(x200-x100)/100),np.floor(x100+(high-100)*(x200-x100)/100)+1,dtype=int)
        tt=(xs-x100)*100/(x200-x100)+100
        # Mask the legend and plot frame. At t<=320 s the traces occupy the left side of the plots.
        yy=ordinates(mask,xs,'mean');tt=tt-tt[0]
        def residual(f):
            X=np.column_stack((np.ones(len(tt)),np.exp(-.015*tt)*np.cos(2*np.pi*f*tt),np.exp(-.015*tt)*np.sin(2*np.pi*f*tt)))
            return np.linalg.norm(yy-X@np.linalg.lstsq(X,yy,rcond=None)[0])
        fs=np.arange(.09,.20,.00025);f=fs[np.argmin([residual(f) for f in fs])]
        opt=minimize_scalar(residual,bounds=(f-.00025,f+.00025),method='bounded')
        decays.append([1+k//2,['fore-aft','lateral'][k%2],low,high,opt.x,1-(opt.fun/np.linalg.norm(yy-yy.mean()))**2])

# Fix the frequency and decay rate on wave 1 only. On waves 2 and 3
# estimate event-specific offset and initial state over the first 16 seconds.
xref_and_ticks=[(586,78,531),(588,89,516),(590,94,546)]
coef=[]
validfig,vaxes=plt.subplots(2,1,figsize=(8,5),layout="constrained")
def basis(t,f,b):
    return np.column_stack((np.ones(len(t)),np.exp(-b*t)*np.cos(2*np.pi*f*t),np.exp(-b*t)*np.sin(2*np.pi*f*t)))
for number,(xref,x100,x700) in enumerate(xref_and_ticks,1):
    px=np.arange(np.ceil(x100+130*(x700-x100)/600),np.floor(x100+220*(x700-x100)/600)+1,dtype=int)
    tx=(px-x100)*600/(x700-x100)+100-230
    y=ordinates(blue(xref),px,'mean')
    if number==1:
        def res(par):
            X=basis(tx,*par)
            return X@np.linalg.lstsq(X,y,rcond=None)[0]-y
        freq,rate=least_squares(res,[.14,.02],bounds=([.12,0],[.17,.10])).x
        continue
    axis=vaxes[number-2]
    baseline,metres_per_pixel=(144,0.5/35.1) if number==2 else (156.5,0.5/39.2)
    axis.plot(230+tx,(baseline-y)*metres_per_pixel,'k.',ms=3,label='He, Fig. 5-10')
    axis.axvspan(230,246,color='grey',alpha=.15)
    axis.set(ylabel=f'Wave {number}, motion (m)',xlabel='Simulation time (s)')
    for label,freq_model,rate_model in [('wave1_decay',freq,rate),('R57',.15404*np.sqrt(1-.01438470**2),2*np.pi*.15404*.01438470),('static_beam',.13700391*np.sqrt(1-.01438470**2),2*np.pi*.13700391*.01438470)]:
        train=tx<16
        X=basis(tx,freq_model,rate_model)
        pred=X@np.linalg.lstsq(X[train],y[train],rcond=None)[0]
        axis.plot(230+tx,(baseline-pred)*metres_per_pixel,lw=1,label=label)
        actual=y[~train]
        coef.append([number,label,freq_model,rate_model,np.corrcoef(actual,pred[~train])[0,1],np.sqrt(np.mean((actual-pred[~train])**2))/np.std(actual)])
vaxes[0].legend(ncol=2,fontsize=7);validfig.savefig(w/'decay-validation.png',dpi=200)
pd.DataFrame(coef,columns='case oscillator frequency_Hz decay_per_s correlation rms_over_obs_std'.split()).to_csv(w/'heldout.csv',index=False)

for a in axes.flatten():a.grid(alpha=.2);a.set_xlabel('Time (s)')
fig.savefig(w/'input-response.png',dpi=180)
pd.DataFrame(rows,columns='case extraction model digitized_pga umin umax swing'.split()).to_csv(w/'peaks.csv',index=False)
pd.concat(series).to_csv(w/'response.csv.gz',index=False, float_format='%.8g',compression='gzip')
pd.DataFrame(decays,columns='case axis start end freq_Hz R2'.split()).to_csv(w/'decay.csv',index=False)

