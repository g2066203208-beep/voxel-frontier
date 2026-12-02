import numpy as np,pandas as pd
from pathlib import Path
o=Path(__file__).resolve().parent
z=np.load(o/'all_native_rings.npz');p=z['p_MPa'];W=z['weights'];theta=np.arange(48)*2*np.pi/48;unit=np.exp(1j*theta[None,None,:,None]);mu=(W*p).sum(axis=(2,3));h=2*abs((W*p*unit).sum(axis=(2,3)));ratio=h/mu
rr=[]
for t,ts in enumerate(z['time']):
 for j,height in enumerate(z['height_m']):
  rr.append(dict(time=ts,upper=j+2,height=height,mean_MPa=mu[t,j],harmonic_MPa=h[t,j],relative_harmonic=ratio[t,j],minimum_MPa=p[t,j].min(),gapmax_mm=z['gap_mm'][t,j].max(),annulus_outer_m=z['radii_m'][j].max(),annulus_inner_m=z['radii_m'][j].min()))
r=pd.DataFrame(rr);r.to_csv(o/'pressure_harmonics.csv',index=False)
print(r.query('time==3.5').nlargest(5,'relative_harmonic').to_string(index=False));print(r.query('upper in [2,18] and time in [0,2.5,3,3.5,4,5]').to_string(index=False))
