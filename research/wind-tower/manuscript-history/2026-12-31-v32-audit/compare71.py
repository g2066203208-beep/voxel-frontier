"""Verify the original 71 CSV results without changing the replay or its output.
Usage: python compare71.py source_v32 replay_full external_checks
"""
from pathlib import Path as P
import pandas as pd,numpy as np,sys,hashlib
src,run,extra=map(P,sys.argv[1:4])
def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()
def same(a,b):
    pd.testing.assert_frame_equal(a,b,check_dtype=False,check_exact=False,rtol=1.e-7,atol=5.e-9)
def canonical(f):
    # A half polygon traces signed representatives; check all original endpoint equations first.
    keys=['group','basis','factor']
    all_rows=[]
    for k,t in f.groupby(keys):
        t=t.sort_values('edge').copy()
        assert np.array_equal(t.edge,np.arange(len(t))) and t['index'].is_unique
        assert np.array_equal(np.abs(t.sign),np.ones(len(t)))
        a=t[['x','y']].to_numpy();b=t[['next_x','next_y']].to_numpy()
        v=t[['n1','n2']].to_numpy()
        np.testing.assert_allclose(b,np.vstack((a[1:],-a[:1])),rtol=1.e-12,atol=1.e-12)
        np.testing.assert_allclose(np.sum(a*v,axis=1),1.,atol=1.e-12,rtol=1.e-12)
        np.testing.assert_allclose(np.sum(b*v,axis=1),1.,atol=1.e-12,rtol=1.e-12)
        assert np.max(np.abs(a@v.T))<=1.+1.e-12
        # Sign both endpoints and the normal together. The feasible set uses |n^T y|.
        for col in ('x','y','next_x','next_y','n1','n2'):
            t[col]=t[col]*t.sign
        t['next_index']=np.roll(t['index'].to_numpy(),-1)
        t['next_sign_relative']=np.roll(t.sign.to_numpy(),-1)*t.sign.to_numpy()
        t.loc[t.index[-1],'next_sign_relative']*=-1
        all_rows.append(t.drop(columns=['edge','sign']))
    return pd.concat(all_rows).sort_values(keys+['index']).reset_index(drop=True)
ref=sorted((src/'results').glob('*.csv'))
assert len(ref)==71
assert len(list(run.glob('*.csv')))==68
assert {f.stem for f in extra.glob('*.csv')}=={'spectra_open','direct_check','direct_peaks'}
receipts=[]
for f in ref:
    is_ext=f.stem in ('spectra_open','direct_check','direct_peaks')
    path=(extra if is_ext else run)/f.name
    a=pd.read_csv(f);b=pd.read_csv(path)
    try:
        same(a,b);status='original_tolerance'
    except AssertionError:
        if f.stem!='calibration_edges':
            raise
        status='symmetric_edges_checked'
        delta=a[['edge','index','sign','time_s']].ne(b[['edge','index','sign','time_s']]).any(axis=1)
        details=pd.concat([t[delta].assign(source=key) for key,t in [('published',a),('recalculated',b)]])
        details.to_csv('edge_difference.csv',index=False)
        assert delta.sum()==3
        a,b=canonical(a),canonical(b)
        same(a,b)
        np.testing.assert_allclose(a.select_dtypes('number'),b.select_dtypes('number'),rtol=1.e-12,atol=1.e-12)
    v=a.select_dtypes('number').columns
    err=(a[v]-b[v]).abs().max().max()
    receipts.append(dict(file=f.name,origin='external' if is_ext else 'replay',rows=len(a),status=status,
                         largest_absolute_numeric_difference=err,reference_sha256=digest(f),output_sha256=digest(path)))
df=pd.DataFrame(receipts)
df.to_csv('tables_71.csv',index=False)
print(df.groupby(['origin','status']).size())
print('Rows',df.rows.sum())
deltas=[]
for n in ('stress_coarse','stress_frontier'):
    before=src/'inputs'/(n+'.npz');after=run/(n+'.npz')
    a=np.load(before);b=np.load(after);assert set(a)==set(b)
    count=changed=0;delta=0.
    for name in a:
        v=a[name];u=b[name]
        assert v.shape==u.shape and v.dtype==u.dtype
        np.testing.assert_allclose(v,u,rtol=0.,atol=1.e-12)
        count+=v.size;changed+=int(np.sum(u!=v));delta=max(delta,float(np.abs(u-v).max(initial=0.)))
    deltas.append(dict(archive=n,arrays=len(a.files),numbers=count,nonbitwise=changed,max_abs_diff=delta,
                       published_sha256=digest(before),new_sha256=digest(after)))
    print(n,len(a.files),count,changed,delta)
pd.DataFrame(deltas).to_csv('archive_comparison.csv',index=False)
