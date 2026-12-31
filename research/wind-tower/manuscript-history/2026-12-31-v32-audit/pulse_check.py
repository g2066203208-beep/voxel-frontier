"""Independent linear convolution of the two horizontal impulse responses, no original validation code.
python pulse_check.py <WT52-root> source_v32 supplement
"""
from pathlib import Path as P
import sys,json,hashlib
from scipy.signal import fftconvolve
import numpy as np,pandas as pd
base,src,sup=map(P,sys.argv[1:4])
d=base/'I8R/NEW21_pilot_20261226'
hist=d/'stage1_20261226'
def sha(f):
    with f.open('rb') as h:
        return hashlib.file_digest(h,'sha256').hexdigest()
ids=json.loads((hist/'pulse_history.json').read_text(encoding='utf-8-sig'))['ids']
m=pd.read_csv(src/'inputs/monitors48.csv')
index=np.array([ids.index(['FLANGE_SOLID',int(row.element),int(row.ip)]) for row in m.itertuples()])
assert np.array_equal(index,m['index'].to_numpy()) and len(set(index))==48
files=[hist/('stress_'+x+'.npy') for x in ('X','Z')]
kernels=[np.load(f,mmap_mode='r') for f in files]
assert all(x.shape==(119,6,48001) for x in kernels)
z=np.load(sup/'response_005.npz')
rec=[];srcs=files+[hist/'pulse_history.json']
for entry in pd.read_csv(src/'inputs/source_check.csv').itertuples():
    rid=entry.record
    folder=d/('NEW21_I8R_'+rid+'_A100')
    ground=folder/'base_motion.csv'
    old=hist/('stress_'+rid+'.npz')
    srcs.extend((ground,old))
    acc=pd.read_csv(ground);n=len(acc);nf=int(entry.n_monitored_history)
    assert n==entry.n_rna and np.max(np.abs(acc.t_s-.005*np.arange(n)))<1e-5
    a=acc[['A_X_mps2','A_Z_mps2']].to_numpy()
    assert not a[0].any() and nf==(n+9)//10
    ref=np.load(old)
    assert np.array_equal(ref['plate'],index)
    archived=ref['zero'][index,:nf].transpose(1,0,2)
    y=np.zeros((nf,len(index),6))
    for i,kernel in enumerate(kernels):
        for j in range(0,len(index),4):
            # 0.005 s unit-pulse discrete response. Sample 1 is the first causal coefficient.
            block=kernel[index[j:j+4],:,1:n+1].astype('f8')
            signal=fftconvolve(block,a[None,None,:,i],mode='full',axes=2)
            y[:,j:j+4,:]+=signal[:,:,:n:10].transpose(2,0,1)
    ep=np.max(np.abs(y-archived))
    native=z[rid].astype(float)/1.e6
    en=np.max(np.abs(y-native))
    print(rid,'MPa vs stored linear convolution',ep,'vs direct earthquake history',en,flush=True)
    assert ep<1e-9 and abs(en-entry.max_stress_discrepancy_MPa)<1e-9
    if rid=='R05':
        np.save(sup/'R05_pulse_MPa.npy',y)
    rec.append(dict(record=rid,clock_005s=n,regular_05s=nf,signed_components=y.size,max_abs_diff_vs_saved_convolution_MPa=ep,
                    max_abs_diff_vs_native_history_MPa=en,source_check_MPa=entry.max_stress_discrepancy_MPa))
pd.DataFrame(rec).to_csv('pulse_receipt.csv',index=False)
pd.DataFrame([dict(file=f.parent.name+'/'+f.name,sha256=sha(f)) for f in srcs]).to_csv('pulse_sources.csv',index=False)
