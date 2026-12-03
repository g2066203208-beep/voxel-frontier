from pathlib import Path
import json,pandas as pd,numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
import shutil
o=Path('outputs/学位论文修订V12');shutil.copytree('outputs/学位论文图文修订/figures',o/'figures',dirs_exist_ok=True)
matplotlib.rcParams.update({'font.family':'Microsoft YaHei','font.size':9,'axes.spines.top':False,'axes.spines.right':False})
f,axs=plt.subplots(1,2,figsize=(7.65,3.1),sharey=True,layout='constrained')
df=pd.read_csv('outputs/混塔局部传力核验/first_crossings.csv');tr=pd.read_csv('outputs/混塔局部传力核验/native_area_traces.csv')
for ax,th in zip(axs,[30,40]):
 for i,color,ls in [(0,'#18547d','-'),(1,'#ae4e22','--')]:
  x=np.sort(df.loc[(df.odb==i)&(df.threshold_pct==th),'first_time'].dropna());end=tr.loc[tr.odb==i,'time'].max();ax.step(np.r_[0,x,end],np.r_[0,np.arange(1,len(x)+1),len(x)],where='post',color=color,ls=ls,lw=1.6,label=['PT_RETRY','IMPACT_A'][i]);ax.plot(end,len(x),'o' if i==0 else 's',ms=3,color=color)
 ax.set(xlim=(3.6,5.03),ylim=(0,20),xlabel='风载步时间 / s',title=f'面积损失阈值 {th}%');ax.yaxis.set_major_locator(MaxNLocator(integer=True,nbins=5));ax.grid(axis='y',alpha=.2)
axs[0].set_ylabel('累计首次越限接缝数 / 道');axs[0].legend(frameon=False,fontsize=8)
name='接缝累计首次越限数.png';f.savefig(o/'figures'/name,dpi=300);plt.close(f)
p=o/'manuscript-v8-bem.json';d=json.loads(p.read_bytes());c=next(c for c in d['chapters'] if c['id']=='06')
source=next(b for b in c['blocks'] if b['id']=='v11-ring')
b=dict(source,id='v12-joint-counts',text='图6-4　两种冲击事件算法下接缝累计首次越限数随时间的变化',figure_asset='./thesis-figures/'+name)
b['figure_caption_match']=b['text'];c['blocks'].append(b);p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf8')
print(b)
