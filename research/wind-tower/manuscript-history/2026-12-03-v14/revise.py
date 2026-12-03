from pathlib import Path
import json,shutil,subprocess,pandas as pd
o=Path('outputs/学位论文修订V14');o.mkdir(exist_ok=True);prev=Path('outputs/学位论文修订V13');shutil.copytree(prev/'figures',o/'figures',dirs_exist_ok=True);w=Path('work/v14')
raw=lambda f:subprocess.check_output(['git','-C','work/r57repo','show','5a271b0:public/thesis-studio/editor-data/'+f])
d=json.loads(raw('manuscript-v8-bem.json'));(o/'owner-published-draft.json').write_bytes(raw('owner-published-draft.json'));blocks=next(c['blocks'] for c in d['chapters'] if c['id']=='06')
def after(k,new):
 i=next(i for i,b in enumerate(blocks) if b['id']==k);blocks[i+1:i+1]=new
after('v13-equilibrium',[dict(kind='paragraph',id='v14-residual',text='将两次平衡试算的迭代残差节点映射至未变形网格，在步时间0.35～0.40范围内，原设置与线搜索设置分别有38/40和44/47次最大标度残差力位于第31节混凝土塔段。上述节点均位于塔段上下端面之间，出现最多的403号节点高程为111.30 m，距上端法兰连接面0.70 m。在原作业步时间0.388281的保存帧，第30、31节之间144个接触输出点的压力范围为1.42～3.28 MPa。第31节塔段384个材料积分点中，144点的拉伸损伤变量大于零，最大值为0.153。该帧同时存在界面压紧和塔段内部材料非线性；残差位置不能单独判定失稳原因。'),dict(kind='paragraph',id='v14-anc',text='按36处顶锚逐一核对三向位移方程及节点初始坐标。108条方程的四节点插值权重之和均为1，单位力传递的等效力臂误差最大为5.58×10⁻⁸ m。该项核验对应锚点的离散位置与力矩传递；法兰局部应力仍取决于支承面及其邻近网格。')])
loc=Path('outputs/混塔局部传力核验');rows=[['模型','半段长度 / m','剩余面积 / %','最大开口 / mm','峰值压力 / MPa']]
import numpy as np
native=pd.read_csv(loc/'all_native_joints.csv').query('upper==18 and time==5').iloc[0];rings=np.load(loc/'all_native_rings.npz');assert rings['time'][-1]==5
rows.append(['低预压整塔','—',f'{100*native.CAREA_over_initial:.2f}',f'{native.native_max_COPEN_mm:.3f}',f'{rings["p_MPa"][-1,16].max():.2f}'])
for label,p,L in [('原长试件',loc/'bench_96.csv',.91),('加长试件',w/'bench_96.csv',1.82),('三倍长试件',w/'triple/bench_96.csv',2.73)]:
 a=pd.read_csv(p).query('upper==18').set_index('step');v=a.loc['LOW_PRELOAD'];rows.append([label,str(L),f'{100*v.CAREA_m2/a.loc["CENTER"].CAREA_m2:.2f}',f'{v.max_gap_mm:.3f}',f'{v.peak_MPa:.2f}'])
after('v11-ring-note',[dict(kind='caption',id='v14-cap',text='表6-4　61.88 m接缝在5.000 s截面需求下的试件长度对照'),dict(kind='table',id='v14-table',rows=rows),dict(kind='paragraph',id='v14-length',text=f'保持同期轴力、双向弯矩、材料、接触关系及各向单元尺寸一致，将接缝至两端边界的距离依次取0.91、1.82和2.73 m，轴向单元层数分别为4、8和12。最大开口由{rows[2][3]} mm依次增至{rows[3][3]}和{rows[4][3]} mm，整塔对应值为{rows[1][3]} mm。表6-4分别列示接触面积、开口和压力，以检验端部截断位置对不同观测量的影响。延长试件后开口继续增长。尽管中间长度的计算值接近整塔结果，单一工况下的接近不足以确定通用截断长度。试件保留平截面端部约束及弹性本构。')])
byid={b['id']:b for c in d['chapters'] for b in c['blocks']}
byid['b0177']['text']+='对61.88 m接缝，固定同一时刻的截面需求和单元尺寸，改变接缝至试件边界的距离，以区分接触面积与开口幅值对截断位置的敏感性。'
byid['b0181']['text']+='七组地震记录用于比较给定输入下的结构响应；本文的参数化目标谱用于波组筛选，场址地震危险性不在评价范围内。'
byid['ed10-claim3']['text']+='在61.88 m截面的短程纯风对照中，截面需求保持不变，接缝至端部约束的距离从0.91 m增至2.73 m，最大开口从0.475 mm增至1.375 mm，剩余接触面积比例仅从50.00%变为47.44%左右。即使截面合力一致，局部开口估计仍对端部边界位置敏感。'.replace('47.44%左右',rows[4][2]+'%')
d['online_revision']['version']='V14';(o/'manuscript-v8-bem.json').write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf8');print(rows)
