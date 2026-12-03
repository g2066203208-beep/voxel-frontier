from pathlib import Path
import sys,time,json,argparse
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,pandas as pd
from scipy.linalg import eigh
from scipy.signal import lfilter,ss2tf,cont2discrete
cli=argparse.ArgumentParser();cli.add_argument('--damping',type=float,default=.01);cli.add_argument('--onset',type=float,default=30);opt=cli.parse_args()
w=Path('work/v17')
if (opt.damping,opt.onset)!=(.01,30):w=w/f'damping{opt.damping}_onset{opt.onset:g}';w.mkdir(exist_ok=True)
src=Path('outputs/整塔简化研究_V2/study.py')
sys.argv=[str(src),str(next(Path('D:/浏览器下载').glob('R56_ALL_CASES_DELIVERY.zip')))]
s={'__file__':str(src)};exec(src.read_text(encoding='utf8').split('dt=.005; orders=')[0],s)
z=np.load('outputs/混塔局部传力核验/section_modes.npz');B=z['modal_chords'];ch=np.diff(z['ends'],axis=1)[:,0];L=np.linalg.norm(ch,axis=1);u=ch/L[:,None];ax=np.einsum('msd,sd->ms',B,u);P=B-ax[:,:,None]*u
dt=.005;xi=opt.damping;delay=opt.onset;Ftotal=39.75355895461417e6;rows=[];checks=[]
for n in [6,7,8,9,10]:
 start=time.monotonic();area=n*.00014;da=area-.00014
 K=np.diag(s['omega']**2)+(ax*(195e9*da/L))@ax.T+np.einsum('isd,jsd,s->ij',P,P,(Ftotal/36-z['base_S11']*.00014)/L)
 M=np.eye(30)+np.einsum('isd,jsd,s->ij',B,B,7850*da*L/3)
 lam,V=eigh(K,M);assert min(lam)>0
 gamma=V.T@(s['gamma']+np.einsum('isd,s->id',B,7850*da*L/2)[:,[0,2]]);shape=V.T@s['top'];ss=V.T@ax/L*195000
 def calculate(t,force,ag):
  eq=force-gamma@ag.T; y=np.column_stack((np.zeros_like(ag),ag,np.zeros((len(t),36))))
  for j,frequency in enumerate(np.sqrt(lam)):
   q,v=s['state'](eq[j],frequency,xi,dt).T
   y[:,:2]+=q[:,None]*shape[j];y[:,2:4]+=(eq[j]-lam[j]*q-2*xi*frequency*v)[:,None]*shape[j];y[:,4:]+=q[:,None]*ss[j]
  return y
 h={};inputs={}
 for k in [*s['wind'],*s['quake']]:
  wind=k in s['wind'];t0,values=(s['wind'][k] if wind else s['quake'][k])[:2];t=np.arange(round(t0[-1]/dt)+1)*dt
  force=V.T@np.stack([np.interp(t,t0,v) for v in values]) if wind else np.zeros((30,len(t)))
  ag=np.zeros((len(t),2)) if wind else values.T
  h[k]=calculate(t,force,ag);inputs[k]=(force,ag)
 def metrics(y):return np.array([np.hypot(*y[:,:2].T).max(),np.hypot(*y[:,2:4].T).max(),y[:,4:].max()])
 for wind in s['wind']:
  for eq in s['quake']:
   tick=round(delay/dt);end=tick+len(h[eq]);y=h[wind][tick:end]+h[eq];m=metrics(y);rows.append([n,wind,eq,*m])
   if opt.damping==.01 and wind=='1ETM' and eq in ['EQ04','EQ05']:
    # Independent trapezoidal (average-acceleration Newmark) integration with half step, combined forces, no superposition.
    force=inputs[wind][0][:,:end].copy();ag=np.zeros((end,2));ag[tick:]=inputs[eq][1];forces=force-gamma@ag.T;times=np.arange(end)*dt;fine=np.arange(2*end-1)*dt/2
    h2=np.column_stack((np.zeros_like(ag),ag,np.zeros((end,36))))
    for j,freq in enumerate(np.sqrt(lam)):
     loads=np.interp(fine,times,forces[j]);A=np.array([[0,1],[-lam[j],-2*xi*freq]]);I=np.eye(2);T=np.linalg.solve(I-dt*A/4,I+dt*A/4);c=np.linalg.solve(I-dt*A/4,[0,dt/4]);den=[1,-np.trace(T),np.linalg.det(T)]
     summed=loads[1:]+loads[:-1];states=[]
     for k in [0,1]:
      other=1-k;states.append(np.r_[0,lfilter([c[k],T[k,other]*c[other]-T[other,other]*c[k]],den,summed)][::2])
     q,v=states;h2[:,:2]+=q[:,None]*shape[j];h2[:,2:4]+=(forces[j]-lam[j]*q-2*xi*freq*v)[:,None]*shape[j];h2[:,4:]+=q[:,None]*ss[j]
    checks.append([n,wind,eq,*metrics(h2[tick:]),*list(100*(metrics(h2[tick:])/m-1))])
 print(n,time.monotonic()-start,flush=True)
d=pd.DataFrame(rows,columns=['strands','wind','eq','U_m','A_ms2','delta_MPa']);d.to_csv(w/'cases.csv',index=False);pd.DataFrame(checks,columns=['strands','wind','eq','U_m','A_ms2','delta_MPa','du_pct','da_pct','ds_pct']).to_csv(w/'independent.csv',index=False)
g=d.groupby('strands').max(numeric_only=True);g['mass_t']=g.index*.00014*7850*L.sum()/1000;g['effective_MPa']=Ftotal/36/(.00014*g.index)/1e6;g['peak_total_MPa']=g.effective_MPa+g.delta_MPa
ref=pd.read_csv('outputs/简化论文定稿审阅/cases.csv').query("branch=='BF8' and modes==30 and wind!='-' and eq!='-'").sort_values(['wind','eq']);assert (xi,delay)!=(.01,30) or np.allclose(ref[['U_m','A_ms2','tendon_delta_MPa']],d[d.strands==8].sort_values(['wind','eq'])[['U_m','A_ms2','delta_MPa']],rtol=1e-8)
g.to_csv(w/'designs.csv');print(g)

