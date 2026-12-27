"""Render direct comparisons at a common limit of two stored frames."""
from pathlib import Path as P
import os,sys
out=P(sys.argv[1] if len(sys.argv)>1 else 'selection')
os.environ['MPLCONFIGDIR']=str(out.resolve()/'mpl')
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import pandas as pd
import numpy as np
mpl.rcParams.update({'font.family':['Times New Roman','Microsoft YaHei'],'font.size':10,'axes.unicode_minus':False,'pdf.fonttype':42,'svg.fonttype':'path','axes.spines.top':False,'axes.spines.right':False})
c0='#154f76';c1='#bd4b20';fcolor='#173348'
df=pd.read_csv(out/'blocks.csv')
d=df[(df.window=='full')&df.group.isin(['W50','EQ'])].pivot(index='block',columns=['rule','metric'],values='miss')
order=['50S%02d'%i for i in range(1,7)]+['R%02d'%i for i in range(1,8)]
fig,axs=plt.subplots(1,2,figsize=(7.25,4.4))
fig.subplots_adjust(left=.092,right=.984,top=.885,wspace=.29,bottom=.20)
for ax,k,title in zip(axs,['S','C'],['(a)  钢塔底节等效应力','(b)  混凝土顶节最大主拉应力']):
    y=np.arange(len(order))
    a,b=[d.loc[order,(l,k)].to_numpy() for l in ('UB','UK')]
    ax.set(xlim=(-1.6,49),ylim=(12.7,-.8),xticks=np.arange(0,50,10))
    ax.axhline(5.5,color='#8a9ca7',lw=.75,ls='--')
    ax.hlines(y,np.minimum(a,b),np.maximum(a,b),color='#84969f',lw=1.5,zorder=2)
    ax.scatter(a,y,s=36,facecolor='white',edgecolor=c0,lw=1.22,zorder=3)
    ax.scatter(b,y,s=13,marker='D',facecolor=c1,edgecolor='none',zorder=4)
    ax.set_yticks(y,['S%02d'%i for i in range(1,7)]+order[6:])
    ax.grid(axis='x',color='#d8e1e6',lw=.55);ax.set_axisbelow(True)
    ax.spines['left'].set_visible(False);ax.spines['bottom'].set_color(fcolor)
    ax.tick_params(axis='y',length=0);ax.tick_params(labelsize=9.2,pad=3)
    ax.set_xlabel('相对峰值的低估率（%）',labelpad=3,fontsize=9.6)
    ax.set_title(title,pad=7,fontsize=10.5,color=fcolor)
    for i in [6,int(np.argmax(a))]:
        ax.text(a[i]+1.12,y[i],f'{a[i]:.2f}',color=c0,va='center',fontsize=8.9)
    assert a[6]==b[6]
markers=[Line2D([],[],marker='o',ls='',markeredgewidth=1.2,markeredgecolor=c0,markerfacecolor='white',markersize=6,label='塔顶位移与基础反力矩'),Line2D([],[],marker='D',ls='',markeredgewidth=0,markerfacecolor=c1,markersize=4.4,label='塔顶位移与两环转角差')]
fig.legend(handles=markers,loc='lower center',bbox_to_anchor=(.5,.002),ncol=2,frameon=False,handlelength=.9,handletextpad=.5,fontsize=9.7)
for ext,dpi in [('png',360),('pdf',350)]:
    fig.savefig(out/('frame_selection.'+ext),dpi=dpi,bbox_inches='tight',pad_inches=.035)
fig.savefig(out/'proof.png',dpi=135,bbox_inches='tight',pad_inches=.03)
