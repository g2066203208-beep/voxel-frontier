"""Build the advisor reply from the original template and audited, paired results."""
from pathlib import Path as P
from copy import deepcopy as cp
from docx import Document
from docx.text.paragraph import Paragraph
from docx.table import Table
from docx.oxml.ns import qn
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
import csv,json
home=P(__file__).resolve().parent
root=home.parent
out=home/'v13/meeting'
rated=root/'rated/results'
def table(f):
    with f.open(encoding='utf-8-sig')as src:return list(csv.DictReader(src))
aux=root/'height13/data'
ind=json.loads((aux/'independent.json').read_bytes())
win=json.loads((aux/'window.json').read_bytes())
src=json.loads((aux/'profile_check.json').read_bytes())
assert src['verified'] and ind['verified'] and src['model']=='IR120' and src['input_sha256']==ind['input_sha256']
assert all(ind[t]['n']==49800 and ind[t]['max_error_frame_peak_MPa']<3.31e-6 for t in ('W11','D11'))
assert round(ind['W11']['max_MPa'],3)==330.713
assert win['start']==76.385 and win['end']==137.975 and win['paired_frames']==61 and win['positive']==31
profile=table(aux/'profile_peaks.csv')
assert len(profile)==105 and src['fields_per_case']==250
windows=table(aux/'window.csv')
wdata={(q['window'],int(q['segment'][5:7])):q for q in windows}
assert len(wdata)==62
increases=[float(wdata['central',j]['pct'])for j in range(1,32)]
assert [round(min(increases),2),round(max(increases),2)]==[6.22,10.78]
assert all(abs(float(wdata['all',j]['pct']))<.001 for j in (1,31))
audit=json.loads((rated/'checks.json').read_bytes())
assert set(audit)=={'100','120'} and all(all(x['checks'].values()) for x in audit.values())
five={(r['mm'],r['case']):r for r in table(rated/'five_speed.csv')}
two={(r['mm'],r['case']):r for r in table(rated/'peaks.csv')}
rings={(r['case'],float(r['height_m'])):float(r['Aa_m_s2'])for r in table(rated/'height.csv') if r['mm']=='100' and int(r['nodes'])>1}
assert len(five)==20 and len(two)==8 and len(rings)==32
heights=sorted(y for case,y in rings if case=='C11')
joint=min(heights,key=lambda y:abs(y-112))
assert len(heights)==8 and abs(joint-112)<.01
hmax=max(heights,key=lambda y:rings['C11',y])
def height(y):return ('%.3f'%y).rstrip('0').rstrip('.')
def resp(mm,code,col):return float(five[str(mm),'C'+code][col])
def level(code,col):return float(two['100',code+'11'][col])
speeds=[('09','9.344'),('11','11.4'),('15','15'),('19','19.202'),('24','24')]
def highest(col):return max(speeds,key=lambda p:resp(100,p[0],col))[1]
n_down=sum(resp(120,k,'plate_ratio')<resp(100,k,'plate_ratio')for k,_ in speeds)
effect='五档名义峰值应力比均未降低。' if n_down==0 else f'五档中有 {n_down} 档的名义峰值应力比降低。'
out.mkdir(parents=True,exist_ok=True)
doc=Document(root.parent/'v09/deliver/Advisor-Reply.docx')
ps=doc.paragraphs
pcount=json.loads((home/'v13/print/pages.json').read_bytes())['page_count']
assert len(ps)==38
def fill(p,s):
    r=p.runs[0];r.text=s
    for x in list(p._p):
        if x!=r._r and x.tag!=qn('w:pPr'):p._p.remove(x)
def change(i,s):fill(ps[i],s)
def add(i,s):
    x=cp(ps[i]._p);ps[25]._p.addprevious(x)
    p=Paragraph(x,ps[25]._parent);fill(p,s);return p
for p in ps:
    for link in list(p._p.findall(qn('w:hyperlink'))):
        for r in list(link.findall(qn('w:r'))):
            link.addprevious(r)
            for u in list(r.iter(qn('w:u'))):u.set(qn('w:val'),'none')
        p._p.remove(link)
for key in [k for k,v in doc.part.rels.items()if v.is_external]:doc.part.drop_rel(key)
change(1,'两位老师好！按照上次讨论的意见，我把论文重点放在高耸混合塔筒的动力响应和 112 m 钢混结合部。现在集中回答两个问题。提高风速和地震强度时，哪些工况控制整塔响应？针对薄弱部位加厚法兰内环后，其他部位的受力如何变化？')
change(3,'我已删去疲劳分析。第一章从现有研究不足引出研究问题和技术路线，第二章说明模型及验证依据，第三章交代荷载与组合方法，第四章研究三类作用下沿塔高的响应变化，第五章追踪结合部的传力和应力集中并复核改进效果，第六章归纳结论及适用范围。')
ps[4].runs[1].text='沿用首批 7 项 Abaqus 计算。整塔多风速对照原有 22 步，另为内环加厚方案补算额定单风和 7 度设防组合，共 24 个模态动力步。分量反算不另计。'
ps[5].runs[1].text=f'论文六章，审阅稿共 {pcount} 页，汇报稿 21 页。第 3 页列出同一地震动下五档风的比较，第 4 页汇报当前困难和计划，附表按原谈话时标分别列出两位老师的意见与我的处理。'
change(8,'我核查了湖南大学何泽瑜学位论文表 3-4、表 4-1。0.1361 Hz 是塔顶集中质量模型自由衰减仿真的首频。按该原型复现得到 0.1372 Hz，偏高 0.79%。带柔性叶片的低预压模型首频偏高 13.18%。按塔顶振幅归一后，文献式（3.24）在交界处为 0.4985，低预压模型首弯两主向分别为 0.4923 和 0.4935。')
change(9,'低预压模型前四阶为 0.1540、0.1546、0.5269、0.5723 Hz。核查 35 个塔环与 155 个风轮机舱质量点后，辨识出前两阶为塔身弯曲，后两阶以叶片运动为主。本次动力对照中，原构造前四阶为 0.1492、0.1497、0.5257、0.5745 Hz。同构型高阶外部资料仍缺。')
change(12,'降阶模型中，三档风速、两类湍流与七组记录组成 42 项对照，含 14 项额定、28 项非额定组合。为考察额定以上的运行区间，我另生成 15、24 m/s 两档正常湍流风场。')
change(13,'嘉鱼地区的风资料用于工况选择。缺少具体机位勘察资料，本文不作已建机组的实测复现。')
assert all(not r['legacy_equivalence']['same_loading'] and not r['legacy_equivalence']['included_in_new_wind_series'] for r in audit.values())
assert [two['100',k]['source'] for k in ['W11','E07','F11','C11']]==['signed_combination','A_native','F11_step','C11_step']
add_error=100*(sum(float(two['100',k]['Aa_m_s2']) for k in ('W11','E07'))/float(two['100','C11']['Aa_m_s2'])-1)
change(17,'我把 6 档风速与 3 个互斥震强区间配成 18 类。概率权重用于选样，与设计组合系数分开。整塔分析先施风 30 s，再持续施风并加入双水平地震动。原构造额定风与 EQ07 罕遇目标组合下，两项绝对加速度峰值直接相加，比同步计算高 %.2f%%。'%add_error)
change(19,ps[19].text.replace('我用同一条地震记录 EQ07 按首阶谱值调幅','降阶分析中，我将 EQ07 按首阶谱值调幅'))
change(21,'原构造和加厚方案的旧额定单风和旧 EQ04 组合均有额外重力增量。我撤回旧弯矩比较。图 4-16 改用加厚方案额定单风与设防组合，比较 35 段位移及轴向应力增量、31 个混凝土截面的弯矩增量。')
y=cp(ps[3]._p);ps[22]._p.addprevious(y)
fill(Paragraph(y,ps[22]._parent),'起震后 76.385～137.975 s 对应双向地面加速度平方和累积积分的 5%～95%。按这 61 个整秒场，组合下 31 处合弯矩增量峰值比单风高 6.22%～10.78%。取全窗时，0.455 和 109.55 m 两处的组合峰值与单风近似，控制时刻均在上述时段之前。')
change(23,'在同一积分点把初态与动力扰动的六个应力分量相加，再求等效应力。针对法兰内侧应力集中，我将内环由 100 加厚到 120 mm，在额定风下复核三类作用，并检查外缘。')
pair=[['作用','原构造 / MPa','加厚后 / MPa','全区降幅','外缘增幅']]
for case,txt in [('W11','额定单风'),('E07','单震 EQ07'),('C11','组合')]:
    orig,improved=two['100',case],two['120',case]
    assert all(int(r['plate_fields'])==250 for r in (orig,improved))
    full=lambda r:float(r['plate_MPa'])
    edge=lambda r:float(r['outer_MPa'])
    pair.append([txt,'%.3f'%full(orig),'%.3f'%full(improved),'%.2f%%'%(100*(1-full(improved)/full(orig))),'%.2f%%'%(100*(edge(improved)/edge(orig)-1))])
for row,vals in zip(doc.tables[0].rows,pair):
    for cell,txt in zip(row.cells,vals):fill(cell.paragraphs[0],txt)
change(24,'表中单风为分量反算值，加厚方案另有独立单风核验，250 帧的全法兰峰值最大绝对差为 3.31×10⁻⁶ MPa。单震与组合均为独立动力步，采用 7 度罕遇目标 EQ07。前两数值列均为全法兰峰值。')
add(14,'提高风速后，钢混结合部的需求怎样变化')
add(2,'五档风与同一条双向地震记录')
add(3,'我用 TurbSim 生成 15、24 m/s 两档入流，再用 OpenFAST 计算风轮荷载。按结构比较窗统计，风轮顺风向力均值由 0.799 降至 0.510 MN，112 m 以上塔身顺风阻力均值由 14.59 增至 36.73 kN。24 m/s 取运行样本。另三档复用既有入流，每档只取一个种子。')
add(3,'由各自的预压与重力平衡态提取 30 阶振型。下表均取起震后 248.995 s，地震动用 EQ07，按降阶模型首阶、7 度罕遇目标定幅。位移和绝对加速度为原构造 160 m 参考点水平合量峰值，末两列为全法兰等效应力保存帧峰值。')
z=cp(doc.tables[0]._tbl);ps[25]._p.addprevious(z);ta=Table(z,doc._body)
for _ in range(2):z.append(cp(ta.rows[-2]._tr))
for j,r in enumerate([['风速 / (m/s)','位移 / m','加速度 / (m/s²)','原构造 / MPa','IR120 / MPa']]+[[s]+['%.3f'%resp(100,k,col)for col in ('U_m','Aa_m_s2','plate_MPa')]+['%.3f'%resp(120,k,'plate_MPa')]for k,s in speeds]):
    for c,value in zip(ta.rows[j].cells,r):
        p=c.paragraphs[0];fill(p,value);p.runs[0].font.size=Pt(10)
add(2,'额定风下的地震水准与沿高加速度')
add(3,'固定 11.4 m/s 正常湍流，将同一记录由 7 度多遇目标调至罕遇目标，原构造参考点绝对加速度峰值由 %.3f 变为 %.3f m/s²，全法兰峰值由 %.3f 变为 %.3f MPa。两种构造的多遇、罕遇组合均有独立动力步。原构造多遇步完整输出后作业中止，仅补算罕遇步。'%(level('F','Aa_m_s2'),level('C','Aa_m_s2'),level('F','plate_MPa'),level('C','plate_MPa')))
add(3,'图 4-19 比较两级组合的 8 个塔环。按 0.025 s 间隔提取 312 个节点的水平加速度，分量先作环平均，再加地面输入并取合量。罕遇目标组合下，112 m 交界环峰值为 %.3f m/s²，八环中最大值在 %s m 处。单风和单震的环响应由两级组合逐分量分离。'%(rings['C11',joint],height(hmax)))
add(2,'加厚内环的作用及局限')
add(3,'9.344 m/s 组合中，原法兰在 126 s 达到整秒峰值，混凝土侧合弯矩在 131 s 达峰。按 0.05 s 加密观察 48 个积分点，选点峰值为 368.132 MPa，出现在 153.25 s。我把全区保存帧与局部加密时程分列，分别核查峰值及其位置。')
add(3,'24 m/s 组合中，加厚使全法兰峰值由 351.294 降至 329.599 MPa，外缘峰值却由 150.958 升至 160.478 MPa。'+effect+'内侧局部需求的降低不能直接证明整体承载力提高。')
change(25,'尚未解决的问题和下一次讨论安排')
change(26,'七、哪些结论仍需保留条件')
change(27,'额定风与 EQ07 罕遇目标组合下，两构造的全区保存帧峰值都在风时程 126 s 的第 4974 号单元第 8 积分点。加厚后全区峰值降低 6.18%，外缘却从 162.833 升至 172.420 MPa，混凝土侧合弯矩也由 89.046 升至 89.453 MN·m。')
change(28,'按板厚分档，名义屈服强度由 315 降至 295 MPa，降幅为 6.35%。三类工况的全区峰值应力比均略升，组合由 1.1453 升至 1.1473。局部减载未能抵消强度分档的影响。')
change(29,'换用 Q420N 后，原构造与加厚方案在重力平衡时的最大等效塑性应变较同厚度 Q355 分别降低 37.08% 和 45.26%，仍有初始塑性。局部混凝土模型在输入选帧位移前已有拉伸损伤。初态损伤、动力应力超限和计算中止都不足以直接证明地震破坏。')
change(30,'八、目前的困难和处理办法')
ps[31].runs[1].text='未取得同构型高阶外部资料。先分列文献首弯对照和整机内部振型辨识。获得新资料后先核对边界、上部质量和叶片模型。'
ps[32].runs[1].text='7 度罕遇目标下，EQ07 在 0.40 s 处仅达目标的 40.38%。另查 52 组候选记录，8 度设防情景下限制 1 s 均谱不超过目标的 120%，6 s 均谱最多达目标的 71.99%。现阶段限于参数对照。'
ps[33].runs[0].text='测点与连接　'
ps[33].runs[1].text='35 段分布限于加厚方案和设防目标，八环加速度另取额定风下多遇及罕遇目标。法兰与混凝土绑定约束不能反映接触面张开和滑移，我已将结论限定到相应模型。'
change(34,'九、我拟定的进度与交付内容')
for j,(date,task) in enumerate([
    ('12 月 21 日','我将与另一位同学分别核实进展、困难和可参会时间，整理议题及材料。'),
    ('12 月 22 日前后','拟与两位老师讨论 30 分钟，确认后提前发群，会后 24 小时内整理纪要。'),
    ('12 月 27 日前','按意见修订第二、三章，交付振型对照及选波和目标谱偏差表。'),
    ('1 月 3 日前','复核第四、五章的时窗、测点、峰时和应力比，交付原改构造对照表。'),
    ('1 月 7 日前','核对逐节说明、摘要、结论和汇报稿，拟于 1 月 8 日前后集中汇报。')],1):
    for k,value in enumerate((date,task)):fill(doc.tables[2].cell(j,k).paragraphs[0],value)
change(35,'十、下次讨论想请两位老师指导的三个问题')
change(36,'拟各用 10 分钟讨论。第一，首弯对照与高阶内部辨识还缺哪些证据？第二，地震情景是否需要增加记录？第三，应怎样界定加厚后内侧减载、外缘增载及应力比变化的意义？')
change(37,'以上为 2026 年 12 月至 2027 年 1 月的建议安排。会期、同学进度和群内送达均待确认。')
# Appendix. Keep provisional speaker labels. Preserve each source interval, even the overlaps.
ledger={r['编号']:r for r in table(root/'acceptance/ITEMS.csv')}
assert len(ledger)==46
def emit(i,s):
    body=doc._element.body
    x=cp(ps[i]._p);body.sectPr.addprevious(x)
    p=Paragraph(x,doc._body);fill(p,s);return p
pages=[
('附表一　研究取舍、建模与验证',
 '编号及发言人沿用 12 月原转录。1 和 2 暂按两位老师、3 按学生辨识。下列为我的理解及答复，重叠发言保留原时间范围。开场及学生原设想单列。',[
 ('01','整理文字','标题和提要只作索引，未作为导师原话。'),
 ('02','开场片段不清','不从零散语句推定新的研究任务。'),
 ('03','会务安排','先报告进度和问题，拟讨论事项见第十部分。'),
 ('04–09','学生原报告、疑问及不清插话','旧提纲及工况留作对照。对叶片定姿影响的推测不作因果结论。原拟选题按后续意见调整。'),
 ('10','明确要求\n突出钢混结合部','第 1.3、5.1 节由沿高需求转到 112 m 交界处，追踪两侧截面和法兰受力。'),
 ('11','明确要求\n三类荷载与超限','第 5.2 至 5.4 节逐类比较同一构造的应力。用名义强度筛查，超限不直接等同于屈服。'),
 ('12','条件建议\n局部细化','保留整塔与局部静力模型。第 5.5 节区分预压初态与选帧加载，局部结果不作整塔动力结论。'),
 ('13','建议\n讨论破坏形式','第 5.5 节列出内伸板受弯、局部压剪、接缝张开等风险，分别说明证据和约束。'),
 ('14','建议及不清片段\n风轮运动限制','第 2.4、3.4 节分列机组气动计算与整塔预定荷载，未用固定叶片姿态解释所有差异。'),
 ('15','要求及确认\n模型竖直展示','将用第二章模型和原生振型图展示竖向轴与接缝。现场演示待下次讨论。'),
 ('16','追问与回答\n参考模型出处','第 2.5.2 节复查何泽瑜论文，两张表的列分别代表不同模型，不能按阶次读数。'),
 ('17','精度质询\n频率显示位数','近频模态显示四位小数，计算保留原始数值。显示位数不代表测量精度。'),
 ('18','明确要求\n仿真还是实测','何文 0.1361 Hz 来自数值自由衰减。另一机组的现场模态仅用于说明辨识方法。'),
 ('19','建议及应答\n前四阶逐项核查','表 2-9、表 2-10 分列频率、振型和部件。两主向首弯可比较，后两阶为叶片主导。')]),
('附表二　风与地震荷载组合及沿高响应',
 '表中区分导师举例、学生提问与本文实际选择。地震水准、抽样权重和实际输入分别交代。下列编号与附表一相接。',[
 ('20','要求及插话\n6、7、8 度对照','表 4-12 固定设防地震水准比较三种烈度。用同一条记录调幅，保留波形。'),
 ('21','学生观察与要求\n提高地震输入','第 4.6、5.4 节比较参考点、交界环和法兰，查找薄弱部位。不能由应力峰值判定倒塌。'),
 ('22','复述与确认\n至少三个层次','额定风下，加厚方案有 7 度多遇、设防及罕遇组合动力步，原构造有多遇和罕遇组合步。'),
 ('23','要求及确认\n提高风速','第 4.6.9 节的五档组合中，位移、绝对加速度最大值分别在 %s、%s m/s。'%(highest('U_m'),highest('Aa_m_s2'))),
 ('24','明确要求\n查规范和寿命','第 3.6 节分别说明重现期、20 年内超越概率、情景选样和设计组合。'),
 ('25','举例及不清片段\n5 年和 10 年一遇','图 3-8 用百米高度逐时资料估计返回水平。高度和时距不能直接替代设计基准。'),
 ('26','学生提问与确认\n概率权重的用途','表 3-24 用 18 类情景安排抽样。同步输入保留幅值和相位，不用概率乘载荷。'),
 ('27','要求及回应\n统一组合用语','正文与汇报采用“风与地震荷载组合”，按实际方法区分同步输入和线性分离。'),
 ('28','建议及回应\n交代研究不足','第 1.3 至 1.4 节从高塔沿高响应引出结合部研究，图 1-4 说明章节关系。'),
 ('29','建议及应答\n章节顺序','第二至五章按模型、荷载、整塔三类响应和结合部改进展开。第六章归纳局限。'),
 ('30','明确取舍\n删去疲劳分析','正文已移除该项。第五章围绕钢混结合部传力、薄弱位置和加厚前后比较。'),
 ('31','强调与应答\n突出沿高变化','图 4-16 比较 35 段与 31 个截面，图 4-19 比较 8 个塔环的加速度。各图地震水准不同。'),
 ('32','意见及不清片段\n配筋和连接','第二章分列分段、配筋、预应力、质量和连接假设。实物配筋与参考模型仍须区分。'),
 ('33','要求及不清片段\n当地资料与依据','第 3.2、3.5、3.6 节区别区域风资料、假定场地和规范依据，未作工程签认。')]),
('附表三　结合部改进与后续讨论',
 '原转录到 52 分 44 秒。会后补充的协调要求另列在表后。具体日期为本人建议，尚待两位老师确认。',[
 ('34','会务','重新连接与确认参会，不据此推定研究意见。'),
 ('35','条件建议\n地区代表性','第 3.2、3.5 节说明区域资料范围，具体机位的地震和勘察参数尚缺。'),
 ('36','讨论及不清片段\n结合部受力位置','第 5.4.6 节在相同帧比较两侧截面与法兰。弯矩峰时与应力峰时可能不同。'),
 ('37','改进建议\n材料作为举例','第 5.4 节根据内侧受弯选择内环加厚。换材只作初始平衡对照，未作动力验证。'),
 ('38','明确要求\n改进后三类复核','表 5-13 列单风、单震与组合的原改配对。另用五档风检查应力转移和厚度分档。'),
 ('39','背景片段不清','不由口述片段推定具体工程参数，研究对象和边界见第 2.2、6.2 节。'),
 ('40','明确要求\n详细展示模型','拟按整体、配筋及连接、预压与边界、原生振型的顺序演示，现场展示待完成。'),
 ('41','明确要求\n按章整理结果','已按建模、荷载、整体、结合部整理证据。第 4.7、5.6、6.1 节列结果与适用范围。'),
 ('42','要求及回应\n逐条书面回复','本回复第一至十部分说明问题、数据、困难和安排，附表按时标列出双方意见与处理。'),
 ('43','会务要求\n向讨论群交付','准备论文、汇报稿和本回复。群内送达仍待确认。'),
 ('44','会务建议\n定期商定讨论','第九、十部分列出建议日期、议题和时间分配，未将拟定日期写成确认会期。'),
 ('45','明确要求及回应\n逐章逐节说明','按章、节核查研究问题、方法和结果。第 4.6、5.4 节增补同窗比较，表中标明输入与求解方法。'),
 ('46','会议收尾','保留终止时标，未从不清语句增加任务。')])]
covered=[]
for title,intro,rows in pages:
    emit(14,title)
    emit(3,intro)
    matrix=[['编号与原时标','发言人及意见','我的理解、处理和仍需核实的内容']]
    for no,topic,answer in rows:
        bounds=no.split('–')
        seq=list(range(int(bounds[0]),int(bounds[-1])+1))
        covered+=seq
        records=[ledger['A%02d'%j] for j in seq]
        time=records[0]['原区间时标']
        if len(seq)>1:time=time.split('–')[0]+'–'+records[-1]['原区间时标'].split('–')[-1]
        speakers='、'.join(dict.fromkeys(q for r in records for q in r['说话人编号'].split('、')))
        matrix.append(['A'+no+'\n'+time,speakers+'　'+topic,answer])
    base=cp(doc.tables[0]._tbl)
    grid=base.find(qn('w:tblGrid'))
    for e in list(grid)[3:]:grid.remove(e)
    widths=[88,112,259]
    for e,b in zip(list(grid),widths):e.set(qn('w:w'),str(b*20))
    rows0=base.findall(qn('w:tr'))
    for row in rows0:base.remove(row)
    for i,row in enumerate(matrix):
        line=cp(rows0[0 if i==0 else (1 if i%2 else 2)])
        for c in line.findall(qn('w:tc'))[3:]:line.remove(c)
        base.append(line)
    doc._element.body.sectPr.addprevious(base)
    t=Table(base,doc._body)
    for i,row in enumerate(matrix):
        for j,(c,value) in enumerate(zip(t.rows[i].cells,row)):
            c.width=Pt(widths[j])
            p=c.paragraphs[0];fill(p,value)
            p.alignment=WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing=Pt(14.5)
            p.runs[0].font.size=Pt(10 if j else 9.5)
assert covered==list(range(1,47))
emit(2,'会后补充要求及我的安排')
emit(3,'我将汇总本人和另一位同学的工作进度、计划完成时间及困难。另一位同学的情况由其本人确认。会前报告议题和建议会期，会后将讨论结论、分工与期限写入纪要。')
r=doc.sections[0].footer.paragraphs[0].runs[0]
r.text=r.text.replace('20 日','21 日').replace('R52-09','R52-13')
doc.core_properties.title='混合塔筒论文修改进展与导师意见回复'
doc.core_properties.author=''
doc.core_properties.last_modified_by=''
assert len(doc.tables)==6
assert doc.tables[0].cell(3,1).text=='360.774' and doc.tables[0].cell(3,2).text=='338.463'
assert doc.tables[1].cell(2,0).text=='11.4' and doc.tables[2].cell(1,0).text=='12 月 21 日'
content=''.join(q.text for q in doc.paragraphs)+''.join(c.text for tab in doc.tables for row in tab.rows for c in row.cells)
assert all(k not in content for k in ('303 对','0.417%','5.67%','1.0904','343.466','320.318','35.29%','5.39%','2.29%','风震'))
doc.save(out/'Advisor-Reply.docx')
print('Advisor reply, ledger entries',len(covered))
