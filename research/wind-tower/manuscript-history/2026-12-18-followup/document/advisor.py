from docx import Document
from docx.shared import Cm,Pt
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from pathlib import Path as P
import json,sys
o=P('publish');m=json.loads((o/'manuscript-advisor-v31.json').read_text('utf8'))
b={v['id']:v for c in m['chapters'] for v in c['blocks']}
src=P(sys.argv[1] if len(sys.argv)>1 else '../repo/research/wind-tower/manuscript-history/2026-12-18-native-i9/deliver/Advisor.docx')
d=Document(src)
d.sections[0].header.paragraphs[0].runs[0].text='武汉理工大学　　 混合塔筒风震响应研究　　　　　　　　　研究稿  V31-R52-04'
def edit(i,t):d.paragraphs[i].runs[0].text=t
edit(1,'158 m混合塔筒的法兰内环由100 mm加厚至120 mm，热点转移至锚固圈。考虑毛坯厚度后，单风和组合的名义应力比仅降低0.535%和0.417%，局部应力重分布对塔顶位移峰值的影响很小。')
edit(6,'云图为未变形构形，节点平均阈值75%。表中峰值来自积分点。IR120的单风及组合各有104个保存帧超过295 MPa，各工况共111帧，不能据此推算连续超限时长。')
edit(13,'K4为研究谱倍率。另按代表场地的烈度和地震水准分别设置输入，结果见第8页。两组研究采用不同目标谱，均未核实嘉鱼实际场址。')
edit(17,'22 m/s样本的160 m参考点水平位移峰值低22.34%，绝对加速度峰值高29.38%。荷载来源、映射及时序不同，不能单独归因于风速。固定姿态模型未计入气动反馈。')
edit(22,'各章研究结果与适用范围')
edit(30,'两项整塔研究谱地震与高风速共同窗口均已有结果。代表场地6、7、8度设防水准下，单条首阶匹配记录与极端湍流组合位移依次为1.8267、1.8565和2.0483 m。')
edit(32,'IR120含筋束增重1.231 t。换用Q420N使原构造与IR120的初始塑性应变峰值分别降低37.08%和45.26%，两者均未消除锚固带塑性。')
edit(34,'第30道接缝在所选两个末态均无正开口，局部混凝土在预压步已有损伤。将非线性区域嵌入整塔的计算未完成预压平衡，不能据此判定地震破坏。')
edit(35,'正文见同版研究稿第2至6章。厚板供货、实际锚固传力、全频带地震输入及动力塑性仍需核实。')
edit(42,'两条路径在预压步末态的最大拉伸损伤均为0.74892348，重力末态未增加。每例4条负特征值警告均在预压步。两帧的准静力对照不足以推断全时程接缝开闭或地震损伤。')
for i in [4,11,18,40]:
 pass
for shape in d.inline_shapes:
 if shape.width>Cm(10.1):
  shape.height=round(shape.height*Cm(10.1)/shape.width);shape.width=Cm(10.1)
def page(t):
 p=d.add_heading(t,level=1);p.paragraph_format.page_break_before=True
def p(t):d.add_paragraph(t)
def h(t):d.add_heading(t,level=2)
def tab(k):
 rows=b['r52-'+k+'-tab']['rows']
 t=d.add_table(rows=0,cols=len(rows[0]));t.style='Table Grid'
 for i,r in enumerate(rows):
  for c,v in zip(t.add_row().cells,r):
   a=c.paragraphs[0];a.alignment=1;a.paragraph_format.space_before=Pt(3);a.paragraph_format.space_after=Pt(3);a.paragraph_format.line_spacing=1.12;z=a.add_run(str(v));z.font.size=Pt(9 if len(r)>5 else 10);z.bold=i==0
   if i==0:q=OxmlElement('w:shd');q.set(qn('w:fill'),'DFEBEF');c._tc.get_or_add_tcPr().append(q)
def fig(k,cap):
 a=d.add_paragraph();a.alignment=1;a.add_run().add_picture('rendered/r52-'+k+'.png',width=Cm(13.3))
 a=d.add_paragraph(cap);a.alignment=1
page('Q420N换材后的锚固圈塑性')
p('单风和组合的名义应力比分别由1.0859和1.0904降至1.0800和1.0858。以Q355为基准，按GB/T 1591—2018表9选用正火或正火轧制Q420N作对照。')
tab('qstate')
p('两种几何方案分别以理想弹塑性法兰、弹性混凝土和30道绑定接缝建立预压及重力平衡。两案峰值均在预压步产生于4849号单元第7积分点，重力末仍保留。锚固带有288个积分点的等效塑性应变超过10⁻⁸，每束8个。')
fig('anchor','图5　原钢级风震组合57 s的热点与第4束锚固节点')
p('组合控制点由6114号单元第5积分点转至4992号单元第8积分点。图中8376号节点为该单元的锚固方程节点，与控制积分点位置不同。')
p('固定原需求时，100和120 mm毛坯的Q420N组合应力比分别为0.9541和0.9421。若100 mm成品采用超过100 mm且不超过150 mm的毛坯，前者升至1.0102。实际供货、韧性、厚度方向性能和接头仍需核实。')
page('预压损伤对约束和网格的敏感性')
h('端面均值相同，反力仍有差异')
p(b['r52-boundary']['text'].split('表5-15')[0]);tab('boundary');p(b['r52-interpret']['text'])
h('下移切面后热点仍在上端')
p(b['r52-cut']['text'])
h('整塔内的局部非线性诊断')
p(b['r52-embedded']['text'])
page('代表场地的烈度与地震水准')
p('按GB 55002—2021表4.2.2及GB/T 50011—2010（2024年版）第5.1.4、5.1.5条，假定Ⅱ类场地、第一组，5%阻尼。多遇、设防、罕遇的特征周期为0.35、0.35、0.40 s。下表给出水平地震影响系数最大值。')
tab('site')
p('BF8首阶周期为6.2271 s。取6 s后等位移延拓，按首阶谱值调整EQ07，与11.4 m/s极端湍流组合。保持1%结构阻尼，30 s起震，在30～278.995 s比较三档设防地震。特征周期处只达目标的36.47%。')
tab('levels')
fig('spectrum','图6　7度罕遇情景的长周期目标及组合时程')
p('7度罕遇情景下，按等位移和等速度延拓，组合位移分别为2.1349和2.1667 m，绝对加速度分别为2.1997和2.2720 m/s²。单周期匹配仍有宽频偏差，不能据此判定场址设计要求已满足。')
d.core_properties.title='混合塔筒风震响应与法兰改进研究';d.core_properties.subject='V31-R52-04 研究稿';d.save(o/'Advisor.docx')
