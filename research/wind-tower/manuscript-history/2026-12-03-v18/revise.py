from pathlib import Path
import json,subprocess,shutil
import numpy as np,pandas as pd,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
w=Path('work/v18');o=Path('outputs/学位论文修订V18');o.mkdir(exist_ok=True);shutil.copytree('outputs/学位论文修订V17/figures',o/'figures',dirs_exist_ok=True)
def raw(f):return subprocess.check_output(['git','-C','work/r57repo','show','11aea12:public/thesis-studio/editor-data/'+f])
d=json.loads(raw('manuscript-v8-bem.json'));(o/'owner-published-draft.json').write_bytes(raw('owner-published-draft.json'));bs={c['id']:c['blocks'] for c in d['chapters']};b={a['id']:a for l in bs.values() for a in l}
x=pd.read_csv(w/'相位扫描.csv');y=pd.read_csv(w/'external/相位扫描.csv');g=pd.read_csv(w/'时序设计损失.csv');h=pd.read_csv(w/'external/时序设计损失.csv')
grps=[g[g.subset=='integer'],g[g.subset=='half'],h];reg=np.array([z.groupby('n').regret_pct.max().to_numpy() for z in grps])
plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':9});fig,axs=plt.subplots(2,1,figsize=(7.2,5.6),layout='constrained')
for data,color,label in [(x,'#174c72','七条基准记录'),(y,'#a95329','四条附加记录')]:axs[0].plot(data.delay,data.change_pct,lw=1.2,color=color,label=label)
axs[0].axhline(0,color='.4',lw=.7);axs[0].set(xlabel='记录起点相对风时程的平移量 / s',ylabel='十股相对八股的加速度变化 / %');axs[0].legend(frameon=False,ncols=2)
for vals,dx,color,label in zip(reg,[-.24,0,.24],['#174c72','#678e9f','#b65f36'],['整秒选型','半秒复核','附加记录']):axs[1].bar(np.arange(3)+dx,vals,width=.23,color=color,label=label)
axs[1].set(xticks=np.arange(3),xticklabels=['8','9','10'],xlabel='每束股数',ylabel='最大相对损失 / %');axs[1].legend(ncols=3,frameon=False)
file='地震到时与筋束设计取舍.png';fig.savefig(o/'figures'/file,dpi=300);plt.close(fig)
cap='图5-3　起震时刻变化下的加速度排序与三种筋束配置的最大相对损失'
def para(k,s,kind='text'):return dict(id='v18-'+k,kind=kind,text=s)
def insert(ch,key,items):
 l=bs[ch];i=next(i for i,v in enumerate(l) if v['id']==key);l[i+1:i+1]=items
bs['05'] += [para('prior','Padrón等[143]在考虑土–结构相互作用的海上风机模型中考察了地震到达时刻和运行状态。本文固定陆上混塔有效预压力、阻尼比及候选束位，以加速度为比较指标，考察到时未知时筋束选择是否随设计目标而改变。起震时刻在15～75 s内每0.5 s取一点，每个时刻均比较两条风时程与七条地震记录的14个组合。'),para('metric','对每个起震时刻τ，先求配置n在各记录中的最大水平绝对加速度Aₙ(τ)。该配置的相对损失定义为Aₙ(τ)/minⱼ Aⱼ(τ)−1，其中j取8、9、10。质量最小、各记录震动持续区间内的最坏峰值最小、相对于同期最佳方案的最大损失最小，分别对应材料用量、极值控制和适应不同输入时序的三种设计要求。以61个整秒点选型，另以60个半秒点复核；二者共享记录。'),dict(kind='figure',id='v18-phasefig',figure_asset='./thesis-figures/'+file,figure_caption_match=cap,text=cap),para('tabcap','表5-7　不同选型与复核集合的最大相对加速度损失（%）','caption'),dict(kind='table',id='v18-regret',rows=[['每束股数','整秒选型','半秒复核','附加四记录']]+[[str(n)]+[f'{r[i]:.2f}' for r in reg] for i,n in enumerate([8,9,10])]),para('out','基准记录中，十股相对八股的加速度变化为−2.41%～+2.98%；121个时移中有18个使两个设计的控制输入发生换位。最大相对损失最小的配置为九股；若直接最小化七条记录在全部时移上的绝对加速度最大值，则取十股。另取COR1、ZOVE、T1215、DSLC四个台站未调幅的双水平记录作复核，沿用两条风时程。COR1和T1215与基准集共享地震事件；DSLC为2010年Darfield事件，其输入控制了附加组的加速度包络。表中附加组检验记录替换后的设计比较，不能据此推断各方案的场址超越概率。'),para('why','为辨认加速度排序反向的来源，在控制峰值时刻将水平加速度平方分解为风响应平方、震响应平方以及风震响应点积的两倍。30 s和60 s起震时，八股与十股均由1ETM_EQ04控制，且两配置各自达到峰值的时刻分别重合于69.085 s和93.030 s。以十股减八股，30 s起震时三项变化依次为−0.03998、+0.00196和+0.00754 m²/s⁴，合计−0.03048 m²/s⁴；60 s起震时依次为+0.02391、−0.00048和+0.01665 m²/s⁴，合计+0.04007 m²/s⁴。此处风响应平方项变号，交叉项在两个时刻均为正；交叉项变号并非这两个工况排序反向的原因。')]
insert('06','v16-cross',[para('spatial','另取未参与上述拟合的四道缝（上节段号8、14、20、26），检验两种长度下开口差能否预判短试件误差。以原四道缝两个时刻拟合无截距比例系数，在新增四缝5.0 s的状态上，两长度开口差与短试件开口值均正确排出了误差顺序，最大误差均出现在上节段20对应接缝。两者预测绝对开口误差的平均绝对偏差分别为0.0275和0.0264 mm。双长度计算在本组留出截面未优于单长度基线，因此不将其列为新的误差预测方法。')])
b['b0797']['text']='（1）针对同一有效预压力下的筋束配置，定量区分了用钢量、最坏加速度与时序适应性三种目标对设计选择的影响。在八、九、十股三个可达设计中，最少用钢量对应八股；在15～75 s的121个起震时刻中，七条记录的最坏加速度最小值对应十股。以各时刻的同期最优设计为参照，最大相对损失最小的配置为九股，在半秒复核集和四条附加记录集中的最大相对损失分别为1.49%和0.47%。该结论限于所检输入、离散配置及30阶塔架模型。'
bs['07'].append(para('ref','[143] PADRÓN L A, CARBONARI S, DEZI F, et al. Seismic response of large offshore wind turbines on monopile foundations including dynamic soil–structure interaction[J]. Ocean Engineering, 2022, 257:111653. DOI:10.1016/j.oceaneng.2022.111653.'))
for key,add in [('b0139','在相同有效预压力的三种配置中，以最少筋材、最小化最坏加速度、最小化相对同期最优配置的最大损失为目标，分别选出八、十和九股。'),('b0142',' For three configurations with equal effective prestress, minimizing tendon mass, the worst acceleration, and the largest relative penalty against the best design at each onset selected eight, ten, and nine strands per tendon, respectively.')]:b[key]['text']+=add
insert('05','v18-out',[para('station','为排除DSLC单站控制联合包络的影响，另按台站分别计算121个时移的最大相对损失。COR1、DSLC、T1215和ZOVE单站均以九股最小，依次为1.18%、0.47%、1.26%和1.17%。基准组中八、九、十股在震动记录持续区间内的最坏加速度依次为1.3922、1.3800和1.3675 m/s²。采用半步长平均加速度Newmark法复核，每组记录中按最大相对损失选出的股数均保持为九股。上述复核共享结构模型与风输入。')])
d['online_revision']['version']='V18';(o/'manuscript-v8-bem.json').write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf8')
