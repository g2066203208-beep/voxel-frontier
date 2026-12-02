"""Matched section-resultant counterfactual; needs all_native_rings.npz and the design branch JSON."""
from pathlib import Path
import numpy as np,pandas as pd,json,sys
from scipy.optimize import least_squares
o=Path(__file__).resolve().parent;z=np.load(o/'all_native_rings.npz')
tr=np.load(o/'section_modes.npz');cord=tr['ends'][:,1]-tr['ends'][:,0]
P0=np.sum(.00014*tr['base_S11']*abs(cord[:,1])/np.linalg.norm(cord,axis=1))/1e6
meta=json.loads((o/'T078_PRESTRESS_DESIGN_META.json').read_text(encoding='utf-8-sig'));print(meta['adopted_BF8'])
P_design=meta['adopted_BF8']
target=next(float(v) for k,v in P_design.items() if isinstance(v,(int,float)) and 'mn' in k.lower() and 39<v<40);add=target-P0
native=pd.read_csv(o/'all_native_joints.csv').set_index(['time','upper'])
rows=[]
for t,pfield,gaps in zip(z['time'],z['p_MPa'],z['gap_mm']):
 for j,(p,g,w,r) in enumerate(zip(pfield,gaps,z['weights'],z['radii_m'])):
  ro=r.max();ri=r.min();ang=np.arange(48)*2*np.pi/48
  area=.5*48*np.sin(2*np.pi/48)*(ro**2-ri**2)
  A=area*w.flatten();xx=r*np.cos(ang[:,None]);zz=r*np.sin(ang[:,None])
  H=np.column_stack((np.ones(144),xx.ravel()/ro,zz.ravel()/ro))
  for mask,pp in [('reported',p),('closed_only',p*(g<=0))]:
   force=H.T@(A*pp.ravel());N=force[0];M=ro*np.linalg.norm(force[1:]);kern=(ro**2+ri**2)/(4*ro);required=max(0,M/kern-N)
   for branch,extra in [('R57',0),('BF8_fixed_resultants',add)]:
    b=force.copy();b[0]+=extra
    def fun(c):return H.T@(A*np.maximum(0,H@c))-b
    fit=least_squares(fun,np.linalg.solve(H.T@(A[:,None]*H),b),gtol=1e-10,xtol=1e-12,ftol=1e-12)
    assert np.linalg.norm(fun(fit.x))<1e-7
    pred=H@fit.x;frac=w.ravel()[pred>0].sum()
    rows.append(dict(time=t,upper=j+2,height=z['height_m'][j],field=mask,branch=branch,N_MN=N,M_MNm=M,extra_MN=extra,additional_to_close_MN=required,annulus_margin_MN=N+extra-M/kern,pred_closed_pct=100*frac,native_CAREA_pct=100*native.at[(t,j+2),'CAREA_over_initial'],residual_scaled_MN=np.linalg.norm(fun(fit.x))))
d=pd.DataFrame(rows);d.to_csv(o/'section_counterfactual.csv',index=False)
for mask in ['reported','closed_only']:
 sub=d.query("field==@mask and branch=='R57'");print(mask,'max additional',sub.nlargest(1,'additional_to_close_MN').to_string(index=False))
 print('error area original pp',np.abs(sub.pred_closed_pct-sub.native_CAREA_pct).max(),'rmse',np.mean((sub.pred_closed_pct-sub.native_CAREA_pct)**2)**.5)
 print('design min area',d.query("field==@mask and branch!='R57'").pred_closed_pct.min())
print('actual static vertical PT, design effective, increase',P0,target,add)
(o/'prestress_receipt.json').write_text(json.dumps(dict(R57_gravity_equilibrium_MN=P0,T078_design_effective_MN=target,central_increment_MN=add),indent=2))
