"""Recompute scalar bounds from existing independent IR120 histories, with no FE run.
Python >= 3.10 and numpy. Each file has 16000 rows, 0.005 s spacing.
"""
import csv,hashlib,json
from pathlib import Path
import numpy as np
here=Path(__file__).resolve().parent
hist=here.parents[1]/'global'/'data'
hashes={}
def load(k):
    f=hist/(k+'_matched.csv.gz')
    hashes[f.name]=hashlib.sha256(f.read_bytes()).hexdigest()
    a=np.genfromtxt(f,names=True,delimiter=',')
    np.testing.assert_allclose(a['time_s'],np.arange(16000)*.005+(0 if k=='E' else 30),rtol=0,atol=1e-7)
    fields=['U1_m','U3_m','absA1_ms2','absA3_ms2','RF1_N','RF3_N','M1_Nm','M3_Nm']
    return np.stack([a[t] for t in fields],axis=1).reshape(-1,4,2)/np.array([1.,1.,1e6,1e6])[None,:,None]
W,E,C=map(load,'WEC')
def norm(a):return np.linalg.norm(a,axis=-1)
w,e,c=map(norm,(W,E,C))
p=w.max(axis=0)+e.max(axis=0)
q=(w+e).max(axis=0)
r=norm(W+E).max(axis=0)
a=c.max(axis=0)
mis=norm(C-W-E).max(axis=0)/a
assert np.all(np.isfinite([p,q,r,a,mis])) and np.all(mis<1e-6)
assert np.all((p>=q)&(q>=r))
rows=[]
for j,name in enumerate(['U_m','absA_m_s2','RF_MN','M_MNm']):
    t=int(c[:,j].argmax())
    cosine=np.dot(W[t,j],E[t,j])/(w[t,j]*e[t,j])
    row=dict(metric=name,W_peak=w[:,j].max(),E_peak=e[:,j].max(),P=p[j],Q=q[j],R=r[j],C=a[j],
      W_phase_s=np.argmax(w[:,j])*.005,E_phase_s=np.argmax(e[:,j])*.005,
      Q_phase_s=np.argmax(w[:,j]+e[:,j])*.005,C_phase_s=t*.005,cos_at_C=cosine,
      P_minus_Q_over_C_pct=100*(p[j]-q[j])/a[j],Q_minus_R_over_C_pct=100*(q[j]-r[j])/a[j],
      R_minus_C_over_C_pct=100*(r[j]-a[j])/a[j],P_minus_C_over_C_pct=100*(p[j]-a[j])/a[j],
      timing_share_pct=100*(p[j]-q[j])/(p[j]-r[j]),closure_relative_max=mis[j])
    assert abs(sum(row[k] for k in ['P_minus_Q_over_C_pct','Q_minus_R_over_C_pct','R_minus_C_over_C_pct'])-row['P_minus_C_over_C_pct'])<1.e-10
    rows.append(row)
with (here/'bounds.csv').open('w',encoding='utf8',newline='') as f:
    writer=csv.DictWriter(f,rows[0].keys());writer.writeheader();writer.writerows(rows)
(here/'inputs.json').write_text(json.dumps(hashes,indent=2)+'\n',encoding='utf8')
for r in rows: print(r['metric'],*[round(r[k],5)for k in ['P','Q','R','C','P_minus_Q_over_C_pct','Q_minus_R_over_C_pct','timing_share_pct']])

