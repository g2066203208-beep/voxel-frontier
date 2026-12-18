"""Earthquake scenario and BF8 response calculation for issue 52 (SI units)."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
from pathlib import Path
from hashlib import sha256
import sys, zipfile, re, csv, json
import numpy as np
from scipy.linalg import expm,eigh
from scipy.signal import lfilter,lsim
from scipy.optimize import lsq_linear
from scipy.spatial import ConvexHull
from scipy import __version__ as scipyver

out=Path(__file__).resolve().parent
# quake = directory containing the asset ZIP, seismic-fit/, seismic-inp/, time-domain/ as in README.
quake,rom=map(Path,sys.argv[1:3])
arch=quake/'higher-seismic-candidate-INPs.zip'
def sha(p):
    with p.open('rb') as f: return __import__('hashlib').file_digest(f,'sha256').hexdigest()
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(p,rows):
    with (out/p).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
verification=json.loads((quake/'time-domain/verification.json').read_text())
source={'archive':sha(arch)}
assert source['archive']=='506359994e97fa3615a6e7d6883396d136fc3076f6a68314f6be4f9c2051a6a6'
for p in ['participation.txt','simple_modes.npz','section_modes.npz']:
    source[p]=sha(rom/p)
    assert source[p]==verification['rom_input_sha256']['inputs/'+p]
for p in ['seismic-inp/receipt.json','seismic-fit/fit_cases.csv','time-domain/combined_cases.csv','time-domain/verification.json']:
    source[p]=sha(quake/p)
assert source['seismic-inp/receipt.json']==verification['candidate_input_sha256']
pack=zipfile.ZipFile(arch)
rec={r['case']:r for r in json.loads(pack.read('receipt.json'))['records'] if r['scenario']=='K4_CAP5'}
assert sha256(pack.read('receipt.json')).hexdigest()==source['seismic-inp/receipt.json']
def load(k):
    b=pack.read('K4_CAP5/R57_K4_CAP5_'+k+'.inp')
    assert sha256(b).hexdigest()==rec[k]['new_inp_sha256']
    a={}
    for m in re.finditer(rb'^\*Amplitude, name=([^,\r\n]+)[^\n]*\n([^*]+)',b,re.I|re.M):
        t=np.fromstring(b','.join(x.rstrip().rstrip(b',') for x in m[2].strip().splitlines()),sep=',').reshape(-1,2)
        assert np.all(np.diff(t[:,0])>0) and np.isfinite(t).all()
        a[m[1].decode()]=t
    return a
# Equivalent forcing update by the exact first-order hold map as in study.py
def state(force,w,xi,dt):
    G=np.array([[0,1,0,0],[-w*w,-2*xi*w,1,0],[0,0,0,1],[0,0,0,0]])
    E=expm(dt*G);T=E[:2,:2];b1=E[:2,3]/dt;b0=E[:2,2]-b1
    d=force[1:,None]*b1+force[:-1,None]*b0
    x=np.zeros((len(force),2))
    for j in (0,1):
        k=1-j;y=d[:,j].copy();y[1:]+=T[j,k]*d[:-1,k]-T[k,k]*d[:-1,j]
        x[1:,j]=lfilter([1],[1,-np.trace(T),np.linalg.det(T)],y)
    return x
dt=.005
m=np.load(rom/'simple_modes.npz')
z=np.load(rom/'section_modes.npz')
omega=2*np.pi*m['freq']
B=z['modal_chords'];ch=z['ends'][:,1]-z['ends'][:,0];L=np.linalg.norm(ch,axis=1)
u=ch/L[:,None];ax=np.einsum('msd,sd->ms',B,u);P=B-ax[:,:,None]*u
assert np.allclose(z['frequencies']*2*np.pi,omega)
da=.00112-.00014;dp=39.75355895461417e6/36-z['base_S11']*.00014
K=np.diag(omega**2)+(ax*(195e9*da/L))@ax.T+np.einsum('isd,jsd,s->ij',P,P,dp/L)
M=np.eye(30)+np.einsum('isd,jsd,s->ij',B,B,7850*da*L/3)
lam,V=eigh(K,M);freq=np.sqrt(lam);assert min(lam)>0
gamma=V.T@(np.loadtxt(rom/'participation.txt')[:,[0,2]]+np.einsum('isd,s->id',B,7850*da*L/2)[:,[0,2]])
shape=V.T@m['top'][:,[0,2]].astype(float);strand=V.T@ax/L*195000
T1,T2=2*np.pi/freq[:2]
assert abs(1/T1-verification['first_frequency_Hz'])<1e-10
print('BF8 periods',2*np.pi/freq[:6])
EQ=sorted(k for k in rec if k.startswith('EQ'))
metadata={r['record']:r for r in read(quake/'seismic-fit/fit_cases.csv') if r['scenario']=='K4_CAP5'}
assert len(EQ)==7 and set(EQ)==set(metadata)
for k in EQ:
    assert abs(float(metadata[k]['candidate_raw_scale'])-rec[k]['candidate_raw_scale'])<1e-12
raw={}
for eq in EQ:
    a=load(eq)
    x,z0=a['EQ_X_EAST_SI'],a['EQ_Z_MINUS_NORTH_SI']
    assert np.array_equal(x[:,0],z0[:,0]) and np.allclose(x[:,0],np.arange(len(x))*dt)
    raw[eq]=np.column_stack((x[:,1],z0[:,1]))/rec[eq]['candidate_raw_scale']
# research extensions after six seconds, p=2 constant pseudo-displacement, p=1 constant pseudo-velocity
def target(T,amax,tg,p=2):
    t=np.minimum(T,6.)
    b=np.select([t<.1,t<=tg,t<=5*tg],[.45+5.5*t,1,(tg/np.maximum(t,.1))**.9],5**(-.9)-.02*(t-5*tg))
    return b*amax*9.81*(6/np.maximum(T,6.))**p
periods=np.unique(np.r_[np.round(np.geomspace(.1,9,66),6),0.,.05,.1,.2,.35,.4,.5,1.,1.75,2.,3.,4.,5.,6.,T1,T2,7.,8.,9.])
angles=np.deg2rad(np.arange(180))
directions=np.vstack((np.cos(angles),np.sin(angles)))
def psa(a,T):
    if T==0:y=a
    else:
        w=2*np.pi/T
        y=np.column_stack([state(-v,w,.05,dt)[:,0]*w**2 for v in np.pad(a,((0,round(2*T/dt)),(0,0))).T])
    # Support maxima over the hull equal those of the full set of time samples.
    polygon=y[ConvexHull(y).vertices]
    r=np.abs(polygon@directions).max(axis=0)
    return [r[0],r[90],np.median(r)]
all_psa=np.array([[psa(raw[eq],t) for eq in EQ] for t in periods])
R=all_psa[:,:,2]
def fit(tar,cap=5):
    w=np.where((periods>=5)&(periods<=8),1.8,1.)
    w[periods==0]=2.0
    mat=R/7/tar[:,None]
    return lsq_linear(mat*w[:,None],w,bounds=(.5,cap)).x

scenarios=[]
spectra=[]
audit=[]
sources=[]
target_ratio=[]
i1=np.argmin(abs(periods-T1))
for j,eq in enumerate(EQ):
    md=metadata[eq]
    sources.append(dict(eq=eq,event=md['event'],station=md['station'],samples=len(raw[eq]),dt=dt,
                        source_deck='K4_CAP5/R57_K4_CAP5_'+eq+'.inp',deck_SHA256=rec[eq]['new_inp_sha256'],
                        K4_from_raw=rec[eq]['candidate_raw_scale'],PGAx_m_s2=all_psa[0,j,0],PGAz_m_s2=all_psa[0,j,1],
                        correlation=np.corrcoef(raw[eq].T)[0,1]))
    for T,v in zip(periods,all_psa[:,j,:]):
        audit.append(dict(eq=eq,T_s=T,PSA_X=v[0],PSA_Z=v[1],RotD50=v[2]))
write('raw_spectra.csv',audit)
write('records.csv',sources)
for degree,g,alphas in [(6,.05,[.04,.12,.28]),(7,.10,[.08,.23,.50]),(8,.20,[.16,.45,.90])]:
    for (level,amax) in zip(['F','D','R'],alphas):
        code=f'I{degree}{level}'
        tg=.4 if level=='R' else .35
        tar=target(periods,amax,tg)
        alt=target(periods,amax,tg,p=1)
        f=fit(tar)
        fitted=R@f/len(f)
        err=fitted/tar-1
        scenarios.append(dict(scenario=code,degree=degree,design_basic_g=g,level=level,site='II',group=1,tg_s=tg,alpha_max=amax,
                   target_at_6=target(6.,amax,tg),T1_s=T1,CD_at_T1=tar[i1],CV_at_T1=alt[i1],
                   upper_at_T1=R[i1].mean()*5.,upper_over_CD_T1=R[i1].mean()*5/tar[i1],
                   fit_rel_err_at_T1=err[i1],fit_rms=np.mean(err**2)**.5,fit_max_abs_err=np.max(abs(err)),
                   **{eq:fac for eq,fac in zip(EQ,f)}))
        for t,d,v,b,e in zip(periods,tar,alt,fitted,err):
            spectra.append(dict(scenario=code,T_s=t,extension=t>6,CD_target=d,CV_target=v,fit_mean=b,rel_err_CD=e))
        for branch,ta in [('CD',tar),('CV',alt)]:
            for j,eq in enumerate(EQ):
                mult=ta[i1]/R[i1,j]
                target_ratio.append(dict(scenario=code,branch=branch,eq=eq,raw_scale=mult,
                           K4_multiplier=mult/rec[eq]['candidate_raw_scale'],inside_research_bounds=.5<=mult<=5.,
                           at_zero_over_target=mult*R[0,j]/ta[0],at_Tg_over_target=(mult*R[periods==tg,j]/ta[periods==tg]).item(),
                           at_T2_over_target=(mult*R[periods==T2,j]/ta[periods==T2]).item()))
write('site.csv',scenarios);write('targets.csv',spectra);write('anchors.csv',target_ratio)
for r in target_ratio:
    if r['scenario']=='I7R' and r['eq']=='EQ07':print(r)
# Reconstruct archived 11.4 m/s 1ETM modal forcing. Discard the EQ04 channels from this source file.
wind='1ETM'
wk=wind+'_EQ04'
a=load(wk)
assert len(a)==152
wtime=a[m['names'][0]][:,0]
assert len(wtime)==12000 and all(np.array_equal(wtime,a[k][:,0]) for k in m['names'])
wm=m['coeff']@np.stack([a[k][:,1] for k in m['names']]);del a
onset=30;shift=round(onset/dt);eq='EQ07';n=len(raw[eq])
wt=np.arange(n+shift)*dt
wf=V.T@np.stack([np.interp(wt,wtime,p) for p in wm])
def solve(F,ag,xi,direct=False,x0=None):
    y=np.zeros((len(ag),40));y[:,2:4]=ag
    ends=[]
    for j,w in enumerate(freq):
        if direct:
            _,x,_=lsim(([[0,1],[-w*w,-2*xi*w]],[[0],[1]],np.eye(2),[[0],[0]]),U=F[j],T=np.arange(len(ag))*dt,X0=x0[j])
        else:
            x=state(F[j],w,xi,dt)
        ends.append(x[shift])
        q,v=x.T
        y[:,:2]+=q[:,None]*shape[j]
        y[:,2:4]+=(F[j]-w*w*q-2*xi*w*v)[:,None]*shape[j]
        y[:,4:]+=q[:,None]*strand[j]
    return y,np.array(ends)
def peaks(y):
    return np.column_stack((np.linalg.norm(y[:,:2],axis=1),np.linalg.norm(y[:,2:4],axis=1),y[:,4:].max(axis=1)))
def compare(x,y):return np.max(np.abs(x-y)/np.maximum(np.abs(y),1e-8))
cases=[];checks=[];histories={}
def run(y,yy,ag,xi,branch,scale):
    p,pw,pe=map(peaks,(y+yy,y,yy))
    c=p.max(axis=0)
    cp=onset+p.argmax(axis=0)*dt
    bw=pw.max(axis=0);be=pe.max(axis=0)
    row=dict(scenario='I7R',source='EQ07',method=branch,raw_scale=scale,wind=wind,wind_m_s=11.4,damping=xi,
             start_s=onset,end_s=wt[-1],U_m=c[0],A_ms2=c[1],tendon_delta_MPa=c[2],U_time_s=cp[0],A_time_s=cp[1],
             tendon_time_s=cp[2],wind_U_m=bw[0],wind_A_ms2=bw[1],wind_tendon_delta_MPa=bw[2],eq_U_m=be[0],
             eq_A_ms2=be[1],eq_tendon_delta_MPa=be[2],PGAx_m_s2=abs(ag[:,0]).max(),PGAz_m_s2=abs(ag[:,1]).max())
    print(row)
    cases.append(row)
    if xi==.01:
        histories[branch]=np.column_stack((ag,y[:,:4],yy[:,:4],p))
for xi in (.01,.02):
    wall,x0=solve(wf,np.zeros((len(wt),2)),xi)
    y=wall[shift:]
    yy,_=solve(-gamma@raw[eq].T,raw[eq],xi)
    ref=next(r for r in read(quake/'time-domain/combined_cases.csv') if r['scenario']=='K4_CAP5' and r['wind']==wind and r['eq']==eq and float(r['onset_s'])==onset and float(r['damping'])==xi)
    refp=np.array([float(ref[k]) for k in ('U_m','A_ms2','tendon_delta_MPa')])
    err=compare(peaks(y+rec[eq]['candidate_raw_scale']*yy).max(axis=0),refp)
    assert err<1e-7,err
    checks.append(dict(kind='archived_K4_peak_agreement',xi=xi,max_rel=err))
    for rr in target_ratio:
        if rr['scenario']!='I7R' or rr['eq']!=eq:continue
        assert rr['inside_research_bounds']
        mult=rr['raw_scale'];ag=raw[eq]*mult
        run(y,yy*mult,ag,xi,'T1_'+rr['branch'],mult)
        if rr['branch']=='CD' and xi==.01:
            yd,_=solve(wf[:,shift:]-gamma@ag.T,ag,xi,direct=True,x0=x0)
            err=np.max(np.max(np.abs(yd-y-yy*mult),axis=0)/np.maximum(np.max(abs(yd),axis=0),1e-8))
            assert err<1e-7,err
            checks.append(dict(kind='direct_simultaneous_40_channel_check',xi=xi,max_rel=err))
write('combined.csv',cases)
# Compact extracts at 1 s intervals, both ends and exact peak times, for text-only readers.
cuts=[]
for row in cases:
    if row['damping']!=.01: continue
    h=histories[row['method']]
    take=np.unique(np.r_[np.arange(0,n,round(1/dt)),h[:,-3:].argmax(axis=0),n-1])
    for j in take:
        cuts.append(dict(method=row['method'],t_s=wt[j+shift],Ax_ground=h[j,0],Az_ground=h[j,1],
                    wind_U=np.linalg.norm(h[j,2:4]),wind_A=np.linalg.norm(h[j,4:6]),
                    eq_U=np.linalg.norm(h[j,6:8]),eq_A=np.linalg.norm(h[j,8:10]),
                    combined_U=h[j,10],combined_A=h[j,11],tendon_delta_MPa=h[j,12]))
write('extract.csv',cuts)
np.savez_compressed(out/'histories.npz',t_s=wt[shift:],**histories)
verification=dict(source_sha256=source,model='BF8',periods_s=(2*np.pi/freq).tolist(),checks=checks,abaqus=False,wind_deck_sha256=rec[wk]['new_inp_sha256'],
                  numpy=np.__version__,scipy=scipyver,script_sha256=sha(Path(__file__)))
(out/'verification.json').write_text(json.dumps(verification,indent=2)+'\n')
print(checks)
