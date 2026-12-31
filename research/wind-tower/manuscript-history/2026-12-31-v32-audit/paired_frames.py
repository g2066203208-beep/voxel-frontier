"""Paired post-onset comparisons of output regions, not fixed integration-point increments.
python paired_frames.py <Release7 evidence directory> 
Uses baseline_peaks.csv extracted directly from the baseline ODB and verified in native_check.py.
"""
import numpy as np,pandas as pd,sys,zipfile,hashlib
from pathlib import Path as P
d=P(sys.argv[1]);ref=pd.read_csv('baseline_peaks.csv')
sources=pd.read_csv('archive_inputs.csv')
orig=pd.read_csv('native_peak.csv').set_index(['model','metric'])
assert len(ref)==541 and np.array_equal(ref.frame,np.arange(541))
assert np.allclose(ref.t_s[:-1],np.arange(540)*.25,atol=2.e-5,rtol=0.) and abs(ref.t_s.iloc[-1]-134.995)<1e-5
t=ref.t_s.to_numpy();post=np.flatnonzero(t>=30.)
assert len(post)==421
def name(k):
    return k+'_total_MPa'
def compare(x,code,k):
    v=x[name(k)].to_numpy()
    vs=orig.loc[(code,k)]
    assert abs(v[post].max()-vs.peak)<1.e-8 and post[v[post].argmax()]==vs.frame
    return v
targets=[('STEEL40','S01'),('CONC10','C31'),('F103844','inner'),('C31C70','C31'),('GRADE400','S01')]
records=[];report=[];gap=[]
for code,k in targets:
    src=d/(code+'_peaks.zip')
    with src.open('rb') as f:
        digest=hashlib.file_digest(f,'sha256').hexdigest()
    assert digest==sources.query("model==@code and file_kind=='peaks'").iloc[0].sha256
    with zipfile.ZipFile(src) as z:
        r=pd.read_csv(z.open('per_frame.csv'))
    assert np.array_equal(r.frame,ref.frame) and max(abs(r.t_s-t))<2.e-5
    base=compare(ref,'A100',k);outer=compare(ref,'A100','outer')
    target=compare(r,code,k);alt=compare(r,code,'outer')
    u=target-base;v=alt-outer
    for i in post:
        records.append((code,k,i,t[i],base[i],target[i],u[i],outer[i],alt[i],v[i]))
    for channel,y in [('original_local',base),('original_outer',outer)]:
        ix=post[np.argsort(-y[post],kind='stable')]
        for percent in (1,5,10,20,50,100):
            n=int(np.ceil(percent*.01*len(ix)))
            ids=ix[:n]
            if n<len(ix):assert y[ids[-1]]>y[ix[n]]
            for tol in (0.,.0001,.01,.05,.1):
                a=u[ids];b=v[ids];event=(a< -tol)&(b>tol)
                report.append(dict(model=code,local=k,rank_by=channel,top_pct=percent,frames=n,threshold_MPa=tol,
                                threshold_at_rank_MPa=y[ids[-1]],local_down=int((a< -tol).sum()),outer_up=int((b>tol).sum()),
                                simultaneous=int(event.sum()),both_lower=int(((a< -tol)&(b< -tol)).sum()),
                                median_local_MPa=np.median(a),median_outer_MPa=np.median(b),min_outer_MPa=b.min(),max_outer_MPa=b.max()))
    q=post[outer[post].argmax()]
    assert q==237 and post[alt[post].argmax()]==q
    gap.append(dict(model=code,region=k,peak_frame=q,peak_time=t[q],initial_local_change_MPa=u[0],initial_outer_change_MPa=v[0],
                 local_change_at_outer_peak_MPa=u[q],outer_change_at_outer_peak_MPa=v[q],
                 change_in_rise_MPa=(alt[q]-alt[0])-(outer[q]-outer[0]),
                 max_abs_local_delta_MPa=np.max(abs(u[post])),max_abs_outer_delta_MPa=np.max(abs(v[post]))))
pd.DataFrame(records,columns='model local frame time_s base_local_MPa new_local_MPa change_local_MPa base_outer_MPa new_outer_MPa change_outer_MPa'.split()).to_csv('paired_detail.csv',index=False,float_format='%.12g')
table=pd.DataFrame(report);table.to_csv('paired_limits.csv',index=False)
pd.DataFrame(gap).to_csv('paired_rise.csv',index=False)
print(table.query("top_pct in [5,10,20,100] and threshold_MPa==.0001 and model in ['STEEL40','CONC10','F103844']").iloc[:,[0,2,3,4,7,8,9,12]].round(3).to_string(index=False))
