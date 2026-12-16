#!/usr/bin/env python3
"""Evidence-bounded manuscript revision. Does not manufacture missing results."""
from pathlib import Path
import copy,hashlib,json,re
P=Path('public/thesis-studio/editor-data/manuscript-advisor-v31.json')
R=Path('research/wind-tower/reviews/repair-20261217');R.mkdir(parents=True,exist_ok=True)
raw=P.read_bytes();old=json.loads(raw);doc=copy.deepcopy(old)
if 'repair_20261217' in doc.get('online_revision',{}):
    print('MANUSCRIPT_ALREADY_REPAIRED');raise SystemExit(0)
sourcehash=hashlib.sha256(raw).hexdigest()
snapshot=R/'source_snapshots/manuscript-before-repair.json'
snapshot.parent.mkdir(parents=True,exist_ok=True);snapshot.write_bytes(raw)
blocks={b['id']:b for c in doc['chapters'] for b in c['blocks'] if b.get('id')}
changes=[]
def patch(id,text):
    assert id in blocks,id
    b=blocks[id];before=b.get('text','');b['text']=text
    changes.append({'id':id,'before':before,'after':text})

patch('v32b-native-modal','低预应力详细整塔模型的前两阶频率为0.15404 Hz和0.15457 Hz。以35个塔段顶环的第一阶水平振型归一化比较，模态置信准则（MAC）[42]为0.99969，最大归一化点差约0.0097；一阶频率较文献值0.1361 Hz高13.18%。MAC衡量振型相关性，不能替代频率一致性验证。结合静力柔度对照可见模型间存在响应差异，但频率差不能仅归于刚度，仍须在相同质量分布、边界和预应力条件下分离各因素影响。')
patch('v34-rna-transfer-method','沿每支叶片参考弧长建立气动40节点至结构51节点的对应关系，将等效力按相邻结构节点权重分配，并计入气动作用点至目标插值点的偏心力矩。固定参考构形与由OpenFAST运动几何插值得到的虚拟构形分别用于对照。偏心补偿使映射前后合力矩在代数上保持一致，残差用于检验计算实现，不能独立证明局部应力、动力能量或结构实际运动正确。虚拟构形不是Abaqus求解位移，也不同时作为强制位移边界施加。对照结果见表3-29及图3-39。')
patch('v35-full-map','两组600 s有效气动时程各包含12001个样本，气动120节点的等效荷载传至153个虚拟移动结构节点。NTM与1ETM最大位置差分别为0.138502 m和0.138521 m，附加节点力矩模值之和峰值分别为68.503 kN·m和76.863 kN·m；整体力系计算残差均小于1.4×10⁻¹⁵。每组形成918条叶片力及力矩幅值，与144条塔身风阻幅值组成1062条候选幅值，采用前10 s平滑加载。幅值数量和力系残差不构成全塔加载有效性的证明：初始方位、变转速、桨距、初始平衡及实际有限元运动构形仍须一致性验证。')
patch('v36-shaft-limit','在最初0.5 s升速的隔离柔性算例中，无重力及重力后运动的连接器反力矩绝对峰值分别为591.260和588.199 MN·m，均在8.98 s出现。随后两组刚性及三组柔性验证的已提交汇总表明：同为5 s升速，最大时间增量0.01 s与0.005 s的末转角均为7.539822578 rad、末角速度均为1.005309701 rad/s；以0.01 s结果为分母，0.005 s结果的末动能、阻尼耗能和外功变化分别为+0.0921%、−0.0189%和+0.0927%，力矩绝对峰值、正峰值和峰峰值变化分别为+1.2552%、+4.5564%和+2.5698%，末时刻力矩绝对值变化为−7.1698%，末5 s样本RMS变化为−0.2992%。这些数值只支持所报告统计量的步长敏感性比较，不证明全时程、梁内力、局部应力或整塔动力学已收敛。0.5 s与5 s升速的30%末角差来自不同给定运动历程，不能归因于时间步。')
patch('v8r5-summary-1','本章给出随机风场、风轮气动力、塔身准定常风阻及七组双水平地震动的计算与处理方法。既有36组OpenFAST算例用于运行和截面响应统计；新增较高风速、理想停机及规定脱网顺桨算例用于代表性运行状态研究。22 m/s两种湍流的叶片运动气动力与塔身荷载已形成同步候选幅值，并通过数据及力系核查；该核查不等同于实际旋转有限元模型验证。较高研究目标谱拟合及18份地震候选输入属于扩展工况准备，不等同于7度、8度正式设计波组。隔离RNA运动学与重力核对、同升速时间步比较属于分层诊断；新增全塔响应、局部损伤及结构改进效果尚不在已验证结果范围内。')
patch('adv31-ch5-32a','钢材状态应依据对应本构、同点总应力及必要的塑性应变评价；混凝土应结合主应力、拉压损伤及应变，预应力筋应采用总轴向应力并核查锚固传力。现有模态动力场不提供经验证的非线性损伤演化，不能据此判定法兰屈服、混凝土破坏或连接失效。当前过渡法兰的理想绑定连接约束了界面相对运动，其应力结果不构成界面分离、滑移或真实螺栓失效的模拟证据。')
patch('adv31-ch5-4a','结构改进应由已验证的控制机制出发，先确定控制材料点、截面内力、初始预应力状态及候选失效形式，再选择对应的局部构造参数。原结构与候选结构应采用一致外部时程、评价窗及物理边界，分别建立自身平衡初态；同时比较局部总应力、变形、相邻部位需求、整体质量和动力特性。当前动态扰动场只能用于筛选局部研究位置，尚不足以选定具体改进构造。本文现有结果不包含改进前后复算，因此不报告未经计算的改善比例或优化效果。')
patch('adv31-ch5-5a','三项代表工况的已保存场帧中，过渡法兰组合作用动态Mises场极值为143.10 MPa，较单独风荷载场极值增加3.16%。该比较定位的是离散时刻、区域包络意义下的受力需求；约1 s场输出不能保证捕获连续时程严格峰值。条件范数区间只用于一致性诊断，不证明同点应力叠加成立。局部控制材料点、破坏模式以及结构改进有效性仍须由同点总应力、实际构造和对照计算确定。')
patch('b0795','（1）原型复现模型一阶水平弯曲频率与文献数值模型相差0.79%。低预应力详细整塔模型的一阶振型MAC为0.99969，一阶频率却高13.18%。两项结果分别属于不同模型，不能相互替代。振型相关性接近并不证明频率一致；结合静力柔度差异，需进一步在统一质量、边界、预应力及截面刚度条件下解释差异，前四阶同类振型验证尚不完整。')
patch('v31-con-fat','（4）三项代表性模态动力场的已保存帧中，过渡法兰组合作用动态Mises场极值为143.10 MPa，较单独风荷载增加3.16%，同一作用相位的场极值增加4.43%。这些是动态扰动应力和区域包络的比较，尚未与初始平衡应力在同一材料点组合，不能据此给出屈服、损伤、最先破坏部位或结构改进结论。')
patch('b0799','现有结论受到模型层级、输出采样、载荷传递假设和验证范围的约束。多阶模态对应、实际旋转构形上的气动力传递、场址长周期设计地震输入、同点总应力与过渡区材料状态尚需补足；针对控制机制的结构改进及同条件复算是本研究仍须完成的核心任务，不作为已经取得的成果。完成上述工作后，可进一步研究不同运行控制状态、基础相互作用及不确定性对结论的影响。')
patch('b0830','[38] WANG Z, HUANG D, HE M, LI Z. Numerical Simulation and Fatigue Analysis of the Grout Layer Replacement for Horizontal Joint of Wind Turbine Prestressed Concrete Tower[J]. International Journal of Concrete Structures and Materials, 2025, 19: 68. DOI:10.1186/s40069-025-00800-5.')

# Preserve historical Word/PDF lineage, but never label it as the revised export.
doc['source']['download_scope']='historical_source_not_current_revision'
doc['publication_state']={
 'status':'research_working_draft_not_submission_ready',
 'current_text':'editor-data/manuscript-advisor-v31.json',
 'historical_downloads_are_current':False,
 'current_docx_pdf_verified':False,
 'unresolved_required_research':['same-point total stress and local material state','mechanism-based structural improvement and like-for-like recomputation','overall model/operating-condition acceptance','new native evidence recovery'],
 'label_zh':'当前在线稿：证据修订工作稿；历史Word/PDF不代表本轮内容，尚非送审定稿。'
}
doc['online_revision']['repair_20261217']={
 'source_main_commit':'2df7a43dc16d68e2347bf0041fc02ca7d87596f4',
 'before_sha256':sourcehash,
 'rna_summary_source_commit':'382eaa2c3368242a33648e3ea1b13435e65074ca',
 'scope':'Corrected numerical definitions and conclusion boundaries; no new structural solve or fabricated chapter 5 result.',
 'canonical_sensitivity':'research/wind-tower/experiments/ISSUE52_RIGID_REFERENCE_20261216/flex_sensitivity_summary.json',
 'changed_blocks':[x['id'] for x in changes],
 'paper_38_source':'https://link.springer.com/article/10.1186/s40069-025-00800-5',
 'new_native_odb_independently_read':False,
}
P.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(R/'manuscript_changes.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2)+'\n')
public=Path('public/thesis-studio/review-status.json')
public.write_text(json.dumps({'schema':1,'revision':'V31-EVIDENCE-REPAIR-20261217',**doc['publication_state'],'issue':'https://github.com/g2066203208-beep/voxel-frontier/issues/52'},ensure_ascii=False,indent=2)+'\n')
# Six chapter structure, data rows, equations and figures are not replaced by invented results.
assert [c['id'] for c in doc['chapters']]==[c['id'] for c in old['chapters']]
assert sum(c['id'] in ['01','02','03','04','05','06'] for c in doc['chapters'])==6
for before,after in zip(old['chapters'],doc['chapters']):
    assert len(before['blocks'])==len(after['blocks'])
    for x,y in zip(before['blocks'],after['blocks']):
        for k in ('rows','figure_asset','equation_latex','equation_label'):
            assert x.get(k)==y.get(k),(x.get('id'),k)
assert '1.2552%' in blocks['v36-shaft-limit']['text']
assert '不包含改进前后复算' in blocks['adv31-ch5-4a']['text']
assert '10.1186/s40069-025-00800-5' in blocks['b0830']['text']
print('MANUSCRIPT_REPAIR_PASS',len(changes),'blocks; original tables, equations and figure references preserved')
# Output where [38] is actually cited to retain an inspectable applicability check.
for c in doc['chapters']:
    for b in c['blocks']:
        if '[38]' in b.get('text','') and b.get('id')!='b0830':print('REF38_CONTEXT',c['id'],b['id'],b['text'])
