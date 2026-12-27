"""90-mode pulse basis in discrete time. Integer sample index, signed components and dimensions."""
from pathlib import Path as P
import sys,json,hashlib,os
for k in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS']:os.environ[k]='1'
import numpy as np
from scipy import fft
assert __debug__ and P.cwd().drive.upper()=='D:'
old=P('../stage1_20261226');live=P('../mode90_20261227')
sys.path.insert(0,str(old.resolve()))
from levels_wave import DT,pair,rows,K,loadjs
ref=rows(K/'input_manifest63.csv')
assert len(ref)==63 and len({r['case_id'] for r in ref})==63
def sha(p):
 h=hashlib.sha256()
 with P(p).open('rb') as f:
  for b in iter(lambda:f.read(2**21),b''):h.update(b)
 return h.hexdigest()
def event(case):
 r,=[r for r in ref if r['case_id']==case]
 return pair(r)
def csr(A,B,rows=12):
 for i in range(0,len(A),rows):yield A[i:i+rows]@B
class Model:
 def __init__(self):
  assert 'READ_OK_90_basis' in P('basis_extract.log').read_text()
  r=loadjs('basis_review.json')
  assert r['solve_complete'] and sha('run.inp')==r['sha256']['run.inp']
  self.b=dict(np.load('basis90.npz'))
  self.q=[dict(np.load('basis90_'+c+'.npz')) for c in 'XZ']
  self.ud=self.b['U'].astype(float);self.sd=self.b['S_Pa'].astype(float)
  self.rna=self.b['RNA'][:,[0,2]].astype(float).T
  self.ids=loadjs(old/'pulse_history.json')['ids']
  self.nodes=list(self.b['rings'])
  self.z=self.b['xyz'][:,1]
  assert self.ud.shape==(90,72,3) and self.sd.shape==(90,119,6)
  self.maps=self.ud[:,:,[0,2]].reshape(90,-1).T
  self.sm=self.sd.reshape(90,-1).T/1.e6
  self.nu=self.b['plate']
  self.s0=np.load(old/'stress_R05.npz')['base']
  b0=np.load(live/'initial90.npz')
  assert np.max(abs(self.b['Hz']-b0['freq']))<1.e-6 and self.nodes==list(b0['rings'])
  fl={str(x):v for x,v in zip(b0['el_ip'],b0['Gravity_FLANGE_SOLID'])}
  self.pick=np.array([list(b0['el_ip']).index('%s.%s'%tuple(self.ids[j][1:])) for j in self.nu])
  self.base48=np.array([fl['%s.%s'%tuple(self.ids[j][1:])] for j in self.nu])/1e6
  assert np.max(abs(self.s0[self.nu]-self.base48))<1e-4
 def response(self,g):
  n=len(g)
  assert n<=48000 and g.shape==(n,2) and not g[0].any()
  nf=fft.next_fast_len(2*n)
  inp=fft.rfft(g.T,nf)
  modes=[]
  for key in ('GU','GA'):
   # Peak 100 m/s2 at sample 1, zero from sample 2. Shift to lag zero and normalize once.
   def term(j):return fft.rfft(self.q[j][key][:,1:n+1].astype('f8'),nf)*inp[j]
   H=term(0);H+=term(1)
   x=fft.irfft(H,nf,overwrite_x=True)[:,:n].copy()/100
   assert np.isfinite(x).all() and abs(x[:,0]).max()<1e-7
   x[:,0]=0
   modes.append(x)
  return modes
 def rna_signal(self,g,modes):return np.vstack([self.rna@modes[0],self.rna@modes[1]+g.T])
 def rings(self,g,modes):
  for j in range(0,72,6):
   for i,q in enumerate(modes):
    y=(self.maps[j*2:(j+6)*2]@q).reshape(6,2,len(g))
    if i:y+=g.T
    else:u=y
   yield j,u,y
 def stress(self,U,ids):
  return (self.sd[:,ids].reshape(90,-1).T@U).reshape(-1,6,U.shape[-1])/1.e6
