"""Hold the wind, directions and waveforms fixed while standardizing horizontal vector PGA."""
from pathlib import Path
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,json,pandas as pd,numpy as np
w=Path('work/v20')
exec(Path('work/v18/holdout.py').read_text(encoding='utf-8-sig').split('pd.DataFrame(meta')[0])
sys.argv=[__file__,'--damping','.02']
src=Path('work/v18/phase.py').read_text(encoding='utf8').split('quakes=')[0]
src=src.replace("histories={};exec(v)", """v=v.replace('for n in [8,9,10]:',"s['quake']=suite\\nfor n in [8,9,10]:");histories={};exec(v)""")
exec(src)
w=Path('work/v20');winds=sorted(s['wind']);pgas={k:np.linalg.norm(g,axis=0).max() for k,(t,g) in suite.items()}
med=np.median(list(pgas.values()))
results=[];summary=[]
for scale in ['native',.5,1.,2.]:
 factors={k:(1. if scale=='native' else scale*med/p) for k,p in pgas.items()}
 for delay in np.arange(15.,75.01,.5):
  off=round(delay/dt)
  for n,h in histories.items():
   candidates=[]
   for k,factor in factors.items():
    e=h[k]*factor
    for wind in winds:
     a=h[wind][off:off+len(e)]+e
     peaks=(a*a).sum(axis=1);ix=peaks.argmax();candidates.append((peaks[ix]**.5,k,wind,dt*ix+delay))
   results.append([scale,delay,n,*max(candidates)])
r=pd.DataFrame(results,columns='scale delay n peak station wind time_s'.split())
r['loss_pct']=100*(r.peak/r.groupby(['scale','delay']).peak.transform('min')-1)
for k,group in r.groupby('scale',sort=False):
 lo=group.groupby('n').loss_pct.max();p=group.groupby('n').peak.max()
 summary.append([k,*lo,*p,lo.idxmin(),p.idxmin(),json.dumps(group.station.value_counts().to_dict())])
base=pd.read_csv('work/v19/0.02_external/时序设计损失.csv')
assert np.allclose(r[r.scale=='native'].peak,base.peak,rtol=0,atol=1e-11)
r.to_csv(w/'intensity-cases.csv',index=False)
d=pd.DataFrame(summary,columns='median_multiplier R8 R9 R10 A8 A9 A10 loss_best peak_best envelope_counts'.split());d.to_csv(w/'intensity-summary.csv',index=False)
(w/'pga.json').write_text(json.dumps(dict(PGA_m_s2=pgas,median=med),indent=2))
print(d.to_string(index=False))
