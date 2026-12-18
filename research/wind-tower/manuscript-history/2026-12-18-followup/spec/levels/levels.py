"""Three design-level intensities via one pair of linear response bases. Adapted from ../scenario.py."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
from pathlib import Path
from hashlib import sha256
import sys, zipfile, re, csv, json
import numpy as np
from scipy.linalg import expm,eigh
from scipy.signal import lfilter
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
src=out.parent
for f in ['histories.npz','site.csv','anchors.csv','raw_spectra.csv','targets.csv','combined.csv','verification.json']:
    source['../'+f]=sha(src/f)
assert source['../histories.npz']==json.loads((src/'readback.json').read_text())['histories_sha256']
A={r['scenario']:r for r in read(src/'anchors.csv') if r['branch']=='CD' and r['eq']=='EQ07'}
S={r['scenario']:r for r in read(src/'site.csv')}
data=np.load(src/'histories.npz')
t=data['t_s']; h=data['T1_CD']
assert len(t)==49800 and np.allclose(t,30+np.arange(len(t))*dt)
ref=float(A['I7R']['raw_scale'])
# Use the existing step histories for U,A. The archived maximum stress channel does
# not identify each of 36 strands. Recover their two linear bases exactly once.
wind=load('1ETM_EQ04')
wtime=wind[m['names'][0]][:,0]
assert len(wind)==152 and len(wtime)==12000 and all(np.array_equal(wtime,wind[k][:,0]) for k in m['names'])
wm=m['coeff']@np.stack([wind[k][:,1] for k in m['names']]);del wind
shift=round(t[0]/dt)
full_t=np.arange(len(t)+shift)*dt
wf=V.T@np.stack([np.interp(full_t,wtime,p) for p in wm])
ef=-gamma@h[:,:2].T
# One batch of modal filter responses per input, no integration in scenario loop.
Qw=np.stack([state(F,om,.01,dt)[shift:,0] for F,om in zip(wf,freq)],axis=1)
Qe=np.stack([state(F,om,.01,dt)[:,0] for F,om in zip(ef,freq)],axis=1)
W=Qw@strand;E=Qe@strand
uw_error=abs(Qw@shape-h[:,2:4]).max()
ue_error=abs(Qe@shape-h[:,6:8]).max()
assert max(uw_error,ue_error)<1e-8
def check_base(hh,ratio):
    err=abs((W+E*ratio).max(axis=1)-hh[:,12]).max()
    assert err<1e-7
    return err
es1=check_base(h,1.)
es2=check_base(data['T1_CV'],float(read(src/'combined.csv')[1]['raw_scale'])/ref)
def measure(key,case,k,y,stress):
    peaks=np.column_stack((np.linalg.norm(y[:,:2],axis=1),np.linalg.norm(y[:,2:],axis=1),stress.max(axis=1)))
    iu,ia,ist=peaks.argmax(axis=0)
    u,a,s=peaks.max(axis=0)
    j=stress[ist].argmax()
    p,q=z['pairs'][j]
    return dict(scenario=key,case=case,raw_scale=k,start_s=t[0],end_s=t[-1],U_m=u,U_time_s=t[iu],A_ms2=a,A_time_s=t[ia],
                tendon_delta_MPa=s,tendon_time_s=t[ist],tendon_1based=j+1,ROM_label=z['labels'][j],pair_start=p,pair_end=q,
                wind_contribution_MPa=W[ist,j] if case!='EQ07' else 0,eq_contribution_MPa=E[ist,j]*k/ref)
rows=[measure('wind','1ETM',0,h[:,2:6],W)]
demand=[];profiles=[]
R=np.array([[float(r['T_s']),float(r['RotD50'])] for r in read(src/'raw_spectra.csv') if r['eq']=='EQ07'])
for key in ['I6D','I7D','I8D','I7R']:
    r=A[key]; ss=S[key];k=float(r['raw_scale']); ratio=k/ref
    assert .5<=k<=5 and r['inside_research_bounds']=='True'
    eq=h[:,6:10]*ratio
    stress=E*ratio
    rows.extend((measure(key,'EQ07',k,eq,stress),measure(key,'1ETM+EQ07',k,h[:,2:6]+eq,W+stress)))
    tg=float(ss['tg_s'])
    target=np.array([[float(s['T_s']),float(s['CD_target'])] for s in read(src/'targets.csv') if s['scenario']==key])
    assert np.array_equal(target[:,0],R[:,0])
    fit=R[:,1]*k
    error=fit/target[:,1]-1.
    ix=[np.argmin(abs(R[:,0]-x)) for x in [0,tg,T1,T2]]
    assert abs(error[ix[2]])<1e-10
    demand.append(dict(scenario=key,basic_g=ss['design_basic_g'],alpha_max=ss['alpha_max'],Tg_s=tg,
                   T1_s=T1,target_T1_ms2=target[ix[2],1],scaled_T1_ms2=fit[ix[2]],raw_scale=k,relative_to_I7R=ratio,
                   PGA_X_ms2=abs(h[:,0]).max()*ratio,PGA_Z_ms2=abs(h[:,1]).max()*ratio,
                   target_Tg_ms2=target[ix[1],1],scaled_Tg_ms2=fit[ix[1]],
                   **{name:error[i] for name,i in zip(['err_zero','err_Tg','err_T1','err_T2'],ix)},
                   error_RMS=np.mean(error**2)**.5,max_abs_error=np.max(abs(error))))
    for (T,tar),fitval,err in zip(target,fit,error):
        profiles.append(dict(scenario=key,period_s=T,target=tar,EQ07_RotD50=fitval,rel_error=err))
old=read(src/'combined.csv')[0]
for k in ['U_m','A_ms2','tendon_delta_MPa']:
    assert abs(rows[-1][k]-float(old[k]))<1e-7 and abs(rows[-2][k]-float(old['eq_'+k]))<1e-7
    assert abs(rows[0][k]-float(old['wind_'+k]))<1e-7
for r in rows:
    assert abs(r['wind_contribution_MPa']+r['eq_contribution_MPa']-r['tendon_delta_MPa'])<1e-8
print(rows)
write('peaks.csv',rows)
write('demand.csv',demand)
write('errors.csv',profiles)
checks=dict(archive_and_input_sha256=source,step_s=dt,xi=.01,modes=30,wind='1ETM 11.4 m/s',eq='EQ07 NNZ',new_cases=6,
            basis_wind_displacement_max_diff_m=uw_error,basis_eq_displacement_max_diff_m=ue_error,
            I7R_CD_envelope_max_diff_MPa=es1,I7R_CV_envelope_max_diff_MPa=es2,
            abaqus_invoked=False,script_sha256=sha(Path(__file__)))
(out/'readback.json').write_bytes((json.dumps(checks,indent=2)+'\n').encode())
