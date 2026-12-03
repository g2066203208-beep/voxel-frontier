from pathlib import Path
import numpy as np,pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
w=Path('work/he_stiff');a=pd.read_csv(w/'predictions.csv');b=pd.read_csv(w/'earthquake.csv').query("modes==30 and scaling=='scale_full_then_cut'")
plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':9})
fig,ax=plt.subplots(1,2,figsize=(8.3,3.2),layout='constrained')
for k,t in [(1,'外径解释'),(2,'半径解释')]:
 d=a[a.steel_factor==k];ax[0].plot(d.cutoff_m,d.predicted_Hz,'o-',label=t)
ax[0].axhline(.1361,color='k',ls='--',label='何文 Abaqus');ax[0].set(xlabel='推覆曲线拟合上限 / m',ylabel='一阶频率 / Hz');ax[0].legend(frameon=False)
ax[1].bar(range(4),b.U_m,color=['#346780']*2+['#ac633c']*2);ax[1].scatter(range(4),[.79,.79,.15,.15],marker='_',s=260,color='black',label='何文非线性模型（含风）');ax[1].set(xticks=range(4),xticklabels=['N33E','N57W','S37E','S53W'],xlabel='San Onofre                    Whittier Narrows',ylabel='塔顶前后位移极值 / m');ax[1].legend(frameon=False)
fig.savefig(w/'静力辨识与动力对照.png',dpi=250)
