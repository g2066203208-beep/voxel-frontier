from pathlib import Path
import numpy as np,pandas as pd
from PIL import Image
from scipy.linalg import solve,eigh
root=Path('work/he_stiff')
rgb=np.asarray(Image.open(root/'push.png').convert('RGB'),dtype=int);R,G,B=rgb.transpose(2,0,1)
mask=(R>210)&(R-G>65)&(G-B>40)
ys,xs=np.where(mask)
use=(xs>=145)&(xs<=696)&(ys>=180) # lower window alone misses stiffness roll-off beyond 1.5 m
use=(xs>=145)&(xs<=696)&~((xs<352)&(ys<108))
points=pd.DataFrame({'x':xs[use],'y':ys[use]}).groupby('x',as_index=False).y.median()
points['u']=(points.x-145)*4/551;points['F_kN']=(339-points.y)*1750/299;points.to_csv(root/'curve.csv',index=False)
slopes={}
for cutoff in [.25,.5,.75,1.]:
 ss=points[(points.u>0)&(points.u<=cutoff)];slopes[cutoff]=float(ss.u@ss.F_kN/(ss.u@ss.u))
print(slopes)
# Assemble the same locked section and cage as the previous independent check.
bars=pd.read_csv('outputs/何原型参数与复现/逐节实测配筋.csv')
src=Path('work/he_response/beam.py').read_text(encoding='utf-8-sig')
src=src[:src.index('  om2=eigh')].replace('for k in [1,2,4]:','for k in [4]:')
src=src.replace('    ke=E*I','''    if not steel:
     row=bars.iloc[j];As=row.bar_area_m2*(row.inner+row.outer);Is=row.bar_area_m2*(row.inner*row.r_inner_m**2+row.outer*row.r_outer_m**2)/2
     I+=(2e11/E-1)*Is;A+=(7850/rho-1)*As
    ke=E*I''')
src+='''
  k0=K[2:,2:];m0=M[2:,2:];unit=np.zeros(len(k0));unit[-2]=1.;v=solve(k0,unit,assume_a='pos');kt=1/v[-2]
  ev,vec=eigh(k0,m0,subset_by_index=[0,0]);mass=1/vec[-2,0]**2
  for cutoff,ks in slopes.items():
   scale=ks*1000/kt;f=np.sqrt(ev[0]*scale)/(2*np.pi);rows_out.append([steel_factor,cutoff,ks,kt/1000,scale,mass,f,100*(f/.1361-1)])
'''
rows_out=[];exec(src)
pd.DataFrame(rows_out,columns='steel_factor cutoff_m kref_kN_m raw_kN_m stiffness_scale modal_mass_kg predicted_Hz diff_pct'.split()).to_csv(root/'predictions.csv',index=False)
print(pd.read_csv(root/'predictions.csv').round(4).to_string(index=False))
