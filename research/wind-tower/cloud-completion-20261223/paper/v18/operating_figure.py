import numpy as np, pandas as pd,io
from pathlib import Path as P
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
mpl.rcParams.update({'font.family':['Microsoft YaHei','DejaVu Sans'],'font.size':9.6,'axes.unicode_minus':False,'text.color':'#172F47','axes.labelcolor':'#223F56','xtick.color':'#263F53','ytick.color':'#263F53','xtick.major.size':3,'ytick.major.size':3,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#8195a3','svg.fonttype':'none','svg.hashsalt':'a100_modal_20261227','pdf.fonttype':42})
a=pd.read_csv('operating_peaks.csv')
m=['U_m','A_abs_mps2','inner_VM_MPa','outer_VM_MPa']
labels=['参考点位移（m）','参考点加速度（m/s²）','法兰内区（MPa）','法兰外区（MPa）']
fig,ax=plt.subplots(2,2,figsize=(8.15,5.35))
fig.subplots_adjust(top=.91,left=.083,bottom=.09,right=.98,hspace=.32,wspace=.26)
for i,(q,k,lab) in enumerate(zip(ax.flat,m,labels)):
 for j,(wind,c,mk,s) in enumerate([('W09','#275880','o','9.343881 m/s'),('W11','#b84c26','^','11.4 m/s'),('W19','#067b70','s','19.20214 m/s')]):
    y=a[(a.metric==k)&(a.wind==wind)].sort_values('record')
    x=[int(r[-1])+.18*(j-1) for r in y.record]
    q.scatter(x,y.WE,edgecolors='white',linewidths=.5,c=c,s=32,label=s,marker=mk,zorder=3)
 q.set_ylabel(lab);q.set_xticks(range(1,8),['D0%d'%ix for ix in range(1,8)])
 q.set_xlim(.48,7.52);q.set_ylim(*[(1.2,3.85),(.25,3.6),(332,394),(115,231)][i])
 q.yaxis.grid(True,c='#d7dfe4',lw=.6);q.set_axisbelow(True)
 q.axvspan(6.54,7.5,color='#ebf3f5',lw=0,zorder=0)
 for r in [1,3,4]:q.text(r,.035,'×',color='#a74724',fontsize=9,ha='center',transform=q.get_xaxis_transform())
ax[0,0].legend(loc='lower center',bbox_to_anchor=(1.05,1.045),ncol=3,fontsize=9,frameon=False,handletextpad=.3)
for ext in ('svg','pdf','png'):fig.savefig('operating_multi.'+ext,dpi=270,bbox_inches='tight',facecolor='white')
