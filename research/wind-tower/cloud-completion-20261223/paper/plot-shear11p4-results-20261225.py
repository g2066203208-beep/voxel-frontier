import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from pathlib import Path
import json,io
here=Path(__file__).resolve().parent
out=here/'shear11p4_figures'
out.mkdir(exist_ok=True)
data=here.parent/'openfast/iec-expanded/shear-recovered-results/51799221014'
d=pd.read_csv(data/'metrics.csv')
r=json.loads((data/'normalized_effects.json').read_text())
R=[]
for p in sorted(data.glob('S0?/*.json')):
 q=json.loads(p.read_text());assert q['state']=='VERIFIED_TRANSFER'
 R.append(dict(alpha=q['alpha'],pre=q['BTS_preflight']))
assert len(R)==9
# Ensure CJK font availability; extract SC face of TTC collections when needed.
try:
 import subprocess
 from fontTools.ttLib import TTCollection
 for weight in ('Regular','Bold'):
  tc=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-'+weight+'.ttc')
  if tc.exists():
   fp=out/('SC-'+weight+'.otf');TTCollection(tc).fonts[2].save(fp);fm.fontManager.addfont(str(fp))
except ImportError:
 pass
plt.rcParams.update({'font.family':'Noto Sans CJK SC','axes.unicode_minus':False,'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.8,'savefig.dpi':220,'svg.fonttype':'path','axes.titleweight':'normal'})
blue='#1d5276';opacity=.8;cols=['#a3b4c4','#99a5b0','#c2a28b'];marks=['o','s','^']
a=np.array([.1,.2,.3])
names=r['QOI']; labels=['Fₓ (kN)','Fᵧ (kN)','Fᵥ / Fz (kN)','Mₓ (MN·m)','Mᵧ (MN·m)','Mz (MN·m)']
labels=['Fx（kN）','Fy（kN）','Fz（kN）','Mx（MN·m）','My（MN·m）','Mz（MN·m）']
fig,axs=plt.subplots(2,3,figsize=(12,7.2))
for k,(ax,n,lab) in enumerate(zip(axs.ravel(),names,labels)):
  unit=1000 if k<3 else 1e6
  for seed,m,c in zip([1,2,3],marks,cols):
    y=d[d.seed==seed].sort_values('alpha')[n].values/unit;ax.plot(a,y,marker=m,color=c,lw=1.4,ms=5,label=f'S0{seed}')
  y=np.array([r['means'][str(x)][k] for x in a])/unit
  ax.plot(a,y,'o-',color=blue,ms=6,lw=2.4,label='三种子峰值均值')
  for x,v in zip(a,y):
    ax.annotate(f'{v:.1f}' if k<3 else f'{v:.2f}',(x,v),xytext=(0,8),textcoords='offset points',ha='center',color=blue,fontsize=9,fontweight='bold')
  ax.set(title=f'({chr(97+k)}) {lab}',xlabel='风切变指数 α',xticks=a,xlim=(.075,.325));ax.grid(axis='y',alpha=.22);ax.margins(y=.22)
  if k==3: ax.set_facecolor('#f4f8fb')
handles,legs=axs[0,0].get_legend_handles_labels()
fig.legend(handles,legs,loc='upper center',bbox_to_anchor=(.5,.89),ncol=4,frameon=False)
fig.suptitle('11.4 m/s 正常运行条件：风切变指数对 RNA 映射荷载峰值的影响',y=.98,fontsize=18,fontweight='bold')
fig.text(.5,.925,'NTM · 三个配对随机种子 · 固定偏航 0° / 上倾 8° · 100–700 s',ha='center',fontsize=11,color='#506172')
fig.subplots_adjust(top=.80,bottom=.12,wspace=.32,hspace=.42)
fig.text(.5,.025,'每个点为单个时程最大绝对值；深色线为三种子等权均值。仅限所选局部试验区间。',ha='center',fontsize=10,color='#52606c')
for ext in ['png','svg']:fig.savefig(out/('shear_6_components.'+ext),bbox_inches='tight',facecolor='white')
plt.close(fig)
fig,ax=plt.subplots(1,2,figsize=(11,5.5),gridspec_kw={'width_ratios':[1.12,1]})
ee=np.array(r['mean_abs_EE']); order=np.argsort(ee)
ax[0].barh(np.array(['Fx','Fy','Fz','Mx','My','Mz'])[order],ee[order],color=[blue if k==3 else '#9aaebb' for k in order],height=.54)
for j,k in enumerate(order):ax[0].text(ee[k]+.004,j,f'{ee[k]:.4f}',va='center',fontsize=11)
ax[0].set(xlabel='平均绝对无量纲效应 |E|',xlim=(0,.225),title='(a) 六分量局部敏感性');ax[0].grid(axis='x',alpha=.2)
for j,alpha in enumerate(a):
  per=[q for q in R if q['alpha']==alpha]
  z=np.array(per[0]['pre']['shear_transform']['grid_height_m'])
  profiles=np.array([p['pre']['shear_transform']['grid_streamwise_mean_after_mps'] for p in per])
  c=['#8d9ba7',blue,'#b26d4c'][j]
  ax[1].plot(profiles.mean(0),z,color=c,lw=2.6,label=f'α = {alpha:.1f}')
  ax[1].fill_betweenx(z,profiles.min(0),profiles.max(0),color=c,alpha=.12)
ax[1].axhline(161.368806,color='grey',ls='--',lw=1);ax[1].text(8.47,165,'轮毂高度 161.37 m',fontsize=9,color='#68727a')
ax[1].set(xlabel='沿来流轴平均速度（m/s）',ylabel='高度（m）',title='(b) 实际风廓线（3种子均值）');ax[1].grid(alpha=.2);ax[1].legend(frameon=False,loc='lower right')
fig.suptitle('风切变敏感性：实际风场与无量纲结果',fontsize=18,fontweight='bold',y=.98)
fig.text(.5,.912,'局部区间 α = 0.1–0.3；基准 α = 0.2；归一化相邻步长 Δz = 0.5',ha='center',fontsize=11,color='#506172')
fig.subplots_adjust(top=.81,bottom=.14,wspace=.33)
fig.text(.5,.027,'三种子配对，阴影为各数值样本范围；指标仅为本试验量纲统一后的局部效应，不是跨DLC全局排名。',ha='center',fontsize=10,color='#52606c')
for ext in ['png','svg']:fig.savefig(out/('shear_normalized_and_profile.'+ext),bbox_inches='tight',facecolor='white')
plt.close(fig)
