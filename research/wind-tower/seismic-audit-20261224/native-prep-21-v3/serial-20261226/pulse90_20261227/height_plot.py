import numpy as np, pandas as pd,io
from pathlib import Path as P
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
mpl.rcParams.update({'font.family':['Microsoft YaHei','DejaVu Sans'],'font.size':9.6,'axes.unicode_minus':False,'text.color':'#172F47','axes.labelcolor':'#223F56','xtick.color':'#263F53','ytick.color':'#263F53','xtick.major.size':3,'ytick.major.size':3,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#8195a3','svg.fonttype':'none','svg.hashsalt':'a100_modal_20261227','pdf.fonttype':42})
s=pd.read_csv('profile_I8.csv')
s.y_m=s.y_m.round(3)
t=pd.read_csv('peak72.csv')
t=t[t.case_id.str.startswith('NEW21_I8')]
navy='#234d73';orange='#b84c26';teal='#08796e';grid='#dce4e9'
fig,(ax,bx,cx)=plt.subplots(1,3,figsize=(9,4.2),gridspec_kw={'width_ratios':[1,1,1.04]})
fig.subplots_adjust(top=.81,bottom=.16,wspace=.33,left=.078)
for a,k,label in [(ax,'U','相对位移'),(bx,'Aabs','绝对加速度')]:
 p=s.pivot_table(index='y_m',columns='record',values=k+'_peak',aggfunc='max')
 p/=p.max()
 q=p.quantile([.25,.5,.75],axis=1).T
 a.fill_betweenx(p.index,q[.25],q[.75],color='#c5e2df',label='四分位区间')
 a.plot(q[.5],p.index,color=navy,label='中位数',lw=1.6)
 a.plot(p.R05,p.index,color=orange,label='R05',lw=1.15,linestyle='--')
 a.axhline(112,c='#879ca8',ls=':',lw=.9);a.set_ylim(0,162);a.set_yticks([0,30,60,90,112,135,158]);a.set_xlim(0,1.05);a.set_xticks([0,.25,.5,.75,1],['0','0.25','0.5','0.75','1'])
 a.grid(axis='x',color=grid,lw=.6);a.set_axisbelow(True);a.set_xlabel(label+'峰值 / 全高最大值')
ax.set_ylabel('距塔底高度（m）')
ax.legend(loc='lower center',bbox_to_anchor=(1.1,1.045),ncol=3,fontsize=8.7,frameon=False,columnspacing=1.2)
for j,(key,name,col,marker) in enumerate([('U','位移',teal,'o'),('Aabs','加速度',orange,'^')]):
 v=t[t.metric==key].miss_pct.to_numpy()
 xc=np.linspace(-.22,.22,len(v))+j
 cx.scatter(xc,np.sort(v),c=col,marker=marker,s=18,lw=.4,edgecolors='white')
 m=np.median(v)
 cx.hlines(m,j-.29,j+.29,colors=navy,lw=1.5)
 cx.text(j-.27,m+1.35,'%.2f%%'%m,fontsize=8.5,ha='right' if j else 'left',color=navy)
cx.set_xlim(-.51,1.45);cx.set_ylim(-1,37);cx.set_xticks([0,1],['相对位移','绝对加速度']);cx.set_ylabel('稀疏取样漏峰率（%）')
cx.set_yticks([0,10,20,30]);cx.yaxis.grid(True,lw=.55,color=grid);cx.set_axisbelow(True)
cx.text(.52,1.105,'各 21 条记录 | 横线为中位数',ha='center',fontsize=8.6,transform=cx.transAxes)
for ext in ('svg','pdf','png'):fig.savefig('height_effects.'+ext,dpi=260,bbox_inches='tight',facecolor='white')
