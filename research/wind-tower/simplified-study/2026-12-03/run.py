"""python run.py R56.zip V2_directory joint_directory"""
from pathlib import Path
import os,sys,time,json
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,pandas as pd
from scipy.linalg import eigh
out=Path(__file__).resolve().parent;v2=Path(sys.argv[2]);joint=Path(sys.argv[3])
s={'__file__':str(v2/'study.py')};src=(v2/'study.py').read_text(encoding='utf8');exec(src[:src.index('dt=.005; orders=')],s)
z=np.load(joint/'section_modes.npz');B=z['modal_chords'];ch=z['ends'][:,1]-z['ends'][:,0];L=np.linalg.norm(ch,axis=1);u=ch/L[:,None];ax=np.einsum('msd,sd->ms',B,u)
om=s['omega'];E=195e9;da=.00112-.00014;dp=39.75355895461417e6/36-z['base_S11']*.00014
assert np.allclose(z['frequencies']*2*np.pi,om)
D=(ax*(E*da/L))@ax.T;P=B-ax[:,:,None]*u
G=np.einsum('isd,jsd,s->ij',P,P,dp/L);mass=np.einsum('isd,jsd,s->ij',B,B,7850*da*L/3)
dg=np.einsum('isd,s->id',B,7850*da*L/2)[:,[0,2]]
xi=float(sys.argv[4]) if len(sys.argv)>4 else .01
delay=float(sys.argv[5]) if len(sys.argv)>5 else 30.
if len(sys.argv)>4:
 out=out/('damping_%g_onset_%g'%(xi,delay));out.mkdir(exist_ok=True)
branches=[('R57',30),('BF8',30),('BF8',20),('BF8',10)]
if len(sys.argv)>6 and sys.argv[6]=='ablate':
 out=out/'ablation';out.mkdir(exist_ok=True);branches=[('area_mass',30),('tension',30)]
rows=[];modes=[];tests=[];dt=.005
for branch,n in branches:
 tic=time.perf_counter();design=branch=='BF8';area=branch in ('BF8','area_mass');tension=branch in ('BF8','tension')
 K=np.diag(om[:n]**2)+(area*D+tension*G)[:n,:n];M=np.eye(n)+area*mass[:n,:n]
 lam,V=eigh(K,M);freq=np.sqrt(lam);assert min(lam)>0
 gamma=V.T@(s['gamma']+area*dg)[:n];shape=V.T@s['top'][:n];strand=V.T@ax[:n]/L
 for j,f in enumerate(freq):modes.append([branch,n,j+1,f/(2*np.pi)])
 def solve(t,F,ag):
  y=np.zeros((len(t),40));y[:,2:4]=ag
  for j,w in enumerate(freq):
   p=F[j];q,vel=s['state'](p,w,xi,dt).T
   y[:,:2]+=q[:,None]*shape[j];y[:,2:4]+=(p-w*w*q-2*xi*w*vel)[:,None]*shape[j];y[:,4:]+=q[:,None]*strand[j]*195000
  return y
 hist={};inputf={}
 def save(w,e,y,i,secs):
  mag=np.linalg.norm(y[i:,:2],axis=1);acc=np.linalg.norm(y[i:,2:4],axis=1)
  rows.append([branch,n,w,e,len(y),i*dt,mag.max(),acc.max(),np.max(y[i:,4:]),secs])
 for key in [*s['wind'],*s['quake']]:
  start=time.perf_counter();wind=key in s['wind'];t,values=(s['wind'][key] if wind else s['quake'][key])[:2]
  tt=np.arange(round(t[-1]/dt)+1)*dt;ag=np.zeros((len(tt),2)) if wind else values.T
  F=V.T@np.stack([np.interp(tt,t,v) for v in values[:n]]) if wind else -gamma@ag.T
  hist[key]=solve(tt,F,ag);inputf[key]=F;save(key if wind else '-', '-' if wind else key,hist[key],0,time.perf_counter()-start)
 for w in s['wind']:
  for e in s['quake']:
   start=time.perf_counter();k=round(delay/dt);end=k+len(hist[e]);y=hist[w][:end].copy();y[k:]+=hist[e];save(w,e,y,k,time.perf_counter()-start)
   if design and n==30 and e=='EQ05' and w=='1ETM':
    F=inputf[w][:,:end].copy();F[:,k:]+=inputf[e];ag=np.zeros((end,2));ag[k:]=s['quake'][e][1].T
    direct=solve(np.arange(end)*dt,F,ag);err=np.max(abs(direct-y),axis=0)/np.maximum(1e-8,np.max(abs(y),axis=0));assert max(err)<1e-6;tests.append(dict(direct_error=float(max(err))))
 tests.append(dict(branch=branch,n=n,seconds=time.perf_counter()-tic,eigen_residual=float(np.linalg.norm(K@V-(M@V)*lam)/np.linalg.norm(K@V))))
pd.DataFrame(rows,columns='branch modes wind eq npts window_start_s U_m A_ms2 tendon_delta_MPa wall_s'.split()).to_csv(out/'cases.csv',index=False)
pd.DataFrame(modes,columns=['branch','modes','order','Hz']).to_csv(out/'modes.csv',index=False)
(out/'checks.json').write_text(json.dumps(dict(checks=tests,inputs=s['inputs']),indent=2))
