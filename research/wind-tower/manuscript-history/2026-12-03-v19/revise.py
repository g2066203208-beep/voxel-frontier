from pathlib import Path
import json, shutil
import pandas as pd
w=Path('work/v19');previous=Path('outputs/学位论文修订V18');o=Path('outputs/学位论文修订V19')
o.mkdir(exist_ok=True);shutil.copytree(previous/'figures',o/'figures',dirs_exist_ok=True)
shutil.copyfile(previous/'owner-published-draft.json',o/'owner-published-draft.json')
m=json.loads((previous/'manuscript-v8-bem.json').read_bytes());blocks={c['id']:c['blocks'] for c in m['chapters']};b={v['id']:v for l in blocks.values() for v in l}
def add(i,t):return dict(kind='text',id='v19-'+i,text=t)
b['b0175']['text']+='对于同一有效预压力下的可行筋束，材料用量、绝对加速度峰值和相对同期最优方案的损失分别指向哪一配置？选型结果对阻尼取值与地震动分组的敏感程度如何？'
b['b0177']['text']+='对八、九、十股配置，分别按逐台站与跨记录包络计算最大相对损失，并在三个模态阻尼比下检验选型次序。'
a=pd.read_csv(w/'design-comparison.csv');rows=[['模态阻尼比','地震记录组','八股损失/%','九股损失/%','十股损失/%','最小峰值股数']]
for r in a.query("grid=='all'").itertuples():rows.append([f'{r.damping*100:g}%','基准组' if r.suite=='base' else '附加组',*[f'{v:.3f}' for v in [r.R8,r.R9,r.R10]],str(r.peak_best)])
p=pd.read_csv(w/'check_02_external/时序设计损失.csv');rx=p.groupby('n').regret_pct.max();peak=p.groupby('n').peak.max()
blocks['05'] += [dict(kind='caption',id='v19-caption',text='表5-8　模态阻尼与地震动分组对筋束选型的影响（每组121个起震时刻）'),dict(kind='table',id='v19-design-table',rows=rows),add('scope','表5-8中，每个时刻先对各记录的峰值取包络，再以该时刻三种配置中的最小包络为参照；表列损失为各时刻相对差值的最大值。固定有效预压力和两条风时程，各组均以九股的最大相对损失最低。按绝对加速度峰值选型时，基准组在三个阻尼比下均取十股；附加组在2%阻尼下则取八股，八、九、十股的峰值分别为4.2662、4.2698、4.2728 m/s²。'),add('record','2%阻尼下，将四个附加台站分开计算，COR1、T1215与ZOVE分别以十股的最大相对损失最低，仅DSLC以九股最低。四站合并时，振幅未经调节的DSLC记录控制包络。逐站结果中出现的最优配置差异，表明跨站取包络后所得配置受记录振幅和分组影响。'),add('check',f'2%阻尼附加组采用半步长平均加速度Newmark法复核，八、九、十股的最大相对损失分别为{rx[8]:.3f}%、{rx[9]:.3f}%和{rx[10]:.3f}%，按损失取{int(rx.idxmin())}股，按绝对峰值取{int(peak.idxmin())}股。在此组的60个半秒复核点，八股与九股的最大相对损失为0.322%和0.330%，排序反转；半步长复核也选出八股。两种积分采用同一组模态与输入，复核范围限于离散时间积分。')]
monitor=b['ed10-claim2'];blocks['07'].remove(monitor);monitor['text']=monitor['text'].replace('（2）','',1);blocks['07'].insert(blocks['07'].index(b['b0796']),monitor)
b['ed10-claim3']['text']=b['ed10-claim3']['text'].replace('（3）','（2）',1)
b['b0797']['text']='（1）在总有效预压力固定的分节混塔上，比较了地震到达时刻未知时筋束选型对设计目标及记录分组的依赖性。八、九、十股配置中，八股用钢量最少。七条基准记录在0.5%、1%和2%阻尼下均以十股的最坏塔顶加速度最低，以九股相对于同期最优方案的最大损失最低。更换四条台站记录后，在2%阻尼下，绝对峰值最优配置转为八股；四站包络的最大相对损失仍以九股最低，但其中三个台站单独验算时以十股最低。该差异界定了从记录包络推及单站设计的适用范围（图5-3、表5-7和表5-8）。'
b['b0139']['text']+='在2%阻尼的四个附加台站中，合并包络以九股的最大相对损失最低，三个台站单独计算则以十股最低。'
b['b0142']['text']+=' At 2% modal damping, nine strands minimized the maximum relative penalty for the envelope of the four additional stations, whereas separate evaluation selected ten strands at three stations.'
m['online_revision']['version']='V19'
(o/'manuscript-v8-bem.json').write_text(json.dumps(m,ensure_ascii=False,indent=2),encoding='utf8')

