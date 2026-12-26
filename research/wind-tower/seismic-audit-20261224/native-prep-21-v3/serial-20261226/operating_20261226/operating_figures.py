"""Derived graphs from the verified histories. These are not Abaqus contours."""
from pathlib import Path
import os
os.environ['MPLCONFIGDIR']=str(Path('mpl').resolve())
import numpy as np,pandas as pd,matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
mpl.rcParams.update({'svg.fonttype':'none','svg.hashsalt':'wt52','pdf.fonttype':42,'font.family':['Microsoft YaHei','DejaVu Sans'],'font.size':9.5,'axes.unicode_minus':False,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':'#9bacb4','axes.labelcolor':'#21364b','text.color':'#21364b','xtick.color':'#31495b','ytick.color':'#31495b','xtick.major.size':0,'ytick.major.size':0})
teal,blue,red='#16776d','#315989','#b24727'
def save(fig,name):
 for ext in ['svg','pdf','png']:
  fig.savefig(name+'.'+ext,dpi=170 if ext=='png' else 300,bbox_inches='tight',pad_inches=.09)
 plt.close(fig)
def grid(ax):
 ax.grid(axis='y',lw=.6,color='#dbe3e6')
 ax.set_axisbelow(True)
r=pd.read_csv('../stage1_20261226/levels_peaks.csv')
fig,axs=plt.subplots(1,2,figsize=(9.3,3.7))
fig.subplots_adjust(wspace=.22,bottom=.22,top=.84)
for ax,field,title in zip(axs,['U_m','A_abs_mps2'],['(a)  水平相对位移峰值 / m','(b)  水平绝对加速度峰值 / (m/s²)']):
 grid(ax);ax.set_title(title,loc='left',fontsize=11,pad=12)
 for i,s in enumerate('FDR'):
  for j,n in enumerate('678'):
   q=r[r.scenario=='I'+n+s].sort_values(field)
   v=q[field].to_numpy();assert len(v)==7
   x=i*4+j;color=[teal,blue,red][i]
   ax.plot([x,x],[v.min(),v.max()],color=color,lw=.9,zorder=2)
   ax.scatter(x+np.array([-.11,0,.11,-.06,.06,0,0]),v,s=17,c='white',edgecolors=color,lw=1,zorder=4)
   ax.plot([x-.26,x+.26],[v.mean()]*2,c=color,lw=2.3,zorder=5)
   if j==2:ax.annotate(q.iloc[-1].record,(x,v[-1]),xytext=(0,6),textcoords='offset points',ha='center',color=color,fontsize=8.8)
  ax.text(i*4+1,-.15,['多遇','设防','罕遇'][i],transform=ax.get_xaxis_transform(),ha='center',color=color)
 ax.set_xticks([4*i+j for i in range(3) for j in range(3)],['6度','7度','8度']*3,fontsize=8)
 ax.set_ylim(-.14,10.8 if field.startswith('A') else 9.5)
fig.text(.11,.01,'圆点为单条记录峰值，短横线为七波均值。各水准内三个烈度沿用同一组波形。',fontsize=9)
save(fig,'nine_levels')
q=pd.read_csv('native_frames.csv');v=q[q.step=='WE']
fig,axs=plt.subplots(2,2,figsize=(9.5,5.8))
fig.subplots_adjust(wspace=.21,hspace=.47,top=.94,bottom=.16)
for ax,field,title in zip(axs.flat,['T158_U','C31_dM','C31_P1','S01_VM'],['(a)  158 m 塔顶水平相对位移 / m','(b)  C31 上部截面水平弯矩增量模 / (MN·m)','(c)  C31 最大主应力 / MPa','(d)  S01 最大等效应力 / MPa']):
 grid(ax);ax.set_title(title,loc='left',fontsize=10.5,pad=9)
 for tag,c,style,lw,label in [('E',teal,'-',.8,'纯震'),('W',blue,'-',1.2,'纯风'),('WE',red,'--',1.05,'风震组合')]:
  a=q[q.step==tag];ax.plot(a.global_s,a[field],style,lw=lw,color=c,label=label)
 peak=v.loc[v[field].idxmax()];t=peak.global_s
 ax.scatter(t,peak[field],c=red,s=19,zorder=4)
 ax.set_ylim(0,peak[field]*1.24)
 ax.text(t,peak[field]*1.06,('%g s'%t),ha='center',color=red)
 ax.set_xticks([30,50,70,90,110,130]);ax.set_xlim(30,135);ax.set_xlabel('自风加载起的时间 / s')
fig.legend(*axs[0,0].get_legend_handles_labels(),loc='lower left',bbox_to_anchor=(.095,.014),ncol=3,frameon=False)
fig.text(.51,.042,'起震时刻 30 s，场输出间隔 0.25 s，另含末帧。',fontsize=8.5)
save(fig,'same_time')
