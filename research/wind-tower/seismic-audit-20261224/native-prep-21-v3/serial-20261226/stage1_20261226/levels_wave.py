"""A100 NEW21 0-degree linear screening. No solver, deck, network or cloud writes.
Run from stage1_20261226 with python -B levels_wave.py (cache only)
or python -B levels_analysis.py (complete analysis, including three small caches).
"""
import os
for var in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[var]='1'
import csv, hashlib, io, json, re
from pathlib import Path as P
import numpy as np
from scipy import fft
assert __debug__, 'Checks must stay active'
DT=.005
K=P('../package')
COMP=['S11','S22','S33','S12','S13','S23']
REP=['F05','D07','R05']
def digest(b): return hashlib.sha256(b).hexdigest()
def rows(p):
    with P(p).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
def loadjs(p): return json.loads(P(p).read_text(encoding='utf-8-sig'))
def pair(r):
    b=(K/r['input_file']).read_bytes()
    assert digest(b)==r['input_sha256'] and r['status']=='HOLD_RESEARCH_CANDIDATE'
    raw=b.decode('ascii').strip().split('*Amplitude, name=PE_')
    n=int(r['npts']); grid=np.arange(n)*DT
    assert len(raw)==3 and not raw[0] and float(r['dt_s'])==DT and 1<n<=48000
    assert abs(float(r['end_s'])-grid[-1])<1.e-10
    g=np.empty((n,2))
    for j,ax in enumerate('XZ'):
        head,tail=raw[j+1].split('\n',1)
        assert head.strip()==ax+', time=STEP TIME'
        vals=np.loadtxt(io.StringIO(tail),delimiter=',')
        assert vals.shape==(n,2) and np.isfinite(vals).all()
        assert np.max(abs(vals[:,0]-grid))<1.e-9 and vals[0,1]==0
        g[:,j]=vals[:,1]
    return g
def grid50(n):
    i=np.arange(0,n,10)
    return i if i[-1]==n-1 else np.r_[i,n-1]
class Basis:
    def __init__(self):
        self.u,self.s=[tuple(np.load(label+'_'+ax+'.npy',mmap_mode='r') for ax in 'XZ') for label in ('rna','stress')]
        self.keys=loadjs('pulse_history.json')
        assert self.keys['keys']==COMP and self.keys['count']==[119,119]
        for a in self.u: assert a.shape==(4,48001) and abs(a[:,0]).max()<1.e-9
        for a in self.s: assert a.shape==(119,6,48001) and abs(a[:,:,0]).max()<1.e-8
        with np.load('stress_R05.npz') as z:
            self.base,self.plate=z['base'],z['plate']
        assert self.base.shape==(119,6) and len(set(self.plate))==48
class Series:
    def __init__(self,h,g):
        self.n=n=len(g);self.h=h
        self.nf=fft.next_fast_len(2*n)
        self.f=fft.rfft(g.T,self.nf,workers=1)
        self.rna=self.convolve(*h.u)
        self.rna[2:]+=g.T
        self.idx=grid50(n)
    def convolve(self,x,z):
        # Lag 0 is sample 1, since the triangular impulse peaks at the first nonzero time.
        # a_g[0]=0. Zero padding avoids any overlap of the finite records.
        def term(a,j):
            f=fft.rfft(np.asarray(a[...,1:self.n+1],float),self.nf,workers=1)
            f*=self.f[j]
            return f
        fx=term(x,0)
        fx+=term(z,1)
        y=fft.irfft(fx,self.nf,workers=1,overwrite_x=True)[...,:self.n].copy()
        assert np.isfinite(y).all() and abs(y[...,0]).max()<1.e-9
        y[...,0]=0.
        return y
    def stress(self,ids):
        return self.convolve(*(a[ids] for a in self.h.s)).transpose(0,2,1)
    def cache(self,rid,zero):
        # I8 only. Preserve doubles for downstream tensor addition. No accelerogram included.
        assert rid in REP and zero.shape==(119,len(self.idx),6)
        np.savez('levels_'+rid+'.npz',rna=self.rna,ts=self.idx*DT,zero=zero,
                 base=self.h.base,plate=self.h.plate,components=np.array(COMP),
                 dt_s=DT,scenario='I8'+rid[0],record=rid)
if __name__=='__main__':
    h=Basis()
    for rid in REP:
        r,=[r for r in rows(K/'input_manifest63.csv') if r['record_id']==rid and r['scenario']=='I8'+rid[0]]
        q=Series(h,pair(r)); a=np.empty((119,len(q.idx),6))
        for i in range(0,119,6):
            s=slice(i,i+6)
            a[s]=q.stress(s)[:,q.idx]
        q.cache(rid,a)
        print(rid,q.n,len(q.idx),np.linalg.norm(q.rna.reshape(2,2,-1),axis=1).max(axis=1),flush=True)
