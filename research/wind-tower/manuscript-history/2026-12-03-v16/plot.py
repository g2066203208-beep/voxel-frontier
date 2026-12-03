from pathlib import Path
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
w=Path('work/v16');root=Path('outputs/混塔局部传力核验');o=Path('outputs/学位论文修订V16');(o/'figures').mkdir(parents=True,exist_ok=True)
native=pd.read_csv(root/'all_native_joints.csv');arr=np.load(root/'all_native_rings.npz');rows=[]
for t in [4.5,5.]:
 for L in [.91,1.82]:
  p=root/'bench_96.csv' if (t,L)==(5.,.91) else w/f't{t}_L{L}'/'bench_96.csv'
  d=pd.read_csv(p)
  for upper in [2,17,18,31]:
   g=d[d.upper==upper].set_index('step');v=g.loc['LOW_PRELOAD'];n=native[(native.time==t)&(native.upper==upper)].iloc[0]
   rows.append(dict(time_s=t,L_m=L,height_m=n.elevation_m,upper=upper,area_native_pct=100*n.CAREA_over_initial,area_local_pct=100*v.CAREA_m2/g.loc['CENTER'].CAREA_m2,gap_native_mm=max(0,n.native_max_COPEN_mm),gap_local_mm=v.max_gap_mm,pressure_native_MPa=arr['p_MPa'][list(arr['time']).index(t),upper-2].max(),pressure_local_MPa=v.peak_MPa))
df=pd.DataFrame(rows);df.to_csv(w/'截面配对结果.csv',index=False,encoding='utf-8-sig');plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':9})
fig,axes=plt.subplots(1,3,figsize=(8,3.2),layout='constrained')
for ax,(k,unit,label) in zip(axes,[('area','pct','剩余面积 / %'),('gap','mm','最大开口 / mm'),('pressure','MPa','峰值压力 / MPa')]):
 x=k+'_native_'+unit;y=k+'_local_'+unit
 for (t,L),g in df.groupby(['time_s','L_m']):
  ax.scatter(g[x],g[y],s=27,marker='o' if t==4.5 else 's',facecolors='none' if L==.91 else '#286090',edgecolors='#286090',label=f'{t:.1f} s，{L:.2f} m')
 low,high=df[[x,y]].min().min(),df[[x,y]].max().max();pad=max(.01,(high-low)*.08);ax.plot([low-pad,high+pad],[low-pad,high+pad],'--',color='.5',lw=1);ax.set(xlim=(low-pad,high+pad),ylim=(low-pad,high+pad),xlabel='整塔'+label,ylabel='试件'+label,aspect='equal');ax.xaxis.set_major_locator(MaxNLocator(4));ax.yaxis.set_major_locator(MaxNLocator(4))
handles,labels=axes[-1].get_legend_handles_labels();fig.legend(handles,labels,loc='outside lower center',ncols=4,fontsize=8,frameon=False)
fig.savefig(o/'figures/整塔与截面试件同期比较.png',dpi=300);plt.close(fig)
for L,g in df.groupby('L_m'):
 print(L,[(k,round((g[k+'_local_'+u]-g[k+'_native_'+u]).abs().mean(),4)) for k,u in [('gap','mm'),('area','pct'),('pressure','MPa')]])
