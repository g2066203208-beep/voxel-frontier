"""Figures for chapter 5 from native paired results."""
import os
from pathlib import Path
os.environ['MPLCONFIGDIR']=str(Path('mpl').resolve())
import numpy as np,pandas as pd,matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
mpl.rcParams.update({'svg.fonttype':'none','svg.hashsalt':'wt52s','pdf.fonttype':42,'font.family':['Microsoft YaHei','DejaVu Sans'],'font.size':9,'axes.unicode_minus':False,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':'#a7b8be','axes.labelcolor':'#21364b','text.color':'#21364b','xtick.color':'#31495b','ytick.color':'#31495b','xtick.major.size':0,'ytick.major.size':0})
blue='#245f8a';teal='#087a70';red='#b4462b'
r=pd.read_csv('mat_ratios.csv')
ini=pd.read_csv('mat_initial.csv').query("step=='Gravity'")
fig,axs=plt.subplots(1,3,figsize=(9.65,3.35),gridspec_kw={'width_ratios':[.86,1.4,1.36]})
fig.subplots_adjust(left=.06,right=.973,bottom=.26,top=.83,wspace=.3)
a,b,c=axs
for ax,l in zip(axs,('(a)  法兰初始 PEEQ','(b)  内区总等效应力与屈服输入之比','(c)  外区监测点峰值变化')):
 ax.set_title(l,fontsize=9.2,loc='left',pad=12);ax.grid(axis='y',color='#d9e3eb',linewidth=.52);ax.set_axisbelow(True)
a.bar([0,1],ini.PEEQ_max*1000,width=.59,color=[blue,teal])
for j,v in enumerate(ini.PEEQ_max*1000):a.text(j,v+.055,'%.3f'%v,ha='center')
a.set_xticks([0,1],['Q355','Q420N']);a.set_ylim(0,1.83);a.set_ylabel('PEEQ（×10⁻³）')
a.set_xlabel('重力平衡末态',labelpad=7)
x=np.arange(3)
for group,dx,col,name in [('A100',-.13,blue,'Q355'),('N100',.13,teal,'Q420N')]:
 d=r[(r.model==group)&(r.zone=='inner')]
 b.scatter(x+dx,d.ratio,c=col,s=24,label=name,zorder=4,marker='o' if dx<0 else 'D')
 for i,y in enumerate(d.ratio):b.text(i+dx,y+(.008 if dx<0 else (-.021 if i==0 else -.009)),'%.3f'%y,color=col,ha='center',va='bottom' if dx<0 else 'top',fontsize=8)
b.set_ylim(.964,1.172);b.set_xlim(-.51,2.5);b.axhline(1.,lw=.8,color='#9f473d',ls='--');b.set_yticks([1,1.05,1.10,1.15])
b.legend(loc='upper left',bbox_to_anchor=(-.055,.88),frameon=False,fontsize=8,handletextpad=.23,markerscale=.85)
m=r[r.zone=='outer'].pivot(index='step',columns='model',values='total_MPa').loc[['E_D05','W_114','WE_114_D05']]
dv=m.N100-m.A100
c.bar(x,dv,width=.56,color=teal);c.set_ylim(0,1.05);c.set_ylabel('换材后与原构造之差（MPa）',labelpad=3)
for j,v in enumerate(dv):c.text(j,v+.035,'%+.3f'%v,ha='center',fontsize=8.5)
for ax in b,c:
 ax.set_xticks(x,['单震','单风','组合'])
 ax.set_xlabel('共同监测点，步距 0.05 s',labelpad=7)
fig.savefig('mat_response.svg',metadata={'Date':None})
fig.savefig('mat_response.pdf',metadata={'CreationDate':None})
fig.savefig('mat_response.png',dpi=135)
