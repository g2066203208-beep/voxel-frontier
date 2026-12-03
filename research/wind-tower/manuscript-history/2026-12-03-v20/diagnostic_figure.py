from pathlib import Path
import json,matplotlib,pandas as pd,numpy as np
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
w=Path('work/v20');o=Path('outputs/学位论文修订V20');f=o/'manuscript-v8-bem.json';m=json.loads(f.read_bytes());ch={c['id']:c['blocks'] for c in m['chapters']}
plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':8})
fig,axes=plt.subplots(2,2,figsize=(8,3.85),layout='constrained',sharex=True,sharey=True)
for row,n in enumerate([8,9]):
 df=pd.read_csv(w/f'sector{n}.csv');assert abs(df.time.max()-.38828125)<1e-6 and len(df)==384
 df['h']=df.Y_model.round(2);df['k']=(df.theta_deg//7.5).astype(int);df['outer']=df.groupby(['h','k']).radius_m.rank().astype(int)
 for col,layer in enumerate(['内侧','外侧']):
  grid=df[df.outer==col+1].pivot(index='h',columns='k',values='dt_max');assert grid.shape==(4,48) and grid.notna().all().all()
  ax=axes[row,col];im=ax.pcolormesh(np.arange(49)*7.5,109.2+np.arange(5)*.7,grid.values,cmap='cividis',norm=Normalize(0,.16),shading='flat')
  ax.set_title(f'{n} 股 · {layer}单元');ax.set_xticks([0,90,180,270,360]);ax.set_yticks([109.2,110.6,112.0])
  if row==1:ax.set_xlabel('环向角 / °')
  if col==0:ax.set_ylabel('高程 / m')
fig.colorbar(im,ax=axes.ravel().tolist(),label='混凝土受拉损伤变量',shrink=.85)
name='预压过程中顶节混凝土受拉损伤.png';fig.savefig(o/'figures'/name,dpi=300);plt.close(fig)
cap='图6-6　预压平衡过程中第31节混凝土塔段的受拉损伤变量分布（步进度0.388281）'
ch['06']+=[{'kind':'text','id':'v20-partial','text':'为检查等名义预压力假设，保持36束的初始应力与截面积乘积之和为39.75354 MN。在预压步相同保存帧（步进度0.388281），由每束S11、截面积和变形后轴线方向恢复的竖向张力和分别为39.19268 MN（八股）与39.12551 MN（九股）。八股采用已有基准整塔结果，九股采用新建整塔结果，此时风震输入尚未施加。两方案在同一中间状态已相差0.06717 MN，最终有效预压力仍须以完成重力平衡后的输出确定。'},{'kind':'figure','id':'v20-damage','figure_asset':'./thesis-figures/'+name,'figure_caption_match':cap,'text':cap},{'kind':'text','id':'v20-local','text':'图6-6按单元积分点最大值展开内外两层网格。八股试算末段的最大竖向力残差多次位于第31节节点403，九股试算也记录到该节点及同高程节点349（高程111.30 m）。两节点邻接单元的最大受拉损伤变量分别为0.153与0.149，受压损伤变量分别为0.0030与0.0028。外侧顶层已有受拉刚度退化，需结合上法兰传力和相邻接缝状态定位增量回切。上述空间对应仅用于求解诊断，不能据此认定结构在设计预压力下失稳。'}]
f.write_text(json.dumps(m,ensure_ascii=False,indent=2),encoding='utf8')
