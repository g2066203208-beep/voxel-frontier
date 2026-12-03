from pathlib import Path
import json,subprocess,shutil
import pandas as pd,numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
w=Path('work/v17');o=Path('outputs/学位论文修订V17');o.mkdir(exist_ok=True);shutil.copytree('outputs/学位论文修订V16/figures',o/'figures',dirs_exist_ok=True)
raw=lambda f:subprocess.check_output(['git','-C','work/r57repo','show','d0c536d:public/thesis-studio/editor-data/'+f])
d=json.loads(raw('manuscript-v8-bem.json'));(o/'owner-published-draft.json').write_bytes(raw('owner-published-draft.json'));bs={c['id']:c['blocks'] for c in d['chapters']};allb={b['id']:b for c in bs.values() for b in c}
g=pd.read_csv(w/'screen.csv');chk=pd.read_csv(w/'independent.csv');assert len(chk)==10
scenarios=[('1%，30 s',w),('2%，30 s',w/'damping0.02_onset30'),('1%，60 s',w/'damping0.01_onset60')]
out=[]
for name,f in scenarios:
 z=pd.read_csv(f/'cases.csv');assert len(z)==70
 for n,group in z.groupby('strands'):
  assert len(group)==14
  for field in ['U_m','A_ms2','delta_MPa']:
   b=group.loc[group[field].idxmax()]
   out.append([name,n,field,b[field],b.wind+'_'+b['eq']])
env=pd.DataFrame(out,columns=['setting','n','metric','value','case']);env.to_csv(w/'控制工况.csv',index=False,encoding='utf-8-sig')
# Use all feasible points in each setting; objectives include material use and response.
pareto=[]
for name,h in env.groupby('setting',sort=False):
 v=h.pivot(index='n',columns='metric',values='value').join(g.set_index('strands')[['mass_t','force_feasible']]).query('force_feasible').drop(columns='force_feasible')
 for n,a in v.iterrows():
  dominated=any((x<=a).all() and (x<a).any() for _,x in v.iterrows())
  pareto.append([name,n,not dominated])
pd.DataFrame(pareto,columns=['setting','n','nondominated']).to_csv(w/'非支配解.csv',index=False,encoding='utf-8-sig')
plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':9})
fig,axs=plt.subplots(1,2,figsize=(7.5,3.25),layout='constrained')
for label,f in scenarios:
 t=pd.read_csv(f/'designs.csv').query('strands>=8').set_index('strands')
 for ax,m in zip(axs,['U_m','A_ms2']):ax.plot(t.index,100*(t[m]/t.loc[8,m]-1),marker='o',label=label)
for ax,y in zip(axs,['震后位移包络变化 / %','震后绝对加速度包络变化 / %']):
 ax.set(xlabel='每束股数',ylabel=y,xticks=[8,9,10]);ax.grid(axis='y',alpha=.2)
axs[1].legend(title='阻尼比，起震时刻',frameon=False,fontsize=8)
file='筋束配置与风震响应包络.png';fig.savefig(o/'figures'/file,dpi=300);plt.close(fig)
title='5.4 有效预压力约束下的筋束用量与响应权衡'
cap='图5-2　相同有效预压力下各配置相对八股基准的响应包络变化'
rows=[['每束股数','筋材质量 / t','张拉至1280 MPa时有效力 / MN','达到目标所需张拉应力 / MPa','位移包络 / m','加速度包络 / (m·s⁻²)']]
for x in g.itertuples():
 yes=x.force_feasible;rows.append([str(x.strands),f'{x.mass_t:.2f}',f'{x.capacity_MN_at1280:.3f}',f'{x.required_jack_MPa:.1f}' if yes else '超出上限',f'{x.U_m:.4f}' if yes else '—',f'{x.A_ms2:.4f}' if yes else '—'])
def block(id,txt,kind='text'):return dict(id='v17-'+id,kind=kind,text=txt)
bs['05']+= [block('heading',title,'h2'),block('design','保持36个束位、单股面积140 mm²和总有效预压力39.7536 MN不变，将每束股数取为6至10的整数。沿用第二章的分批张拉、锚具回缩、接缝压密及长期损失假设，先在项目张拉控制应力1280 MPa处计算各配置的有效力。对达到目标的配置反求张拉应力，再在原30阶模态子空间内更新筋束截面积、质量及惯性力参与项，保持目标张力刚度一致。表中质量仅计钢绞线。'),block('tabcap','表5-6　筋束配置的有效预压力可达性及基准风震响应','caption'),dict(id='v17-table',kind='table',rows=rows),block('choice','六股和七股配置在张拉控制应力下均未达到目标有效力。以满足目标后的筋材质量最小为目标，五种候选中取每束八股。若同时降低绝对加速度，则增加用钢量可改善基准响应：八股增至十股使筋材质量增加25%，位移包络从1.9180 m降至1.9157 m，加速度包络从1.0448 m/s²降至1.0301 m/s²。表5-6取1%阻尼、30 s起震及14个震后窗口；图5-2另外分别改变阻尼与起震时刻，每条曲线以本设定的八股配置为分母。'),dict(id='v17-designfig',kind='figure',text=cap,figure_caption_match=cap,figure_asset='./thesis-figures/'+file),block('verify',f'对五种股数分别选取1ETM_EQ04与1ETM_EQ05，将风震广义力合并输入，以0.0025 s步长的平均加速度法独立积分，并在原0.005 s网格比较峰值。十组对照中位移、绝对加速度和筋束拉应力增量的最大相对差分别为{chk.du_pct.abs().max():.4f}%、{chk.da_pct.abs().max():.4f}%和{chk.ds_pct.abs().max():.4f}%。该比较检验同一降阶方程的积分及输入叠加。八股配置的详细模型还须通过预压与重力平衡；附加股数方案的锚固构造、疲劳及施工条件均未纳入本项质量最小化。')]
pos=next(i for i,x in enumerate(bs['front']) if x['id']=='deg-evidence-51');bs['front'].insert(pos,dict(allb['deg-evidence-50'],id='v17-toc',text=title))
allb['b0795']['text']+=' 在保持39.7536 MN有效预压力的五种配置中，满足项目张拉应力上限的最少用量为每束八股；该选择对应固定束位与给定损失假设。'
h=env.query("metric=='A_ms2'").pivot(index='n',columns='setting',values='value')
gain=100*(h.loc[10]/h.loc[8]-1)

# Use explicit setting labels, independent of column sort order.
reversal=f'固定1%阻尼，八股增至十股在30 s起震时使震后绝对加速度包络降低{abs(gain["1%，30 s"]):.2f}%，在60 s起震时则使其上升{gain["1%，60 s"]:.2f}%。'
next(x for x in bs['05'] if x['id']=='v17-choice')['text']+=reversal+'在所检时序中，增加筋材对加速度的影响方向发生了改变。'
allb['b0797']['text']+=' 在保持有效预压力一致的配置比较中，'+reversal
for delay,folder in [(30,w),(60,w/'damping0.01_onset60')]:
 check=pd.read_csv(folder/'independent.csv').query("wind=='1ETM' and eq=='EQ04'").set_index('strands')
 change=100*(check.loc[10,'A_ms2']/check.loc[8,'A_ms2']-1)
 if delay==30:short_change=change
 else:long_change=change
next(x for x in bs['05'] if x['id']=='v17-verify')['text']+=f'两种起震时刻的加速度包络均由1ETM_EQ04控制。对该记录独立积分，八股增至十股在30 s和60 s起震设定下所得加速度变化率分别为{short_change:+.2f}%和{long_change:+.2f}%，复现了变化方向的反转。'
d['online_revision']['version']='V17';(o/'manuscript-v8-bem.json').write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf8')
print(pareto)
