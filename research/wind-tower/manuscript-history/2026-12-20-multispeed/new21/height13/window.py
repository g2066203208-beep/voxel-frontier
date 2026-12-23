"""Use a fixed band of cumulative squared horizontal ground acceleration. No independent peaks added."""
import csv,json,hashlib
from pathlib import Path as P
import numpy as np
here=P(__file__).resolve().parent
target=here/'data'
source=here.parent/'seismic/I7D_EQ07.csv'
records=target/'profile_frames.csv'
g=np.loadtxt(source,delimiter=',',skiprows=1)
a=(g[:,1:]**2).sum(1)
assert np.allclose(np.diff(g[:,0]),.005)
tot=np.r_[0.,np.cumsum((a[:-1]+a[1:])*.0025)]
start,end=g[np.searchsorted(tot/tot[-1],[.05,.95]),0]
data=list(csv.DictReader(records.open(encoding='utf8')))
assert len(data)==26250
rows=[];sync=[]
for j in range(1,32):
    lab='CSEG_%02d-1'%j
    cases=['W11','D11-W11','D11']
    items=[[r for r in data if r['segment']==lab and r['case']==key]for key in cases]
    assert [len(x)for x in items]==[250]*3
    t=np.array([float(x['phase_s'])for x in items[0]])
    window=(t>=start)&(t<=end)
    assert np.allclose(t,np.r_[np.arange(249),248.995])
    V=np.array([[[float(r['dM1_MNm']),float(r['dM3_MNm'])]for r in case]for case in items])
    assert np.max(abs(V[0]+V[1]-V[2]))<1e-5
    m=np.linalg.norm(V,axis=2)
    for name,mask in [('all',np.ones_like(t,dtype=bool)),('central',window)]:
        ix=np.where(mask)[0]
        z=ix[np.argmax(m[:,ix],axis=1)]
        assert np.isfinite(m).all()
        p,q,r=m[np.arange(3),z]
        rows.append(dict(segment=lab,cut_m=float(items[0][0]['cut_m']),window=name,n=len(ix),W=p,E=q,D=r,W_phase=t[z[0]],E_phase=t[z[1]],D_phase=t[z[2]],pct=100*(r/p-1)))
    for j0 in (96,97):
        z1,z2,z3=m[:,j0]
        cosine=np.dot(V[0,j0],V[1,j0])/(z1*z2)
        sync.append(dict(segment=lab,cut_m=items[0][0]['cut_m'],phase_s=t[j0],t_s=t[j0]+30.,W=z1,E=z2,D=z3,cosine=cosine,delta=z3-z1))
for k,arr in [('window.csv',rows),('sync.csv',sync)]:
    with (target/k).open('w',encoding='utf8',newline='') as fp:
        w=csv.DictWriter(fp,list(arr[0]));w.writeheader();w.writerows(arr)
    print(k,arr[:2],arr[-2:])
central=[r for r in rows if r['window']=='central']
meta=dict(ground_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),frames_sha256=hashlib.sha256(records.read_bytes()).hexdigest(),start=start,end=end,paired_frames=int(window.sum()),positive=sum(int(r['D']>r['W'])for r in central),rise_gt_1pct=sum(int(r['pct']>1)for r in central))
print(meta)
(target/'window.json').write_text(json.dumps(meta,indent=2))
