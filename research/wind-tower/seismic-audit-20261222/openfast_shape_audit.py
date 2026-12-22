import numpy as np,re
from scipy.linalg import eigh,solve
from pathlib import Path
from numpy.polynomial.legendre import leggauss
from scipy.integrate import cumulative_trapezoid
L=158.; mt=676753.25; g=9.81
def read(path):
 s=Path(path).read_text().splitlines(); p=[]
 for l in s:
  try:
   a=[float(v) for v in l.split()]
   if len(a)==10:p.append(a)
  except:pass
 data=np.array(p);sh=[]
 for m in (1,2):
  sh.append(np.array([float(re.search(r'^\s*([+-]?[\d.eE+-]+)\s+TwFAM%dSh\(%d\)'%(m,k), '\n'.join(s),re.M).group(1)) for k in range(2,7)]))
 return data,np.array(sh).T
def audit(path):
 d,orig=read(path); z=d[:,0]*L
 bounds=np.r_[0,(z[1:-1:2]+z[2::2])/2,L]
 x=np.unique(np.concatenate([np.linspace(a,b,5) for a,b in zip(bounds[:-1],bounds[1:])]))
 dd=np.linspace(0,L,20001);mm=np.interp(dd,z,d[:,1]); above=mt+np.r_[0,np.cumsum(((mm[::-1][1:]+mm[::-1][:-1])/2)*np.diff(dd))][::-1]
 K=np.zeros((2*len(x),)*2); M=K.copy(); G=K.copy(); q,w=leggauss(5)
 for j,(a,b) in enumerate(zip(x[:-1],x[1:])):
  l=b-a; I=np.arange(2*j,2*j+4)
  for t,wt in zip((q+1)/2,w/2):
   X=a+t*l; n=np.array([1-3*t*t+2*t**3,l*(t-2*t*t+t**3),3*t*t-2*t**3,l*(-t*t+t**3)])
   dn=np.array([-6*t+6*t*t,l*(1-4*t+3*t*t),6*t-6*t*t,l*(-2*t+3*t*t)])/l
   d2=np.array([-6+12*t,l*(-4+6*t),6-12*t,l*(-2+6*t)])/l**2
   EI=np.interp(X,z,d[:,2]);md=np.interp(X,z,d[:,1]);P=np.interp(X,dd,above)*g
   K[np.ix_(I,I)]+=EI*np.outer(d2,d2)*wt*l
   M[np.ix_(I,I)]+=md*np.outer(n,n)*wt*l
   G[np.ix_(I,I)]+=P*np.outer(dn,dn)*wt*l
 M[-2,-2]+=mt;K-=G
 F=np.zeros(len(K)-2);F[-2]=1
 disp=solve(K[2:,2:],F,assume_a='sym');fs=1/disp[-2]/1000
 v,U=eigh(K[2:,2:],M[2:,2:],subset_by_index=(0,1))
 modes=np.vstack([np.zeros((2,2)),U])[::2,:]
 modes/=modes[-1,:]
 zz=x/L; X=np.array([zz**k-zz**6 for k in (2,3,4,5)]).T
 C=np.linalg.lstsq(X,modes-zz[:,None]**6,rcond=None)[0]; C=np.vstack([C,1-C.sum(axis=0)])
 def reduced(C):
  xx=np.linspace(0,L,20001);zz=xx/L
  ph=np.stack([zz**k for k in range(2,7)]).T@C
  d1=np.stack([k*zz**(k-1)/L for k in range(2,7)]).T@C
  d2=np.stack([k*(k-1)*zz**(k-2)/L**2 for k in range(2,7)]).T@C
  mu=np.interp(xx,z,d[:,1]);ei=np.interp(xx,z,d[:,2]);P=np.interp(xx,dd,above)*g
  mm=np.trapezoid(np.einsum('ni,nj,n->nij',ph,ph,mu),xx,axis=0)+mt*np.outer(ph[-1],ph[-1])
  kk=np.trapezoid(np.einsum('ni,nj,n->nij',d2,d2,ei)-np.einsum('ni,nj,n->nij',d1,d1,P),xx,axis=0)
  return np.sqrt(eigh(kk,mm,eigvals_only=True)[0])/(2*np.pi)
 he=np.array([.17888,3.08299,-4.57971,3.31473,-.99689]);he=he/he.sum()
 print(path, 'Kstat kN/m',fs, 'FE freq',np.sqrt(v)/(2*np.pi),'archived shape 2-mode',reduced(orig),'recomputed 2-mode',reduced(C),'He first shape (1-mode)',reduced(he[:,None]),'shape max fit error',np.max(abs(np.stack([zz**k for k in range(2,7)]).T@C-modes),axis=0),'coeff',C.tolist())
if __name__=='__main__':
 import sys
 for p in sys.argv[1:]:audit(p)
