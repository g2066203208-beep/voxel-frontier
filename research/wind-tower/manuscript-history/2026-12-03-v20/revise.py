from pathlib import Path
import json,pandas as pd,shutil,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
w=Path('work/v20');o=Path('outputs/学位论文修订V20');old=Path('outputs/学位论文修订V19')
o.mkdir(exist_ok=True);shutil.copytree(old/'figures',o/'figures',dirs_exist_ok=True);shutil.copyfile(old/'owner-published-draft.json',o/'owner-published-draft.json')
m=json.loads((old/'manuscript-v8-bem.json').read_bytes());ch={c['id']:c['blocks'] for c in m['chapters']};block={b['id']:b for l in ch.values() for b in l}
def paragraph(k,t):return dict(id='v20-'+k,text=t,kind='text')
a=pd.read_csv(w/'intensity-summary.csv');colors=['#30577b','#8a4b2f','#4d7565','#a4a9ad']
counts=pd.DataFrame([json.loads(v) for v in a.envelope_counts]).fillna(0)
fig,axes=plt.subplots(1,2,figsize=(8,3.3),layout='constrained');plt.rcParams.update({'font.family':'Microsoft YaHei'})
labels=['原幅','0.5 倍','1 倍','2 倍'];axes[0].axhline(0,linewidth=.6,color='#333333')
axes[0].bar(labels,100*(a.A10/a.A8-1),color=[colors[1]]+[colors[0]]*3,width=.58)
axes[0].set_ylabel('十股相对八股的峰值变化 / %')
bottom=0
for col,color in zip(['DSLC','COR1','T1215','ZOVE'],colors):
 axes[1].bar(labels,counts[col],bottom=bottom,label=col,color=color,width=.58);bottom=bottom+counts[col]
axes[1].legend(frameon=False,ncol=2,fontsize=8,loc='upper center',bbox_to_anchor=(.5,1.24));axes[1].set_ylabel('控制包络的配置与时移组合数')
for ax in axes:
 ax.set_xlabel('四站水平合成峰值加速度设定');ax.spines[['top','right']].set_visible(False)
 for lab in [ax.xaxis.label,ax.yaxis.label,*ax.get_xticklabels()]:lab.set_fontfamily('Microsoft YaHei')
figfile='地震动幅值与控制台站.png';fig.savefig(o/'figures'/figfile,dpi=300);plt.close(fig)
cap='图5-4　四条地震记录的幅值处理对控制台站与筋束加速度排序的影响（阻尼比2%）'
ch['05'] += [paragraph('scale','四个附加台站的原始水平合成峰值加速度分别为0.2182（COR1）、0.1396（ZOVE）、0.2736（T1215）和3.0052 m/s²（DSLC）。为分离台站幅值差异的影响，取逐时双水平分量矢量模的最大值作为幅值指标，对同站两个分量乘相同系数，使四条记录分别达到其中位值0.2459 m/s²的0.5、1和2倍。固定两条风时程、2%阻尼、地震方向、持续时间和起震时刻。各级调幅用于配对比较，未作场址反应谱匹配。'),dict(id='v20-intensity',kind='figure',figure_asset='./thesis-figures/'+figfile,text=cap,figure_caption_match=cap),paragraph('result','原幅条件下，DSLC控制全部363个配置与起震时刻组合。统一到中位幅值后，DSLC、COR1、T1215和ZOVE分别控制244、58、36和25个组合。十股相对八股的最坏加速度由原幅的增加0.15%转为降低0.74%；中位幅值的半倍与两倍下也均以十股的最坏峰值最低。四种处理均以九股的最大相对损失最低。原幅下的绝对峰值排序随记录调幅发生反转，而最大相对损失排序在本组调幅范围内保持。363个组合共享风震记录，计数仅表征控制来源。')]
block['b0797']['text']+='四条地震记录的水平合成峰值统一至0.2459 m/s²后，控制绝对峰值的最优配置由八股转为十股，最大相对损失仍以九股最低（图5-4）。'
ch['03'].append(paragraph('damp','在1ETM_EQ04、30 s起震的对照中，将正式输入中七种材料所用的瑞利系数α=0.014523 s⁻¹、β=0.00342442 s投影为全体系比例阻尼的对照假设，各阶取ξᵢ=(α/ωᵢ+βωᵢ)/2。八股方案的塔顶绝对加速度由统一1%阻尼下的1.0448 m/s²变为0.9838 m/s²。两种阻尼假设均给出八股、九股、十股依次降低的次序。正式模型材料阻尼的分区赋值、集中质量和接触随动效应，使全体系比例阻尼近似与详细模型存在差异。'))
block['b0139']['text']+='四条地震记录统一至其中位水平合成峰值加速度后，绝对峰值最优方案由八股转为十股。'
block['b0142']['text']+=' Scaling the four motions to their median peak horizontal acceleration changed the configuration minimizing the absolute peak from eight to ten strands.'
m['online_revision']['version']='V20';(o/'manuscript-v8-bem.json').write_text(json.dumps(m,ensure_ascii=False,indent=2),encoding='utf8')
