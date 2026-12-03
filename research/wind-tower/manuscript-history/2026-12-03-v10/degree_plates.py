from pathlib import Path
import pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
out=Path('outputs/工作室学位论文/plates');out.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.unicode_minus':False,'savefig.dpi':220})
wind=[8,11,12,14,20]
def save(fig,name):
 fig.savefig(out/(name+'.png'),bbox_inches='tight',pad_inches=.12);plt.close(fig)
fig,axes=plt.subplots(1,2,figsize=(8,3.3),layout='constrained')
for ax,fa,ss,title in zip(axes,[[.16285,.16487,.16446,.16310,.15821],[.85353,.83977,.88176,.88771,.89949]],[[.15943,.15944,.15945,.15947,.15954],[.88350,.88647,.88688,.88684,.88645]],['(a) 一阶弯曲','(b) 二阶弯曲']):
 ax.plot(wind,fa,'o-',label='前后向');ax.plot(wind,ss,'s--',label='侧向');ax.set(xlabel='风速（m/s）',ylabel='运行模态频率（Hz）',title=title,xticks=wind);ax.grid(axis='y',alpha=.2);ax.legend(frameon=False)
save(fig,'operating-modes')
s=pd.read_csv('outputs/简化论文定稿审阅/sensitivity.csv',index_col=0);fig,ax=plt.subplots(figsize=(7,3.4),layout='constrained');s.columns=['塔顶位移','塔顶绝对加速度','钢绞线拉应力增量'];s.plot.bar(ax=ax,color=['#036580','#ba5718','#54836a'],rot=0);ax.axhline(0,color='black',lw=.8);ax.set(xlabel='模态阻尼比与起震时刻',ylabel='相对低预压配置变化（%）');ax.legend(frameon=False,ncol=3,loc='upper center',bbox_to_anchor=(.5,1.17));ax.grid(axis='y',alpha=.2);save(fig,'sensitivity')
s=pd.read_csv('outputs/混塔局部传力核验/native_area_traces.csv').query('odb==0');fig,ax=plt.subplots(figsize=(7,3.5),layout='constrained')
for u,style in zip([2,17,18,31],['-','--','-.',':']):
 p=s[s.upper==u].sort_values('time');p=p.assign(pct=p.CAREA_m2/p.CAREA_m2.iloc[0]*100);p=p[p.time>=3.5];ax.plot(p.time,p.pct,style,label=f'{(u-1)*3.64:.2f} m')
ax.set(xlabel='风载步时间（s）',ylabel='剩余接触面积（%）');ax.grid(alpha=.2);ax.legend(frameon=False,ncol=4);save(fig,'contact-time')
