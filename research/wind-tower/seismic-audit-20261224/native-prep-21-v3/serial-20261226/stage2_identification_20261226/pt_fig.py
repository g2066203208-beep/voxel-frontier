"""Figures for chapter 5 from native paired results."""
import os
from pathlib import Path
os.environ['MPLCONFIGDIR']=str(Path('mpl').resolve())
import numpy as np,pandas as pd,matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
mpl.rcParams.update({'svg.fonttype':'none','svg.hashsalt':'wt52s','pdf.fonttype':42,'font.family':['Microsoft YaHei','DejaVu Sans'],'font.size':9,'axes.unicode_minus':False,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':'#a7b8be','axes.labelcolor':'#21364b','text.color':'#21364b','xtick.color':'#31495b','ytick.color':'#31495b','xtick.major.size':0,'ytick.major.size':0})
blue='#245f8a';teal='#087a70';red='#b4462b'

def finish(n):
 fig.savefig(n+'.pdf',metadata={'CreationDate':None})
 fig.savefig(n+'.svg',metadata={'Date':None})
 fig.savefig(n+'.png',dpi=125)
 plt.close(fig)
blue='#235788';teal='#087a70';red='#b4462b'
def panel(left=.14):
 global fig
 fig,ax=plt.subplots(1,2,figsize=(9.3,3.59))
 fig.subplots_adjust(left=left,right=.975,top=.86,bottom=.20,wspace=.37)
 for a in ax:
  a.set_axisbelow(True)
  a.grid(axis='x',color='#e3e8ed',lw=.7)
 return ax
a,b=panel(.16)
d=pd.read_csv('pt_sensitivity.csv').set_index('metric')
m=['Gravity_PEEQ_peak','Gravity_PT_MN','C31_compression_MPa','C31_tension_MPa','outer_sample_total_VM_MPa','S01_VM_MPa','inner_sample_total_VM_MPa','RNA_Urel_m']
y=np.arange(len(m))[::-1]
for c,x,off,label in [(red,'hi_pct',.14,'初应力 +1%'),(blue,'lo_pct',-.14,'初应力 −1%')]:
 a.barh(y+off,d.loc[m,x],height=.245,color=c,label=label)
a.axvline(0,lw=.75,c='#4a6078')
a.set_yticks(y,['法兰初始 PEEQ 峰值','重力平衡后筋束合力','C31 主压幅值','C31 主拉应力','法兰外区监测点','S01 等效应力','法兰内区监测点','RNA 相对位移'])
a.set_xlim(-4.4,4.4)
a.set_xlabel('相对基准值变化率（%）')
a.set_title('(a)  初应力两侧扰动的影响',loc='left',pad=13,fontsize=10)
a.legend(loc='lower left',bbox_to_anchor=(.0,-.002),fontsize=7.3,handlelength=1.1,borderpad=.15,frameon=False)
mesh=pd.read_csv('pt_mesh.csv').set_index('model').loc[['L3','L6','P100','C96']]
for k,c,lab,mk in [('peak',red,'峰值','o'),('Q99',blue,'体积加权 99% 分位','s')]:
 b.plot(mesh[k].to_numpy()*1000,np.arange(4)[::-1],lw=1.35,marker=mk,ms=5,color=c,label=lab)
 for i,v in enumerate(mesh[k]*1000):
  b.text(v+.09,3-i,format(v,'.3f'),va='center',color=c,fontsize=8)
b.set_yticks(np.arange(4)[::-1],['3 / 24 / 48','6 / 24 / 48','6 / 48 / 48','6 / 48 / 96'])
b.set_ylim(-.85,3.5);b.set_xlim(.45,3.76)
b.legend(loc='lower center',ncol=2,fontsize=7.4,frameon=False)
b.set_xlabel('重力平衡后法兰 PEEQ（×10⁻³）')
b.set_title('(b)  法兰层数 / 钢塔分段 / C31 分段',loc='left',pad=13,fontsize=10)
finish('pt_response')
a,b=panel(.095)
pair=pd.read_csv('legacy_paired.csv').pivot(index='case',columns='metric',values='delta_pct').loc[['W09','W15','W19','W24','E07','C09','C11','C15','C19','C24']]
y=np.arange(10)[::-1]
for ax in a,b:
 ax.set_ylim(-.65,10.7)
 ax.axvline(0,c='#4a6078',lw=.7)
 ax.set_yticks(y,pair.index)
 for h in (4.5,5.5):ax.axhline(h,color='#bccad5',lw=.7,ls='--')
 ax.set_xlabel('IR120 相对 A100 变化率（%）')
for ax,items in [(a,[('plate_MPa','法兰全域',blue),('outer_MPa','法兰外区',red)]),(b,[('s01_vm_MPa','S01 等效',blue),('c31_Smax_MPa','C31 主拉',teal),('c31_Smin_MPa','C31 主压幅值',red)])]:
 for j,(k,label,c) in enumerate(items):
  v=pair[k]
  ax.scatter(v,y,color=c,label=label,s=22,marker=['o','s','^'][j],zorder=3)
 ax.legend(loc='upper center',ncol=len(items),fontsize=7.3,frameon=False,columnspacing=.85,handletextpad=.25)
a.set_xlim(-8,11);b.set_xlim(-4.7,.45)
a.set_title('(a)  法兰等效应力峰值',loc='left',pad=12,fontsize=10)
b.set_title('(b)  上部钢塔与下部混凝土顶节应力峰值',loc='left',pad=12,fontsize=10)
finish('pt_legacy')
