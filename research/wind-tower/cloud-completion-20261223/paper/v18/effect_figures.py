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
def design():
 a=pd.read_csv('factor_main.csv');a=a[a.grid=='W50'];idx=['U160_m','A160_mps2','C31_dM_MNm','FL_dM_MNm','S01_dM_MNm','C31_S1_MPa','C31_S3_MPa','S01_VM_MPa','inner_VM_MPa','outer_VM_MPa','PTmax_MPa']
 lab=['机组相对位移','机组绝对加速度','C31 截面弯矩','法兰截面弯矩','S01 截面弯矩','C31 最大主应力','C31 最小主应力幅值','S01 等效应力','法兰内区等效应力','法兰外区等效应力','筋束最大应力']
 yaw=a[a.factor=='yaw'].set_index('metric').loc[idx];seed=a[a.factor=='seed'].set_index('metric').loc[idx]
 fig,(ax,bx)=plt.subplots(1,2,figsize=(8.48,4.12),gridspec_kw={'width_ratios':[1.16,1]})
 fig.subplots_adjust(left=.218,bottom=.145,top=.85,wspace=.133)
 y=np.arange(len(idx))
 xpos=np.zeros(len(y))
 for tag,col,v in [('偏航',orange,yaw.main_share_pct.values),('种子',navy,seed.main_share_pct.values),('交互','#8fb9b6',100-seed.main_share_pct.values-yaw.main_share_pct.values)]:
    ax.barh(y,v,left=xpos,color=col,height=.64,label=tag);xpos+=v
 for j,v in enumerate(yaw.main_share_pct):
    if v>14:ax.text(v/2,j,'%.1f'%v,ha='center',va='center',color='white',fontsize=8)
 ax.set_xlim(0,100);ax.set_xticks(range(0,101,20));ax.set_yticks(y,lab);ax.set_xlabel('方差份额（%）')
 bx.vlines([],0,0)
 bx.hlines(y,0,yaw.total_RMS_pct,color='#b9c5ce',lw=1.1)
 bx.scatter(yaw.total_RMS_pct,y,color=teal,s=28,label='含交互的偏航相对波动',zorder=3)
 for j,v in enumerate(yaw.total_RMS_pct):bx.text(v+.55,j,'%.2f'%v,va='center',ha='left',fontsize=8.4)
 bx.set_xlim(0,20.4);bx.set_xticks([0,5,10,15,20]);bx.set_yticks(y,[]);bx.set_xlabel('相对均方根（%）')
 for x in [ax,bx]:
    x.spines['left'].set_visible(False);x.tick_params(axis='y',length=0);x.set_ylim(len(y)-.46,-.62)
    x.legend(ncol=3,loc='lower center',bbox_to_anchor=(.5,1),frameon=False,fontsize=8.7,handletextpad=.4,columnspacing=1.1)
    for j in [1.5,4.5,7.5,9.5]:x.axhline(j,color=grey,lw=.75,zorder=0)
 save(fig,'wind_effects')
def combined():
 z=pd.read_csv('factor_within_record.csv');z=z[z.grid=='WE_3']
 idx=['U160','A160','base_dM','C31_dM','FL_dM','S01_dM','inner','outer','PTmax']
 labs=['机组相对位移','机组绝对加速度','基底弯矩','C31 截面弯矩','法兰截面弯矩','S01 截面弯矩','法兰内区等效应力','法兰外区等效应力','筋束最大应力']
 fig,(ax,bx)=plt.subplots(1,2,figsize=(8.6,3.6),gridspec_kw={'width_ratios':[1,1.38]})
 fig.subplots_adjust(left=.18,bottom=.17,top=.82,wspace=.10)
 a=pd.read_csv('factor_main.csv');v=a[(a.grid=='WE_3')&(a.factor=='eq')].set_index('metric').loc[idx]
 y=np.arange(len(idx));ax.barh(y,v.main_share_pct,color=navy,height=.61,label='地震记录主效应')
 for j,q in enumerate(v.main_share_pct):ax.text(q-2,j,'%.2f'%q,va='center',ha='right',color='white',fontsize=8.1)
 ax.set_xlim(0,100);ax.set_yticks(y,labs);ax.set_xlabel('全样本方差份额（%）')
 for f,n,c,m,off in zip(['yaw','onset','polarity','seed'],['偏航','起震时刻','极性','种子'],[orange,teal,navy,purple],['o','^','s','D'],[-.21,-.07,.07,.21]):
    x=z[z.factor==f].set_index('metric').loc[idx]
    bx.scatter(x.rms_pct_median,y+off,c=c,marker=m,s=26,linewidths=.4,edgecolors='white',label=n,zorder=2)
 bx.set_yticks(y,[]);bx.set_xlim(-.6,17.15);bx.set_xticks([0,4,8,12,16]);bx.set_xlabel('固定记录后的相对均方根中位数（%）')
 for a in [ax,bx]:
    a.tick_params(axis='y',length=0);a.spines['left'].set_visible(False);a.set_ylim(len(idx)-.47,-.59)
    a.legend(ncol=4,frameon=False,loc='lower center',bbox_to_anchor=(.5,1.005),fontsize=8.5,handletextpad=.24,columnspacing=.65,handlelength=1.5)
    for j in [1.5,5.5,7.5]:a.axhline(j,color=grey,lw=.8,zorder=0)
 save(fig,'mixed_effects')
def construct():
 x=pd.read_csv('structure_tradeoffs.csv').set_index('case').loc['W09 W15 W19 W24 E07 C09 C11 C15 C19 C24'.split()]
 fig,(ax,bx)=plt.subplots(1,2,figsize=(8.25,3.7),gridspec_kw={'width_ratios':[1.65,1]})
 fig.subplots_adjust(left=.105,top=.82,bottom=.16,wspace=.16)
 y=np.arange(len(x))
 for name,l,col,m,off in zip(['d_plate','d_outer','d_S01','d_C31_tens','d_C31_comp'],['全板','外区','S01','C31 拉','C31 压'],[navy,orange,purple,teal,'#7895a4'],['o','^','D','s','v'],[0,0,0,-.09,.09]):
    ax.scatter(x[name],y+off,c=col,s=24,marker=m,label=l,zorder=3)
 ax.axvline(0,color='#94a2b3',lw=1);ax.set_yticks(y,x.index);ax.set_xlim(-8,10)
 ax.set_xticks([-8,-4,0,4,8]);ax.set_xlabel('IR120 相对 A100 的应力变化（%）')
 bx.hlines(y,0,x.d_ratio,color='#b6c4c8',lw=1.05);bx.scatter(x.d_ratio,y,color=orange,marker='o',s=24,label='全板峰值与模型屈服值之比')
 for j,v in enumerate(x.d_ratio):bx.text(v+.011,j,'%.3f'%v,ha='left',va='center',fontsize=8)
 bx.set_yticks(y,[]);bx.set_xlim(-.005,.26);bx.set_xticks([0,.1,.2]);bx.set_xlabel('名义应力比相对变化（%）')
 for a in [ax,bx]:
    a.tick_params(axis='y',length=0);a.spines['left'].set_visible(False);a.set_ylim(len(x)-.47,-.58)
    for j in [3.5,4.5]:a.axhline(j,color=grey,lw=.9,zorder=0)
    a.legend(ncol=5,frameon=False,loc='lower center',bbox_to_anchor=(.5,1.005),fontsize=8.4,handletextpad=.23,columnspacing=.6,handlelength=1.1)
 save(fig,'structural_tradeoffs')
if __name__=='__main__':design();combined();construct()
