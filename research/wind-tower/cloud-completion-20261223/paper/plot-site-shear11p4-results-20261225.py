import numpy as np,pandas as pd,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.colors import TwoSlopeNorm
from pathlib import Path
from io import StringIO
import json
here=Path(__file__).resolve().parent
out=here/'site-shear11p4-figures'
out.mkdir(exist_ok=True)
data=here.parent/'openfast/iec-expanded/site-shear-refined-results/51809570790'
d=pd.read_csv(data/'metrics.csv')
r=json.loads((data/'normalized_effects.json').read_text())
assert len(d)==9
for f in ('Regular','Bold'):
 p=out/('SC-'+f+'.otf')
 if p.exists():fm.fontManager.addfont(str(p))
 else:
  from fontTools.ttLib import TTCollection
  p=out/('SC-'+f+'.otf');TTCollection('/usr/share/fonts/opentype/noto/NotoSansCJK-'+f+'.ttc').fonts[2].save(p);fm.fontManager.addfont(str(p))
plt.rcParams.update({'font.family':'Noto Sans CJK SC','axes.unicode_minus':False,'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.8,'savefig.dpi':240,'svg.fonttype':'path','axes.titleweight':'normal'})
blue='#1d5276';cols=['#a3b4c4','#99a5b0','#c2a28b'];marks=['o','s','^'];a=np.array([.183,.2,.217])
names=r['QOI'];labels=['Fx（kN）','Fy（kN）','Fz（kN）','Mx（MN·m）','My（MN·m）','Mz（MN·m）']
fig,axs=plt.subplots(2,3,figsize=(12.5,7.4))
for k,(ax,n,lab) in enumerate(zip(axs.ravel(),names,labels)):
 unit=1000 if k<3 else 1e6
 for seed,m,c in zip([1,2,3],marks,cols):
  y=d[d.seed==seed].sort_values('alpha')[n].values/unit
  ax.plot(a,y,marker=m,color=c,lw=1.4,ms=5,label=f'S0{seed}')
 y=np.array([r['means'][str(x)][k] for x in a])/unit
 ax.plot(a,y,'o-',color=blue,ms=6,lw=2.4,label='三种子峰值均值')
 for x,v in zip(a,y):
  ax.annotate(f'{v:.3f}',(x,v),xytext=(0,8),textcoords='offset points',ha='center',color=blue,fontsize=8.7,fontweight='bold')
 ax.set(title=f'({chr(97+k)}) {lab}',xlabel='风切变指数 α',xticks=a,xlim=(.178,.222))
 ax.set_xticklabels(['0.183','0.200','0.217']);ax.grid(axis='y',alpha=.22);ax.margins(y=.24)
 if k==3:ax.set_facecolor('#f4f8fb')
handles,legs=axs[0,0].get_legend_handles_labels()
fig.legend(handles,legs,loc='upper center',bbox_to_anchor=(.5,.89),ncol=4,frameon=False)
fig.suptitle('嘉鱼ERA5场址代理：风切变指数对 RNA 映射荷载峰值的影响',y=.98,fontsize=18,fontweight='bold')
fig.text(.5,.925,'11.400 m/s · NTM · 三个配对种子 · 固定偏航 0° / 上倾 8° · 100–700 s',ha='center',fontsize=11,color='#506172')
fig.subplots_adjust(top=.80,bottom=.13,wspace=.32,hspace=.43)
fig.text(.5,.025,'每个浅色点为该种子时程最大绝对值，深色线为三个种子等权均值。0.200 为原计算复用，六个侧档为新计算。',ha='center',fontsize=10,color='#52606c')
for ext in ['png','svg']:fig.savefig(out/('site_shear_six_peaks.'+ext),bbox_inches='tight',facecolor='white')
plt.close(fig)
fig,ax=plt.subplots(1,2,figsize=(11.8,5.8),gridspec_kw={'width_ratios':[1.05,1]})
ee=np.array(r['mean_abs_EE']);order=np.argsort(ee)
short=np.array(['Fx','Fy','Fz','Mx','My','Mz'])
ax[0].barh(short[order],ee[order],color=[blue if k==3 else '#9aaebb' for k in order],height=.54)
for j,k in enumerate(order):ax[0].text(ee[k]+.004,j,f'{ee[k]:.3f}',va='center',fontsize=11)
ax[0].set(xlabel='平均绝对无量纲效应 |E|',xlim=(0,.202),title='(a) 六分量局部效应排序');ax[0].grid(axis='x',alpha=.2)
e=np.array(r['normalized_adjacent_EE']).T
im=ax[1].imshow(e,cmap='RdBu_r',norm=TwoSlopeNorm(vmin=-.30,vcenter=0,vmax=.30),aspect='auto')
ax[1].set(xticks=[0,1],xticklabels=['0.183 → 0.200','0.200 → 0.217'],yticks=np.arange(6),yticklabels=short,title='(b) 相邻区间有符号效应 E')
for j in range(6):
 for i in range(2):
  ax[1].text(i,j,f'{e[j,i]:.3f}',ha='center',va='center',color='white' if abs(e[j,i])>.20 else '#243c48',fontweight='bold',fontsize=11)
ax[1].tick_params(length=0);ax[1].spines[['left','bottom']].set_visible(False)
cb=fig.colorbar(im,ax=ax[1],shrink=.90,pad=.04);cb.set_label('E')
fig.suptitle('嘉鱼ERA5代理取值：风切变局部无量纲敏感性',fontsize=18,fontweight='bold',y=.98)
fig.text(.5,.923,'P5–P95 参考区间 0.140–0.311；基准 α = 0.200；实际归一化步长 Δz = 0.099',ha='center',fontsize=11,color='#506172')
fig.subplots_adjust(top=.82,bottom=.14,wspace=.40)
fig.text(.5,.027,'限定 11.400 m/s、NTM、3种子及所选局部区间。平均绝对效应不是跨DLC或六因素全局排序。',ha='center',fontsize=10,color='#52606c')
for ext in ['png','svg']:fig.savefig(out/('site_shear_normalized_effects.'+ext),bbox_inches='tight',facecolor='white')
plt.close(fig)
