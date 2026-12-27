import numpy as np, pandas as pd,io
from pathlib import Path as P
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
mpl.rcParams.update({'font.family':['Microsoft YaHei','DejaVu Sans'],'font.size':9.6,'axes.unicode_minus':False,'text.color':'#172F47','axes.labelcolor':'#223F56','xtick.color':'#263F53','ytick.color':'#263F53','xtick.major.size':3,'ytick.major.size':3,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#8195a3','svg.fonttype':'none','svg.hashsalt':'a100_modal_20261227','pdf.fonttype':42})
from matplotlib import ticker
mpl.rcParams.update({'font.size':9.3,'svg.hashsalt':'a100_20261227_v18'})
navy='#234d73';teal='#08796e';orange='#b64f2c';grey='#e0e6e9';purple='#6e568c'
def save(fig,name):
 for fmt in ('svg','pdf','png'):fig.savefig(name+'.'+fmt,dpi=270,bbox_inches='tight',pad_inches=.065,facecolor='white')
 plt.close(fig)

d=pd.read_csv('inflow36_codes.csv')
ef=pd.read_csv('inflow36_effect.csv')
fig,(a,b)=plt.subplots(1,2,figsize=(8.76,3.86),gridspec_kw={'width_ratios':[1,1]})
fig.subplots_adjust(left=.125,right=.987,top=.82,bottom=.18,wspace=.45)
ms=['M_peak_MNm','M_mean_vector_MNm','M_fluct_rms_MNm','M_rms_MNm']
a.axvline(0,c='#7890a0',lw=.9,zorder=0)
for j,(v,col,sign) in enumerate(zip(sorted(d.speed_mps.unique()),[navy,orange,teal],['o','D','^'])):
  for i,key in enumerate(ms):
    u=d[(d.speed_mps==v)&(d.response==key)]
    x=u.change_pct
    y=i+.19*(j-1)
    a.plot([x.min(),x.max()],[y,y],c=col,lw=1.35,solid_capstyle='butt')
    a.scatter(np.median(x),y,s=34,c=col,marker=sign,edgecolor='white',linewidth=.38,zorder=3,label=('%g'%round(v,3))if i==0 else None)
a.set_yticks(range(4),['合弯矩峰值','均值向量模','波动均方根','总均方根'])
a.set_xlim(-21,68);a.set_xticks([-20,0,20,40,60])
a.set_ylim(3.55,-.55)
a.set_xlabel('极端相对正常湍流的配对变化 / %')
a.legend(frameon=False,loc='lower center',bbox_to_anchor=(.52,1.004),ncol=3,handletextpad=.12,columnspacing=1.,fontsize=8.9)
a.set_title('（a）塔底弯矩变化与风速（m/s）',fontsize=10.5,pad=25,loc='center')
ky=['U_peak_m','A_peak_mps2']+ms
for j,(tag,col,sign,lab) in enumerate(zip(['speed_mps','wind_type','seed'],[navy,orange,teal],['o','D','^'],['风速','湍流','种子'])):
   u=ef[ef.factor==tag].set_index('response').loc[ky]
   y=np.arange(len(ky))+.205*(j-1)
   b.hlines(y,u.main_LOO_min,u.main_LOO_max,lw=1.55,color=col)
   b.scatter(u.main_pct,y,s=30,c=col,marker=sign,edgecolor='white',lw=.4,zorder=3,label=lab)
b.set_title('（b）不同响应的主效应及删组复核',fontsize=10.5,pad=25)
b.set_xlabel('主效应方差份额 / %');b.set_xlim(-3,102);b.set_xticks(np.arange(0,101,20))
b.set_yticks(range(6),['塔顶位移','塔顶加速度','合弯矩峰值','均值向量模','波动均方根','总均方根']);b.set_ylim(5.57,-.55)
b.legend(frameon=False,loc='lower center',bbox_to_anchor=(.51,1.004),ncol=3,handletextpad=.13,columnspacing=1.40,fontsize=8.9)
for ax in a,b:
   ax.set_axisbelow(True);ax.grid(axis='x',color=grey,lw=.5)
   ax.tick_params(axis='y',length=0,pad=5)
save(fig,'inflow36')
