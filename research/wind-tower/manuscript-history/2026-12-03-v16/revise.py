from pathlib import Path
import shutil,subprocess,json,pandas as pd
w=Path('work/v16');o=Path('outputs/学位论文修订V16');prev=Path('outputs/学位论文修订V15');shutil.copytree(prev/'figures',o/'figures',dirs_exist_ok=True)
def raw(k):return subprocess.check_output(['git','-C','work/r57repo','show','d9ec4b2:public/thesis-studio/editor-data/'+k])
d=json.loads(raw('manuscript-v8-bem.json'));(o/'owner-published-draft.json').write_bytes(raw('owner-published-draft.json'))
cs={c['id']:c['blocks'] for c in d['chapters']};b={x['id']:x for blocks in cs.values() for x in blocks}
def insert(ch,k,new):
 a=cs[ch];i=next(i for i,x in enumerate(a) if x['id']==k);a[i+1:i+1]=new
df=pd.read_csv(w/'截面配对结果.csv');means={}
for L,g in df.groupby('L_m'):
 means[L]=[abs(g[f'{k}_native_{u}']-g[f'{k}_local_{u}']).mean() for k,u in [('area','pct'),('gap','mm'),('pressure','MPa')]]
assert len(df)==16
p,q=means[.91],means[1.82]
cap='图6-5　两种截断长度下截面试件与整塔在同期截面需求下的响应比较'
insert('06','v14-length',[dict(kind='figure',id='v16-comparison',figure_asset='./thesis-figures/整塔与截面试件同期比较.png',figure_caption_match=cap,text=cap),dict(kind='text',id='v16-cross',text=f'图6-5取3.64、58.24、61.88及109.20 m四道接缝，分别比较纯风步4.5与5.0 s的截面状态。每个试件施加从同期整塔法向压力分布积分所得的轴力和双向弯矩，四个高度、两个时刻等权。半段长度从0.91 m增至1.82 m后，剩余面积比例的平均绝对误差由{p[0]:.2f}变为{q[0]:.2f}个百分点，最大开口的平均绝对误差由{p[1]:.3f}变为{q[1]:.3f} mm，峰值压力的平均绝对误差由{p[2]:.2f}变为{q[2]:.2f} MPa。图中虚线表示试件与整塔预测相等。上述八组截面状态共享一条风时程；压力积分提供了试件输入，因此本比较评价由截面合力恢复局部响应的误差。')])
b['b0139']['text']=b['b0139']['text'].replace('据此分别讨论控制记录选择、沿高接缝监测位置及线性内力回代的平衡条件。','同一截面的试件半长由0.91 m增至2.73 m，最大开口由0.475 mm增至1.375 mm，跨过整塔值0.852 mm。面积接近不足以验证最大开口。')
b['b0142']['text']=b['b0142']['text'].replace('These results inform record selection, joint monitoring and equilibrium checks on sectional demands recovered from linear response.','At that section, increasing the specimen half-length from 0.91 to 2.73 m increased the maximum opening from 0.475 to 1.375 mm, spanning the tower prediction of 0.852 mm. Agreement in contact area therefore did not establish accuracy in maximum opening.')
b['b0175']['text']+='何泽瑜[1]已按地震记录分别对照塔顶位移与加速度（图5-7、图5-8）。本文将比较对象限定为同一输入集，进一步计算参数改变时冻结候选名单对响应包络的低估，并报告前两名的相对间距。'
b['ed10-claim3']['text']=f'（3）量化了截面合力传递至干接缝试件时，端部截断对局部预测的影响。固定61.88 m缝在5.0 s的轴力和双向弯矩，半段长度由0.91 m增至2.73 m，剩余接触面积由50.00%变为47.44%，最大开口由0.475 mm增至1.375 mm，分别低于和高于整塔值0.852 mm。四道缝、两个时刻的同期对照见图6-5。该结果说明以面积吻合选定试件长度可能掩盖开口误差。截面压力合力的位置条件用于筛除不容许的内力分配。'
b['b0797']['text']=b['b0797']['text'].replace('以基准设定冻结候选名单','另在低预压模型中，以训练集冻结四工况候选名单')
b['b0799']['text']+='局部试件在同一条纯风时程上的截面对照用于识别传递误差。设计预压改变后的接缝开口及控制记录须由更新后整塔的同期结果确定。'
b['deg26-26']['text']+='Ren等[88]的压弯试件在循环加载中逐筋监测预应力变化（图18）。本文试件的附加中心压力为给定量，评价范围仅含规定截面需求下的局部响应。'
# Separate run bookkeeping from the physical methods; preserve original text for reproducibility.
ids=['b0448','b0449','b0507','b0516'];old={k:b[k]['text'] for k in ids}
(w/'计算输入与运行核对.md').write_text('# 整机计算输入与运行核对\n\n'+ '\n\n'.join(old.values()),encoding='utf8')
b['b0448']['text']='表3-8汇总Abaqus与OpenFAST之间的结构等效量。塔身质量、弯曲刚度与振型采用同一高程基准；频率及其差值按模型配置分别列示。'
cs['03'].remove(b['b0449']);b['b0507']['text']='36个分区阻尼工况均计算至700 s。';b['b0516']['text']='各通道按输出名称和单位读取。对三个风速等级的代表工况复核了33项通道映射。'
for oldtitle,newtitle in [('3.4.6 OpenFAST结构动力一致性验证与通过验证','3.4.6 结构动力等效结果'),('3.4.8 计算文件版本、哈希与可复现性记录','3.4.8 结构等效参数汇总'),('3.5.2 历史分区阻尼36工况正式重算与运行质量判定条件','3.5.2 分区阻尼工况与响应统计')]:
 for blk in b.values():
  if blk.get('text')==oldtitle:blk['text']=newtitle
# Treat the archived multibody branch as provenance rather than a second validation of the combined cases.
retain=['b0545','b0555','b0562','b0572','b0575','b0592','b0597']+[f'b{x:04d}' for x in range(599,608)]
archive=w/'计算输入与运行核对.md'
with archive.open('a',encoding='utf8') as f:
 f.write('\n\n## 柔性RNA建模文献与历史接口细节\n\n'+'\n\n'.join(b[k].get('text','') for k in retain))
for k in retain:cs['03'].remove(b[k])
insert('03','b0598',[dict(kind='text',id='v16-interface',text='气动弹性计算中，结构位移和转动改变叶素的瞬时来流与攻角，截面气动力经坐标变换传回结构网格[123,125]。比较两类网格上的载荷时，合力和合矩应换算至同一参考点。第四至六章使用预先计算的风载时程，塔架在地震下的运动不反馈至该时程。')])
for k,t in [('b0585','3.6.6 叶根六分量反力的平衡条件'),('b0588','3.6.7 旋转叶片的离心轴力')]:b[k]['text']=t
b['b0586']['text']='三片叶根的六分量反力须先转换至相同轴系，再按力臂移置至轮毂参考点。固定根特征值与三叶片对称性用于核查结构装配，两者均不提供运行时叶根反力的独立观测。'
d['online_revision']['version']='V16';(o/'manuscript-v8-bem.json').write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf8')
