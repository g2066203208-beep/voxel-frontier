import numpy as np, pandas as pd,io
from pathlib import Path as P
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
mpl.rcParams.update({'font.family':['Microsoft YaHei','DejaVu Sans'],'font.size':9.6,'axes.unicode_minus':False,'text.color':'#172F47','axes.labelcolor':'#223F56','xtick.color':'#263F53','ytick.color':'#263F53','xtick.major.size':3,'ytick.major.size':3,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#8195a3','svg.fonttype':'none','svg.hashsalt':'a100_modal_20261227','pdf.fonttype':42})
t=pd.read_csv('spectral_suite.csv').set_index('scenario')
v=pd.read_csv('record_spectra.csv')
order=['I'+str(k)+m for m in 'FDR' for k in (6,7,8)]
t=t.loc[order]
navy='#234d73';teal='#007b73';orange='#b84c26';grey='#dce4e9'
fig,(ax,bx)=plt.subplots(1,2,figsize=(8.65,3.85))
fig.subplots_adjust(wspace=.31,bottom=.18,top=.82)
y=np.arange(9)
for a in [ax,bx]:
 a.set_ylim(8.58,-.65);a.spines['left'].set_visible(False)
 a.set_yticks(y);a.tick_params(axis='y',length=0,pad=6)
 a.grid(axis='x',color=grey,lw=.55);a.set_axisbelow(True)
 for j in [2.5,5.5]:a.axhline(j,color='#b6c5ce',lw=.7)
ax.set_yticklabels([str(i)+'度'+s for s in ['多遇','设防','罕遇'] for i in [6,7,8]],fontsize=9)
bx.set_yticklabels(order,fontsize=9)
for j,sc in enumerate(order):
 r=v.loc[v.scenario==sc,'ratio'];assert len(r)==7
 ax.plot([r.min(),r.max()],[j,j],color='#90a6b5',lw=.9,zorder=1.8)
 ax.scatter(r,[j]*7,s=22,lw=.8,edgecolor=navy,facecolor='white',label='每条记录' if j==0 else '',zorder=3)
ax.scatter(t.mean_1overT,y,marker='D',color=orange,s=24,label='七条均值',zorder=4)
ax.axvline(1,c=teal,ls='--',lw=.95,label='暂定目标')
ax.set_xticks(np.arange(0,4.1,1));ax.set_xlim(-.12,4.1)
ax.set_xlabel('首阶周期处的谱值与目标之比')
for col,name,marker,c,off in [('worst_avg50_error_pct','RotD50','o',navy,-.15),('worst_avgX_error_pct','X 分量','^',orange,0),('worst_avgZ_error_pct','Z 分量','s',teal,.15)]:
 bx.scatter(t[col],y+off,s=22,color=c,marker=marker,label=name,zorder=3)
bx.axvline(20,c='#6d7279',ls='--',lw=.9)
bx.set_xlim(0,42);bx.set_xticks([0,10,20,30,40]);bx.set_xlabel('十个周期中组均谱的最大绝对偏差（%）')
for a in [ax,bx]:a.legend(loc='lower center',bbox_to_anchor=(.49,1.013),ncol=3,fontsize=8.5,frameon=False,columnspacing=.8,handlelength=1.3,handletextpad=.3)
for ext in ('png','svg','pdf'):fig.savefig('spectrum_review.'+ext,dpi=245,bbox_inches='tight',facecolor='white')
