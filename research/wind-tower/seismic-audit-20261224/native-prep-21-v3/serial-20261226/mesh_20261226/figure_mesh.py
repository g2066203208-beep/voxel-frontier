"""Traceable comparison graph from matched sampling windows, not a contour plot."""
from pathlib import Path as P
import os
os.environ['MPLCONFIGDIR']=str(P('mpl').resolve())
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import numpy as np,pandas as pd
mpl.rcParams.update({'svg.fonttype':'none','svg.hashsalt':'wt52H','pdf.fonttype':42,'font.family':['Microsoft YaHei','DejaVu Sans'],'font.size':9.5,'axes.unicode_minus':False,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':'#a7b8be','axes.labelcolor':'#21364b','text.color':'#21364b','xtick.color':'#31495b','ytick.color':'#31495b','xtick.major.size':0,'ytick.major.size':0})
data=pd.read_csv('mesh_frames.csv');d=pd.read_csv('mesh_patch.csv');d=d[d.state=='Gravity']
fig,ax=plt.subplots(1,2,figsize=(9.4,3.6),gridspec_kw={'width_ratios':[1.16,1]})
fig.subplots_adjust(wspace=.19,top=.86,bottom=.23)
for a,ttl in zip(ax,['(a)  法兰外区等效应力峰值时程 / MPa','(b)  重力平衡后法兰等效塑性应变 / 10⁻³']):
 a.set_title(ttl,fontsize=10.5,loc='left',pad=10);a.set_axisbelow(True);a.grid(axis='y',color='#dfe6ea',lw=.6)
for i,(n,c,s) in enumerate([(3,'#216491','-'),(6,'#b84626','--')]):
 q=data[(data.layers==n)&data.time_s.between(55,65)]
 ax[0].plot(q.time_s,q.outer_MPa,s,color=c,lw=1.45,label=str(n)+' 层')
 row=q.loc[q.outer_MPa.idxmax()];ax[0].scatter(row.time_s,row.outer_MPa,s=15,color=c)
 ax[0].annotate('%.1f'%row.outer_MPa,(row.time_s,row.outer_MPa),xytext=(5,3),textcoords='offset points',color=c)
 v=d[d.layers==n].set_index('region')
 y=np.array([v.loc['total','PEEQ_peak'],v.loc['parent4849','PEEQ_mean'],v.loc['total','PEEQ_mean']])*1000
 x=np.arange(3)+.19*(2*i-1)
 ax[1].bar(x,y,.34,color=c)
 for xx,yy in zip(x,y):ax[1].text(xx,yy+.047,'%.3f'%yy,fontsize=8.3,color=c,ha='center')
ax[0].set_xticks(np.arange(55,66,2));ax[0].set_xlim(55,65);ax[0].set_ylim(60,190)
ax[0].set_xlabel('自风加载起的时间 / s')
ax[1].set_xticks(range(3),['单点峰值','同一母单元均值','全法兰均值'],fontsize=8.8);ax[1].set_ylim(0,3.45)
fig.legend(*ax[0].get_legend_handles_labels(),loc='lower center',ncol=2,frameon=False)
for ext in ['svg','pdf','png']:fig.savefig('mesh_response.'+ext,bbox_inches='tight',dpi=140,pad_inches=.08)
