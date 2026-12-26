"""Figures for chapters 4 and 5 from matched A100 records."""
import os
from pathlib import Path
os.environ['MPLCONFIGDIR']=str(Path('mpl').resolve())
import numpy as np,pandas as pd,matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
mpl.rcParams.update({'svg.fonttype':'none','svg.hashsalt':'wt52s','pdf.fonttype':42,'font.family':['Microsoft YaHei','DejaVu Sans'],'font.size':9,'axes.unicode_minus':False,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':'#a7b8be','axes.labelcolor':'#21364b','text.color':'#21364b','xtick.color':'#31495b','ytick.color':'#31495b','xtick.major.size':0,'ytick.major.size':0})
blue='#245f8a';teal='#087a70';red='#b4462b'
fig,axs=plt.subplots(1,2,figsize=(9.5,3.95),gridspec_kw={'width_ratios':[1.22,1]})
fig.subplots_adjust(left=.13,right=.97,top=.87,wspace=.28,bottom=.21)
a,b=axs
a.set_title('(a)  50 m/s 同风场偏航从 −8° 变至 +8°',loc='left',fontsize=10,pad=9)
w=pd.read_csv('wind_yaw.csv');w=w[w.speed_mps==50]
lab=['参考点加速度','基底弯矩','参考点位移','法兰外区应力','C31 最大主应力','S01 等效应力','C31 截面弯矩']
for i,k in enumerate(['A160_mps2','base_dM_MNm','U160_m','outer_VM_MPa','C31_S1_MPa','S01_VM_MPa','C31_dM_MNm']):
 z=w[w.metric==k].sort_values('seed_index').change_pct
 assert len(z)==6
 a.plot([z.min(),z.max()],[i]*2,c='#b8c2ca',lw=1)
 a.scatter(z,i+np.array([-.06,.05,0,-.048,.065,0]),s=17,color=blue,zorder=3)
 a.scatter(z.median(),i,c=red,s=38,marker='D',zorder=4)
a.axvline(0,c='#72838c',lw=.9);a.set_ylim(6.55,-.55);a.set_yticks(np.arange(7),lab);a.set_xlabel('峰值相对变化 / %')
a.text(.02,-.25,'蓝点为各随机种子，红色菱形为六对样本的中位数。',transform=a.transAxes,fontsize=8)
v=pd.read_csv('eq_profile.csv')
b.set_title('(b)  八度罕遇七波沿高加速度包络',fontsize=10,loc='left',pad=9)
b.grid(axis='y',color='#dfe6ea',lw=.6);b.set_axisbelow(True)
b.plot(v.A_mps2,v.y_m,c='#aebec7',lw=1)
for k,c in zip(['R02','R04','R05'],[red,blue,teal]):
 z=v[v.A_wave==k];b.scatter(z.A_mps2,z.y_m,s=14,color=c,label=k)
b.set_xlim(0,12.6);b.set_ylim(-3,166);b.set_yticks([0,40,80,123.5,158],['0','40','80','123.5','158'])
b.set_ylabel('高度 / m');b.set_xlabel('水平绝对加速度峰值 / (m/s²)')
b.legend(ncol=3,loc='upper center',bbox_to_anchor=(.5,-.16),frameon=False)
b.annotate('R02   11.04 m/s²',xy=(11.0379,123.5),xytext=(0.25,110),arrowprops=dict(arrowstyle='-',color=red),color=red)
for f in ['svg','pdf','png']:fig.savefig('loads_stage1.'+f,bbox_inches='tight',dpi=135,pad_inches=.09)
