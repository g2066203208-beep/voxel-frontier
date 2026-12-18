# coding: utf-8
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from pathlib import Path as P
import json
out=P('deliver');out.mkdir(exist_ok=True);d=Document();s=d.sections[0];s.page_width=Cm(21);s.page_height=Cm(29.7);s.left_margin=s.right_margin=Cm(2.25);s.top_margin=s.bottom_margin=Cm(2.15)
for name,sz in [('Normal',11),('Title',20),('Heading 1',17),('Heading 2',13)]:
 st=d.styles[name];st.font.name='Times New Roman';st.font.size=Pt(sz);st.font.color.rgb=RGBColor.from_string('000000' if name in ('Normal','Title') else '17475A');st._element.rPr.rFonts.set(qn('w:eastAsia'),'宋体' if name=='Normal' else '微软雅黑');st.paragraph_format.line_spacing=1.3;st.paragraph_format.space_after=Pt(6)
 for b in st.element.xpath('w:pPr/w:pBdr'):b.getparent().remove(b)
s.header.paragraphs[0].text='武汉理工大学     /     混合塔筒风震响应研究                                            2026 年 12 月'
f=s.footer.paragraphs[0];f.alignment=2;f.add_run('研究阶段汇报      ');x=OxmlElement('w:fldSimple');x.set(qn('w:instr'),'PAGE');f._p.append(x)
def p(t):d.add_paragraph(t)
def h(t):d.add_heading(t,level=2)
def page(t):d.add_page_break();d.add_heading(t,level=1)
def table(rows):
 t=d.add_table(rows=0,cols=len(rows[0]));t.style='Table Grid'
 for i,r in enumerate(rows):
  for c,v in zip(t.add_row().cells,r):
   a=c.paragraphs[0];a.alignment=1;a.paragraph_format.space_before=Pt(4);a.paragraph_format.space_after=Pt(4);z=a.add_run(str(v));z.font.size=Pt(10);z.bold=i==0
   if i==0:b=OxmlElement('w:shd');b.set(qn('w:fill'),'DFEBEF');c._tc.get_or_add_tcPr().append(b)
def img(k,cap,w=12):
 a=d.add_paragraph();a.alignment=1;a.add_run().add_picture('plates/'+k+'_flange.png',width=Cm(w));a=d.add_paragraph(cap);a.alignment=1
p0=d.add_paragraph('10 MW混合塔筒风震响应与法兰改进研究','Title')
p('研究对象为158 m预应力混凝土与钢混合塔筒。局部加厚使法兰应力峰值向锚固圈转移，降低了整体峰值，却增加了外缘需求。考虑毛坯厚度对应的屈服强度，组合下的应力与屈服强度之比仍约为1.09。')
h('三类作用下的法兰应力对照')
table([['作用','时窗 / s','原构造 / MPa','IR120 / MPa','降幅'],['正常湍流风','0～110','342.044','318.613','6.85%'],['EQ04','0～79.995','318.469','293.891','7.72%'],['风与EQ04','0～110','343.466','320.318','6.74%']]);p('风震组合于30 s起震。每组原构造与改进构造分别建立平衡态。应力按同一积分点六个分量叠加后取等效值，各列为各自保存帧峰值。')
img('C','图1　IR120风震组合57 s法兰重建等效应力（Pa）',11.2)
p('原生云图按未变形构形显示，节点平均阈值为75%。表中数值直接取自积分点。圆环内侧的离散热点对应筋束锚固位置。')
page('较强地震动下的控制响应')
p('在252项风震组合和42项纯震降阶结果中，位移与加速度由不同记录控制。选取K4研究谱下的EQ03和EQ05，采用原构造整塔模型输入双向基底加速度，保留各自完整地震记录。')
table([['指标','EQ03','EQ05'],['时长 / s','189.315','84.995'],['参考点相对位移 / m','1.2210','0.4341'],['参考点绝对加速度 / (m/s²)','1.6184','2.1173'],['基底水平剪力 / MN','2.692','3.796'],['倾覆弯矩 / (MN·m)','208.802','133.782'],['法兰峰值 / MPa','338.184','323.775']]);p('参考点高程160 m。水平分量按同一时刻合成。两条记录的法兰控制时刻分别为72 s与20 s，EQ03控制锚固圈，EQ05控制内侧承压带。')
img('K03','图2　EQ03作用72 s的法兰重建等效应力（Pa）',10.5)
p('地震动调幅针对研究谱。场地类别、设计分组、地震水准和长周期目标谱仍需与具体场址对应，现有结果不能作为7度或8度设计验算。')
page('运行风速与塔筒需求')
p('高风速算例选取22 m/s正常湍流运行样本。根据叶轮气动节点的空间位置和外力计算合力与合力矩，将力矩从塔底移至160 m参考点。塔身36段分上下环加载。逐时回算12 001个采样点，最大力矩差为2.98×10⁻⁸ N·m。')
table([['原构造前110 s','11.4 m/s','22 m/s'],['参考点位移 / m','1.9757','1.5343'],['参考点加速度 / (m/s²)','0.6883','0.8906'],['剪力 / MN','2.678','1.926'],['弯矩 / (MN·m)','301.485','211.748'],['法兰峰值 / MPa','342.044','337.580']]);p('高风速样本的位移、剪力和弯矩较小，加速度较大。两次加载的风场相位和来源不同，只能比较给定运行样本。固定姿态RNA模型无法反映叶片随动应力和气动反馈。')
img('H22','图3　22 m/s运行风作用77 s的法兰重建等效应力（Pa）',10.7)
p('参考点和基底时程采样间隔为0.005 s。塔底弯矩关于基面中心，计入144个塔底节点与36个筋束支承节点反力的力臂。')
page('导师意见逐项回复')
for title,para in [('第一章　工程对象与研究重点','将DTU 10 MW参考机组、158 m参考塔筒和嘉鱼区域风场分别说明。围绕过渡连接区的局部受力展开第五章，疲劳只作为补充。'),('第二章　频率精度与振型','前四阶频率按0.1540、0.1546、0.5269、0.5723 Hz展示，保留原始数据。前两阶为整体弯曲，第三、四阶主要由叶片位移控制，缺少独立同构型实测振型。此处详细模型与法兰筛查模型分别报告。'),('第三章　重现期和组合依据','21年样本的100 m逐小时风速5年和10年返回水平为15.77、16.39 m/s。以50年超越概率换算的20年多遇、设防、罕遇超越概率约32.96%、4.13%、0.80%。风速分箱权重用于情景选择，不能直接缩放荷载。'),('第四章　较强地震和高风速','两项完整研究谱地震与高风速共同窗口已完成。位移、加速度和基底内力分别识别控制记录。场址规范验算及多随机种子统计仍需独立证据。'),('第五章　材料与薄弱点','120 mm方案约增重1.231 t。按整体厚板加工假设，屈服强度由315 MPa调整为295 MPa。单风和组合的外缘峰值均增加约9.2 MPa，需复核锚固圈与过渡区。'),('第六章　损伤判据与结论范围','当前模态分析采用弹性混凝土及绑定接缝，不能给出动力损伤和滑移。独立混凝土损伤塑性模型在预压阶段未完成平衡，未将中间帧解释为地震破坏。')]:h(title);p(para)
p('讨论重点为场址参数依据、预压传力构造及厚板供货条件。后续按上述三项核实结果确定非线性验证范围。')
d.save(out/'Advisor.docx')
