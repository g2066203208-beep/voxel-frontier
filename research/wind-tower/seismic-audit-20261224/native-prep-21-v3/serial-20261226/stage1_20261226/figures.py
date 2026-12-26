"""Produce thesis graphics from validated CSV. Rendered PNGs for review, PDF and editable SVG for reuse."""
import os,sys
from pathlib import Path
os.environ['MPLCONFIGDIR']=str(Path('mpl').resolve())
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import numpy as np,pandas as pd
mpl.rcParams.update({'svg.fonttype':'none','svg.hashsalt':'WT52_I8R','pdf.fonttype':42,'font.family':['Microsoft YaHei','DejaVu Sans'],'font.size':10,'axes.unicode_minus':False,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':'#a8b4bd','axes.labelcolor':'#152e42','text.color':'#152e42','xtick.color':'#30495b','ytick.color':'#30495b','xtick.major.size':0,'ytick.major.size':0})
blue='#22598b';red='#b34325';teal='#08796e';gray='#788991'
def canvas():
 fig,axes=plt.subplots(2,2,figsize=(9.6,6.1))
 fig.subplots_adjust(left=.081,right=.973,top=.93,bottom=.115,hspace=.47,wspace=.24)
 for ax in axes.flat:
  ax.set_axisbelow(True);ax.grid(axis='y',color='#dce4e8',lw=.7)
 return fig,list(axes.flat)
def export(fig,f):
 for ext in ['png','pdf','svg']:
  fig.savefig(f+'.'+ext,dpi=175,metadata={'Date':None} if ext=='svg' else {})
 plt.close(fig)
def bar(a,x,v,which,cap):
 a.set_title(cap,loc='left',fontsize=11,pad=8)
 bars=a.bar(x,v,color=[which if k==v.argmax() else blue for k in range(len(v))],width=.63)
 a.set_ylim(0,1.23*max(v));a.bar_label(bars,labels=['%.2f'%e if max(v)<20 else '%.1f'%e for e in v],padding=2,fontsize=8.1)
def one():
 z=pd.read_csv('peaks7.csv')
 fig,aa=canvas()
 for ax,k,title,col in zip(aa,['PGA_h_mps2','top158_U_m','out_VM_MPa','C31_S1_MPa'],['（a）水平合成地面加速度峰值 / (m/s²)','（b）158 m 塔顶环相对位移峰值 / m','（c）法兰外区等效应力峰值 / MPa','（d）混凝土顶节最大主应力 / MPa'],[teal,red,red,red]):
  bar(ax,z.record,z[k].to_numpy(),col,title)
 fig.text(.081,.027,'A100 原方向七波对比    |    地面输入间隔 0.005 s，结构场间隔 0.25 s。各项独立取峰，颜色标出本项最大值。',fontsize=9)
 export(fig,'seven')
def two():
 z=pd.read_csv('angles_rna7.csv');z=z[z['eq']=='R05']
 p=pd.read_csv('angles_local7.csv');p=p[p['eq']=='R05']
 w=pd.read_csv('angles_50.csv');w=w[w['eq']=='R05']
 s=pd.read_csv('plate48_wind_R05.csv');s=s[s.wind.str.startswith('U50')]
 fig,ax=canvas()
 def periodic(a,d,k,name,c,band=False,style='-'):
  g=d.groupby('deg')[k];xx=np.r_[g.mean().index,360];close=lambda y:np.r_[y.values,y.iloc[0]]
  if band:a.fill_between(xx,close(g.min()),close(g.max()),color=c,alpha=.14)
  a.plot(xx,close(g.median()),style,color=c,label=name,lw=1.65)
 periodic(ax[0],z,'U','单震',blue);periodic(ax[0],w,'U','风震叠加',red,True)
 periodic(ax[1],z,'A','单震',blue);periodic(ax[1],w,'A','风震叠加',red,True)
 periodic(ax[2],p,'inner','内区',teal);periodic(ax[2],p,'outer','外区',red,False,'--');periodic(ax[2],p,'S01','钢塔底节',blue,False,':')
 periodic(ax[3],s,'inner','内区',teal,True);periodic(ax[3],s,'outer','外区',red,True,'--')
 for i,(a,cap) in enumerate(zip(ax,['（a）160 m 参考点相对位移峰值 / m','（b）160 m 参考点绝对加速度峰值 / (m/s²)','（c）单震各区监测点等效应力峰值 / MPa','（d）风震叠加法兰 48 点等效应力峰值 / MPa'])):
  a.set_title(cap,loc='left',fontsize=10.4,pad=9);a.set_xticks(np.arange(0,361,60));a.set_xlim(0,360)
  a.margins(y=.19);a.legend(ncols=3,fontsize=8,loc='upper center',bbox_to_anchor=(.5,1.04),frameon=True,framealpha=.9,edgecolor='none',handlelength=1.5,columnspacing=1)
  if i>1:a.set_xlabel('双水平地震记录旋转角 / (°)',labelpad=4)
 fig.subplots_adjust(bottom=.165,hspace=.45)
 fig.text(.08,.031,'R05 与 50 m/s 停驻风    |    30 s 起震。带状区间为 12 个风样本的最小值至最大值，带内曲线为中位数。仅用于方向筛查。',fontsize=8.4)
 export(fig,'direction_R05')
if __name__=='__main__':
 one()
 if Path('plate48_wind_R05.csv').exists():two()