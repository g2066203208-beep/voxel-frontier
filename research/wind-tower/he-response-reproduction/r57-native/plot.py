from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
w=Path('work/he_modal')
p=pd.read_csv(w/'pushover.csv')
ref=pd.read_csv('work/he_stiff/curve.csv')
limit=min(.50,p.ring_increment_m.max())
x=p.ring_increment_m.to_numpy();y=p.force_kN.to_numpy()
levels=[v for v in [.1,.2,.3,.4,.5] if v<=limit]
res=pd.DataFrame({'ring_m':levels,'R57_kN':np.interp(levels,x,y),'He_kN':np.interp(levels,ref.u,ref.F_kN)})
res['difference_pct']=100*(res.R57_kN/res.He_kN-1)
res.to_csv(w/'matched_displacements.csv',index=False)
print(res.to_string(index=False))
fig,ax=plt.subplots(1,3,figsize=(11.5,3.4),layout='constrained')
a=ax[0];r=ref[ref.u<=max(x)+.02];a.plot(r.u,r.F_kN,label='He, Fig. 4-8',color='black');a.plot(x,y,'o-',ms=3,label='R57, nonlinear');a.set(xlabel='Tower-top displacement (m)',ylabel='Lateral force (kN)');a.legend(fontsize=8)
a=ax[1];s=pd.read_csv(w/'mode-shape.csv');a.plot(s.He,s.height,color='black',label='He, fitted shape');a.plot(s.R57,s.height,'o',ms=2.7,label='R57');a.set(xlabel='Normalized modal displacement',ylabel='Elevation (m)');a.legend(fontsize=8)
a=ax[2];v=pd.read_csv(w/'window_test.csv').query("output=='RNA' and scaling=='full' and PGA>3.0999")
for j,(name,sub) in enumerate(v.groupby('station')):
 for delta,(scale,group) in zip([-.12,.12],sub.groupby('stiffness')):
  a.plot([j+delta]*2,[group.swing.min(),group.swing.max()],'-_',color=('tab:orange' if scale<1 else 'tab:blue'),label=('Adjusted stiffness' if scale<1 else 'Native stiffness') if j==0 else None)
 a.plot(j,sub.He_swing.iloc[0],'kx',label='He, Fig. 5-7' if j==0 else None)
a.set(xticks=[0,1],xticklabels=['San Onofre','Whittier'],ylabel='Nacelle peak-to-peak motion (m)',xlim=(-.45,1.45));a.legend(fontsize=7)
for k,a in enumerate(ax):a.set_title('('+chr(97+k)+')',loc='left');a.grid(alpha=.2)
fig.savefig(w/'verification.png',dpi=220)
