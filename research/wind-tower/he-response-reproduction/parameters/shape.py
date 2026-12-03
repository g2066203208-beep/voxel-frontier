from pathlib import Path
import pandas as pd,numpy as np
outdir=Path('outputs/何原型参数与复现');bars=pd.read_csv(outdir/'逐节实测配筋.csv');summary=[]
script=Path('work/he_response/beam.py').read_text(encoding='utf-8-sig').split('df=pd.DataFrame')[0]
script=script.replace('for k in [1,2,4]:','for k in [2,4]:')
script=script.replace('    ke=E*I', '''    if not steel and reinforced:
     row=bars.iloc[j];As=row.bar_area_m2*(row.inner+row.outer);Is=row.bar_area_m2*(row.inner*row.r_inner_m**2+row.outer*row.r_outer_m**2)/2
     I+=(2e11/E-1)*Is;A+=(7850/rho-1)*As
    ke=E*I''')
i=script.index('  om2=eigh');script=script[:i]+'''  ev,vec=eigh(K[2:,2:],M[2:,2:],subset_by_index=[0,0]);f=np.sqrt(ev[0])/(2*np.pi)
  u=np.r_[0,vec[::2,0]];u/=u[-1];hn=np.r_[0,geom.z_top_m.values]/158.
  obs=-.99689*hn**6+3.31473*hn**5-4.57971*hn**4+3.08299*hn**3+.17888*hn**2;obs/=obs[-1]
  v=u[::k];mac=(v@obs)**2/((v@v)*(obs@obs));summary.append([reinforced,steel_factor,k,f,mac,np.max(abs(v-obs)),v[31],obs[31]])'''
for reinforced in [False,True]:exec(script)
out=pd.DataFrame(summary,columns='use_project_bars steel_diameter_multiplier elements_per_segment f1_Hz shape_MAC max_normalized_shape_gap U112_model U112_reference'.split());out.to_csv(outdir/'配筋与振型独立核查.csv',index=False);print(out[out.elements_per_segment==4].to_string(index=False))
