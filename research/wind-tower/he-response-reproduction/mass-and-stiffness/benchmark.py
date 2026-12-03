from pathlib import Path
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from scipy.linalg import eigh,solve
from scipy.optimize import brentq
import pandas as pd
from matplotlib import pyplot as plt

out=Path(__file__).resolve().parent
data=out.parent/'static-dynamic'
if not data.exists():data=Path('work/he_stiff')
Mtop=446006+105520+3*41692.855
G=9.80665
table=pd.read_csv(out/'geometry.tsv',sep='\t')
heights=table.z_top_m.to_numpy()
zs=np.r_[0,np.concatenate([np.linspace(lo,hi,5)[1:] for lo,hi in zip(np.r_[0,heights[:-1]],heights)])]
lengths=np.diff(zs)
with np.load(data/'beam1.npz') as bm: K0,M0=bm['K'],bm['M']
ne=len(lengths); n=len(K0)
# Recover EI and mass/length from neighbouring translation coupling terms.
EI=np.empty(ne);mu=np.empty(ne)
for i,L in enumerate(lengths[1:],1):
    a=2*i-2
    EI[i]=-K0[a,a+2]*L**3/12
    mu[i]=M0[a,a+2]*420/(54*L)
EI[0]=EI[1];mu[0]=mu[1] # equal-length prismatic elements within first segment
# Duplicate the rotation only at 30 concrete interfaces; translations remain continuous.
joints={4*j:n+j-1 for j in range(1,31)}
N=n+len(joints); K=np.zeros((N,N));Kgeo=K.copy(); M=K.copy();J=K.copy()
for i,L in enumerate(lengths):
    ids=np.array([2*i-2, joints.get(i,2*i-1),2*i,2*i+1])
    free=ids>=0
    ix=np.ix_(ids[free],ids[free]);sel=np.ix_(free,free)
    ke=EI[i]/L**3*np.array([[12,6*L,-12,6*L],[6*L,4*L**2,-6*L,2*L**2],[-12,-6*L,12,-6*L],[6*L,2*L**2,-6*L,4*L**2]])
    me=mu[i]*L/420*np.array([[156,22*L,54,-13*L],[22*L,4*L**2,13*L,-3*L**2],[54,13*L,156,-22*L],[-13*L,-3*L**2,-22*L,4*L**2]])
    P=G*(Mtop+sum(mu[i+1:]*lengths[i+1:])+.5*mu[i]*L)
    kg=P/(30*L)*np.array([[36,3*L,-36,3*L],[3*L,4*L**2,-3*L,-L**2],[-36,-3*L,36,-3*L],[3*L,-L**2,-3*L,4*L**2]])
    K[ix]+=ke[sel]; M[ix]+=me[sel]; Kgeo[ix]+=kg[sel]
M[n-2,n-2]+=Mtop
T=np.zeros((N,n));T[:n]=np.eye(n)
for node,dof in joints.items():
    old=2*node-1;T[dof,old]=1
    v=np.zeros(N);v[old]=1;v[dof]=-1;J+=np.outer(v,v)
assert np.allclose(T.T@K@T,K0,rtol=1e-8,atol=1) and np.allclose(T.T@M@T,M0,rtol=1e-8,atol=.0001)
load=np.zeros(N);load[n-2]=1
p=np.poly1d([-.99689,3.31473,-4.57971,3.08299,.17888,0,0]);ref=p(heights/158)/p(1)
cur=pd.read_csv(data/'curve.csv');cal=cur[(cur.u>0)&(cur.u<=.5)]
kt=(cal.u@cal.F_kN)/(cal.u@cal.u)
rows=[];shapes={};forces=[]
def metrics(label,k,m,F,param):
    u=solve(k,F,assume_a='pos');kv=.001/(F@u)
    ev,vec=eigh(k,m,subset_by_index=[0,0]);f=np.sqrt(ev[0])/(2*np.pi)
    sh=vec[np.arange(6,n,8),0]/vec[n-2,0]
    shapes[label]=sh
    rows.append([label,param,kv,f,100*(f/.1361-1),(ref@sh)**2/(ref@ref)/(sh@sh),max(abs(ref-sh)),1/vec[n-2,0]**2])
    for x in [.25,.5,.75,1.0]:
        h=np.interp(x,cur.u,cur.F_kN)
        forces.append([label,x,x*kv,h,100*(x*kv/h-1)])
metrics('rigid_no_gravity',K0,M0,T.T@load,0)
kg=K0-T.T@Kgeo@T
metrics('rigid_gravity',kg,M0,T.T@load,0)
def stat(logk):
    return .001/(load@solve(K-Kgeo+10**logk*J,load,assume_a='pos'))
lo=13
while stat(lo)>kt:lo-=.25
krot=10**brentq(lambda x: stat(x)-kt,lo,14)
metrics('joint_static_fit',K-Kgeo+krot*J,M,load,krot)
np.savetxt(out/'joint_mode.csv',np.column_stack([heights,ref,*shapes.values()]),delimiter=',',comments='',header='height_m,He,'+','.join(shapes))
res=pd.DataFrame(rows,columns='model joint_Nm_per_rad lateral_kN_m f1_Hz f1_error_pct MAC max_shape_error modal_mass_kg'.split())
print(res.to_string(index=False));res.to_csv(out/'models.csv',index=False)
pr=pd.DataFrame(forces,columns='model displacement_m predicted_kN He_digitized_kN error_pct'.split())
print(pr.tail(4));pr.to_csv(out/'forces.csv',index=False)
fig,ax=plt.subplots(1,2,figsize=(8,3.6),layout='constrained');ax[0].plot(cur.u,cur.F_kN,'k.',ms=2,label='He, Fig. 4-8');ax[1].plot(ref,heights,'k.',label='He, Eq. 3.24')
for row in res.itertuples():
    x=np.linspace(0,1,50);ax[0].plot(x,x*row.lateral_kN_m,label=row.model);ax[1].plot(shapes[row.model],heights)
ax[0].set(xlim=(0,1),ylim=(0,1050),xlabel='Tower-top displacement (m)',ylabel='Horizontal load (kN)')
ax[1].set(xlabel='Normalized horizontal displacement',ylabel='Elevation (m)')
ax[0].legend(fontsize=7);ax[1].legend(fontsize=7)
fig.savefig(out/'benchmark.png',dpi=180)

from scipy.signal import cont2discrete,ss2tf,lfilter
from scipy.optimize import brentq
# Test a competing equally well calibrated model with intact joints.
lred=T.T@load
def field_stiffness(alpha):
    ktan=alpha*K0-T.T@Kgeo@T
    return .001/(lred@solve(ktan,lred,assume_a='pos'))-kt
alpha=brentq(field_stiffness,.4,1.)
metrics('continuous_static_fit',alpha*K0-T.T@Kgeo@T,M0,lred,alpha)
print('continuous competitor',rows[-1])
pd.DataFrame([rows[-1]],columns=res.columns).rename(columns={'joint_Nm_per_rad':'EI_multiplier'}).to_csv(out/'alternative.csv',index=False)
seis=[];sens=[]
for cutoff in [.25,.5,.75,1.]:
    d=cur[(cur.u>0)&(cur.u<=cutoff)]
    stiff=d.u@d.F_kN/(d.u@d.u)
    sj=10**brentq(lambda x:stat(x)-stiff,lo,14)
    vals=eigh(K-Kgeo+sj*J,M,subset_by_index=[0,0],eigvals_only=True)
    sens.append([cutoff,stiff,sj,np.sqrt(vals[0])/(2*np.pi)])
pd.DataFrame(sens,columns='calibration_limit_m k_kN_m spring_Nm_rad predicted_Hz'.split()).to_csv(out/'sensitivity.csv',index=False)
evals,V=eigh(K-Kgeo+krot*J,M,subset_by_index=[0,29])
r=np.zeros(N);r[:n:2]=1
base=M@r
# Include M_free,fixed times the unit ground translation at the clamped base.
base[:2]+=mu[0]*lengths[0]/420*np.array([54,-13*lengths[0]])
gamma=V.T@base
dt=.02
for rid in (157,158,202,203):
    lines=(data/f'rec{rid}').read_text().splitlines();count=int(lines[15].split()[0]);v=np.fromstring(' '.join(lines[45:45+(count+9)//10]),sep=' ')
    assert len(v)==count
    ag=np.r_[3.1*v[:951]/max(abs(v)),np.zeros(4050)]
    u=np.zeros(len(ag))
    for rad,group,obs in zip(np.sqrt(evals),gamma,V[n-2]):
        A=np.array([[0,1],[-rad**2,-2*.01438470*rad]])
        a,b,c,d,_=cont2discrete((A,np.array([[0.],[-group]]),np.array([[1.,0.]]),np.zeros((1,1))),dt,method='foh')
        num,den=ss2tf(a,b,c,d);u+=obs*lfilter(num[0],den,ag)
    seis.append([rid,max(abs(ag)),min(u),max(u),np.ptp(u)])
pd.DataFrame(seis,columns='record segment_PGA min_m max_m swing_m'.split()).to_csv(out/'earthquake.csv',index=False)
print(sens,seis)
