"""Conditional fixed-resultant wind-earthquake transfer. Arguments as study_local.py."""
from pathlib import Path
import runpy
s=runpy.run_path(str(Path(__file__).with_name('study_local.py')))
import numpy as np,pandas as pd,json
o=s['out'];z=np.load(o/'all_native_rings.npz');b=np.load(o/'transfer_modes.npz');q=s['q'];dt=s['dt'];extra=json.loads((o/'prestress_receipt.json').read_text())['central_increment_MN']
rows=[];val=[];lock=[]
for idx,upper in enumerate(b['upper']):
 j=upper-2;r=z['radii_m'][j];ro=r.max();ri=r.min();kern=(ro**2+ri**2)/(4*ro);area=.5*48*np.sin(2*np.pi/48)*(ro**2-ri**2)
 theta=np.arange(48)*2*np.pi/48
 H=np.column_stack([np.ones(144),(r*np.sin(theta[:,None])).ravel(),-(r*np.cos(theta[:,None])).ravel()])
 AH=z['weights'][j].ravel()[:,None]*area*H;native=z['p_MPa'][:,j].reshape(11,-1)@AH;f0=native[0];E=37000 if upper==2 else 36500
 for depth in (0,1):
  B=-E*b['B'][idx,:,depth].reshape(30,-1)@AH
  t=z['time'];Q0=np.column_stack([np.interp(t,np.arange(len(q['NTM']))*dt,v) for v in q['NTM'].T]);f=f0+Q0@B
  for ts,truth,approx in zip(t,native,f):
   val.append(dict(upper=upper,depth=depth+1,t=ts,N_native_MN=truth[0],N_trial_MN=approx[0],Mx_native=truth[1],Mx_trial=approx[1],Mz_native=truth[2],Mz_trial=approx[2],M_abs_vector_error_MNm=np.linalg.norm(approx[1:]-truth[1:]),extra_native_MN=max(0,np.linalg.norm(truth[1:])/kern-truth[0]),extra_trial_MN=max(0,np.linalg.norm(approx[1:])/kern-approx[0])))
  for w in s['sc']['wind']:
   for e in s['sc']['quake']:
    N=len(q[e]);qw=q[w][6000:6000+N]
    for n in (10,20,30):
     for load,Q in [('combined',qw+q[e]),('wind_matched',qw),('eq_only',q[e])]:
      f=f0+Q[:,:n]@B[:n];d=np.linalg.norm(f[:,1:],axis=1)/kern-f[:,0]
      for label,end in [('own',N),('common',16000)]:
       k=int(np.argmax(d[:end]));rows.append(dict(upper=upper,depth=depth+1,modes=n,load=load,window=label,wind=w,eq=e,time_after=k*dt,N_MN=f[k,0],Mx_MNm=f[k,1],Mz_MNm=f[k,2],additional_MN=max(0,d[k]),design_margin_MN=extra-d[k]))
pd.DataFrame(val).to_csv(o/'transfer_wind_validation.csv',index=False);pd.DataFrame(rows).to_csv(o/'transfer_cases.csv',index=False)
x=pd.DataFrame(rows);print(x.query("modes==30 and depth==1 and load=='combined' and window=='common'").groupby('upper').additional_MN.agg(['min','max']))
