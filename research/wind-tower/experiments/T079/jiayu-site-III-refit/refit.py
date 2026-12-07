"""Usage: unzip the published V7 research archive, then python refit.py ARCHIVE_DIR OUTPUT_DIR."""
import argparse, csv, json, pathlib, hashlib
import numpy as np
from scipy.optimize import linprog
p=argparse.ArgumentParser()
p.add_argument('source',type=pathlib.Path)
p.add_argument('output',type=pathlib.Path)
a=p.parse_args(); d=a.source; out=a.output; out.mkdir(parents=True,exist_ok=True)
rows=list(csv.DictReader((d/'selection.csv').open()))
ids=[x['id'] for x in rows]
old=np.array([float(x['scale']) for x in rows]); pga=np.array([float(x['pga']) for x in rows])
spec=[np.genfromtxt(d/id/'spectra.csv',delimiter=',',names=True) for id in ids]
t=spec[0]['T_s']; raw=np.stack([s['RotD50_raw'] for s in spec],axis=1)
suite=np.genfromtxt(d/'suite_spectrum.csv',delimiter=',',names=True)
assert all(np.array_equal(t,s['T_s']) for s in spec)
assert np.array_equal(t,suite['T_s'])
assert np.allclose(raw*old,np.stack([s['RotD50_scaled'] for s in spec],axis=1),rtol=2e-8)
assert np.allclose(raw@old/7,suite['mean_m_s2'],rtol=2e-8)
target=lambda g,tg: 2.5*9.81*g*np.minimum(1,tg/t)*np.minimum(1,6.56/t)
ref=target(.0625,.45); base=target(.05,.35)
assert np.allclose(base,suite['target_m_s2'])
# Diagnostic guardrails, not standard limits: keep the input PGA near the V7 envelope,
# and avoid very large departures from the long-period uniform scale benchmark.
cap=1.65
nom=old*(.0625*.45)/(.05*.35)
lo=np.maximum(.2,.5*nom); hi=np.minimum(np.minimum(5,2*nom),cap/pga)
A=raw/7/ref[:,None]; n=len(t)
fit=linprog([0]*7+[1],A_ub=np.vstack([np.c_[A,-np.ones(n)],np.c_[-A,-np.ones(n)]]),b_ub=np.r_[np.ones(n),-np.ones(n)],bounds=list(zip(lo,hi))+[(0,None)],method='highs')
assert fit.success,fit.message
s=fit.x[:7]; new=raw@s/7; oldmean=raw@old/7
err=new/ref-1; e0=oldmean/ref-1; focus=t>=.2*7.3937
np.savetxt(out/'spectra.csv',np.c_[t,base,ref,oldmean,new,e0,err],fmt='%.11g',delimiter=',',header='T_s,II_reference,III_research_target,V7_unchanged,V7_III_rescaled,error_before_fraction,error_after_fraction',comments='')
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
receipts=[]
for j,id in enumerate(ids):
    src=d/id/'original_horizontal_SI.csv'; X=np.loadtxt(src,delimiter=',',skiprows=1)
    oldX=np.loadtxt(d/id/'scaled_reference_SI.csv',delimiter=',',skiprows=1)
    assert len(X)==int(rows[j]['npts']) and np.array_equal(X[:,0],oldX[:,0])
    assert np.allclose(X[:,1:]*old[j],oldX[:,1:],rtol=2e-7,atol=3e-8)
    assert np.isclose(abs(X[:,1:]).max(),pga[j],rtol=1e-6)
    X[:,1:]*=s[j]
    dest=out/(id+'_III_H1_H2.csv')
    np.savetxt(dest,X,delimiter=',',fmt='%.11g',header='time_s,H1_m_s2,H2_m_s2',comments='')
    y=np.loadtxt(dest,delimiter=',',skiprows=1)
    assert np.array_equal(X[:,0],y[:,0]) and np.allclose(X[:,1:],y[:,1:],rtol=5e-10)
    assert np.isclose(abs(y[:,1:]).max(),s[j]*pga[j]) and abs(y[:,1:]).max()<=cap+1e-8
    receipts.append(dict(id=id,original_to_II=old[j],original_to_III=s[j],III_PGA_m_s2=abs(y[:,1:]).max(),npts=len(X),dt_s=.005,original_SHA256=sha(src),III_SHA256=sha(dest)))
with (out/'scales.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=receipts[0].keys());w.writeheader();w.writerows(receipts)
stats=dict(scope='III class parametric sensitivity only; not certified site spectrum or FE results',full_before=max(abs(e0)),full_after=max(abs(err)),focus_before=max(abs(e0[focus])),focus_after=max(abs(err[focus])),pga_guardrail_m_s2=cap)
(out/'qa.json').write_text(json.dumps(stats,indent=2)+'\n')
print(json.dumps(stats,indent=2))
