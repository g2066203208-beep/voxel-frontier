# -*- coding: utf-8 -*-
"""Generate the meeting handout. Run from the 2027-01-01-record-validation folder."""
import sys,json,csv,math,os
from pathlib import Path as P
from docx import Document
from docx.shared import Mm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH as A, WD_TAB_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from datetime import datetime
folder=P('Sanya')
root=P('../2026-12-31-hybrid-tower-v33')
if not root.exists():root=P('../V33_1')
chs=json.loads((root/'source/manuscript.json').read_text(encoding='utf-8-sig'))['chapters']
out=folder/'release'/(sys.argv[1]+'.docx')
doc=Document()
sec=doc.sections[0]
sec.page_width=Mm(210);sec.page_height=Mm(297)
sec.left_margin=Mm(21);sec.right_margin=Mm(21)
sec.top_margin=Mm(22.5);sec.bottom_margin=Mm(20.5);sec.header_distance=Mm(11);sec.footer_distance=Mm(10.5)
navy='133958';sea='076660';gray='475E70';ink='182C3A';white='FFFFFF';rule='ABC3CC'
def tag(key,**kv):
    e=OxmlElement('w:'+key)
    for k,v in kv.items():e.set(qn('w:'+k),str(v))
    return e
def font(r,s=11,b=False,c=ink,face='宋体',w='Times New Roman'):
    r.font.name=w;r.font.size=Pt(s);r.bold=b;r.font.color.rgb=RGBColor.from_string(c)
    pr=r._element.get_or_add_rPr()
    rfonts=pr.find(qn('w:rFonts'));rfonts.set(qn('w:eastAsia'),face)
    for k in ('theme','eastAsiaTheme','asciiTheme','hAnsiTheme'):
        rfonts.attrib.pop(qn('w:'+k),None)
    return r
def setp(p,bef=0,aft=0,lead=18,al=A.LEFT,keep=False):
    f=p.paragraph_format;f.space_before=Pt(bef);f.space_after=Pt(aft)
    f.line_spacing=Pt(lead);f.widow_control=True;f.keep_with_next=keep
    p.alignment=al
    pr=p._p.get_or_add_pPr()
    for k in ['autoSpaceDE','autoSpaceDN','snapToGrid']:pr.append(tag(k,val=0))
    return p
def run(p,t,s=11,b=False,c=ink,face='宋体',w='Times New Roman'):
    return font(p.add_run(t),s,b,c,face,w)
def word(t,s=11.5,b=False,c=ink,face='宋体',bef=0,aft=5,lead=19.5,sty=None,keep=False):
    p=setp(doc.add_paragraph(style=sty),bef,aft,lead,keep=keep)
    run(p,t,s,b,c,face)
    return p
def cjk(s):return word(s,11.5,False,ink,'宋体',2,6,19.5)
def hd(s):return word(s,13,True,sea,'微软雅黑',9,4,22,'Heading 2',True)
def page(s,idx=True,sz=18):
    p=word(s,sz,True,navy,'微软雅黑',0,9,sz+11,'Heading 1',True)
    if idx:p.paragraph_format.page_break_before=True
def note(s):return word(s,9.5,False,gray,'宋体',6,1,14)
def lead(s):return word(s,12,True,navy,'微软雅黑',4,5,20.5)
def bar(p,place):
    br=tag('pBdr');br.append(tag(place,val='single',sz='6',space='5',color=rule));p._p.get_or_add_pPr().append(br)
def folio(p,t,end,place):
    p.style='Normal';setp(p,lead=15);p.paragraph_format.tab_stops.add_tab_stop(Mm(167.8),WD_TAB_ALIGNMENT.RIGHT)
    run(p,t,9.5,True,navy,'微软雅黑','Arial')
    run(p,'\t'+end,9.5,False,gray,'微软雅黑','Arial')
    bar(p,place)
folio(sec.header.paragraphs[0],'武汉理工大学　土木工程','硕士学位论文讨论　　2027 年 1 月 3 日','bottom')
fp=sec.footer.paragraphs[0]
folio(fp,'钢与混凝土混合塔筒　　梁羽','三亚　　　','top')
f=tag('fldSimple',instr='PAGE');fp._p.append(f)
def table(rows,widths,s=10.5,h=16.7,margin=57,center=(),tone=(),head=True):
    assert sum(widths)==168 and all(len(r)==len(widths)for r in rows)
    t=doc.add_table(rows=0,cols=len(widths));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
    for col,w in zip(t.columns,widths):col.width=Mm(w)
    pr=t._tbl.tblPr;m=tag('tblCellMar')
    for k,v in [('top',margin),('bottom',margin),('left',94),('right',94)]:m.append(tag(k,w=v,type='dxa'))
    pr.append(m)
    tb=tag('tblBorders')
    for k in ('top','bottom','insideH'):tb.append(tag(k,val='single',sz=5 if k!='insideH' else 3,color=rule if k!='insideH' else 'D2DFE2'))
    pr.append(tb)
    for i,row in enumerate(rows):
        rr=t.add_row();rp=rr._tr.get_or_add_trPr();rp.append(tag('cantSplit'))
        title=head and i==0
        if title:rp.append(tag('tblHeader'))
        for j,(val,cell,w)in enumerate(zip(row,rr.cells,widths)):
            cell.width=Mm(w);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if title or i%2==0:cell._tc.get_or_add_tcPr().append(tag('shd',fill=navy if title else 'F1F6F7'))
            p=setp(cell.paragraphs[0],lead=h,al=A.CENTER if j in center else A.LEFT)
            if title:p.paragraph_format.keep_with_next=True
            leadcol=j==0 and j not in center
            run(p,str(val),s if not title else min(s,10.5),title or leadcol or (i,j) in tone,white if title else sea if (i,j) in tone else navy if leadcol else ink,'微软雅黑' if title or leadcol else '宋体')
    return t
def art(path,mm,txt):
    pp=setp(doc.add_paragraph(),3,0,18,A.CENTER,True);pp.paragraph_format.line_spacing=1.0
    sh=pp.add_run().add_picture(str(path),width=Mm(mm));sh._inline.docPr.set('descr',txt)
    p=word(txt,9.5,False,gray,'宋体',3,3,14);p.alignment=A.CENTER
def pair(a,b,ac,bc):
    t=doc.add_table(rows=1,cols=2);t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
    for c,m,img,txt in zip(t.rows[0].cells,(84,84),(a,b),(ac,bc)):
        c.width=Mm(m);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p=setp(c.paragraphs[0],3,0,18,A.CENTER);p.paragraph_format.line_spacing=1.
        sh=p.add_run().add_picture(str(img),width=Mm(79));sh._inline.docPr.set('descr',txt)
        run(setp(c.add_paragraph(),3,2,14,A.CENTER),txt,9.4,False,gray)
doc.core_properties.author='梁羽'
doc.core_properties.title='风与地震荷载作用下钢—混凝土混合塔筒动力响应及结构性能研究'
doc.core_properties.subject='硕士学位论文框架、技术路线与研究方法'
doc.core_properties.comments=''
doc.core_properties.keywords='钢混塔筒，风荷载，地震作用，振型，钢混过渡段'
doc.core_properties.last_modified_by='梁羽'


page('风与地震荷载作用下钢—混凝土混合塔筒\n动力响应及结构性能研究',False,19)
word('论文框架、技术路线与研究方法　　梁羽　　土木工程',11,True,sea,'微软雅黑',0,8,18)
cjk('研究对象为一座 10 MW 级、塔高 158 m 的混合塔筒。混凝土塔筒高 112 m，其上为 100 mm 厚的过渡法兰和四节钢塔筒。论文围绕两个问题展开。')
hd('一　塔顶位移最大时，钢混结合部的受力也最大吗？')
cjk('在八度罕遇地震第 2 对记录下，过渡段弯矩在 64.040 s 达峰。塔顶到 66.890 s 才达到最大位移，此时弯矩已从 65.911 降至 50.652 MN·m。前两阶侧弯主导塔顶位移，其他振型对过渡段局部弯曲的贡献更大。第四章从沿高响应追到这一时间差。')
hd('二　加厚一侧塔壁，相邻构件也会减小应力吗？')
cjk('混凝土顶节中部加厚 10 mm 后，八度三种水准共 21 组单震的混凝土主拉应力峰值均降低。法兰外区峰值却有 7 组升高，其中一组的控制点换到了圆周对面。第五章分别检查同一位置的应力变化和整个区域的最大值。')
hd('现稿六章及本次讨论的重点')
tasks=[
'梳理混塔动力响应、结合部受力与局部改进研究，明确本文的两个问题。',
'说明真实构造与简化，核对预应力、重力平衡、一阶频率和振型截断的影响。',
'给出风况、双水平地震动和起震时间，分开说明概率、设计系数与时程。',
'比较三类荷载下的沿高响应，解释塔顶位移与结合部弯矩为何错峰。',
'定位钢塔底节、法兰和混凝土顶节高应力区，比较改动前后的局部传力。',
'逐项列出规律、适用条件及尚需真实构造或试验验证的判断。']
table([['章名','本章内容']]+[[chs[i]['title'],tasks[i-1]] for i in range(1,7)],[70,98],10.5,15.7,53)
note('会上拟确定题名、第四章与第五章的分工、两项成果的表述及附录范围。末三页列出论文工作室 12 月 31 日研究稿的原目录。')
page('上次讨论的问题与逐项答复')
cjk('12 月 29 日讨论时，老师追问了上次第 23 页最大应力的位置，要求从受力规律说明改动的原因。下表按录音顺序列出与本论文有关的意见和处理结果。')
table([['录音时间','讨论内容','已完成的复核或拟作的调整'],
['12:54—13:43\n15:09—15:20','模型怎样验证','分开对照整机有限元与等效梁的一阶频率。前四阶振型取自本模型，逐阶说明塔身和叶片运动。'],
['13:45—14:11\n14:53—15:30','说明规律和原因','由振型贡献解释整塔与局部错峰。逐点比较预压与动力应力，说明法兰外区峰值的变化。'],
['14:13—14:53','第 23 页哪里\n应力最大','两构造均在内区。六份原始结果库复查后，内区峰值下降 6.21%，外区上升 6.19%。该页采用早期记录，不与新选波合并。'],
['15:37—18:11\n28:14—28:37','题名和框架','沿用研究稿题名与六章结构。第四章从整塔定位受力时段，第五章讨论过渡段的构造改进。'],
['18:25—20:12','50 与 56 m/s\n各是什么风','前者为 50 年一遇湍流极端风的参考值，后者为 1 年一遇稳态极端风速。取值见下页。'],
['20:22—22:57','原型和荷载来源','采用公开机组原型、区域风速样本和选定地震动。按实际参数列明来源与用途。'],
['23:01—24:30','从基础往上看','沿塔高分别取位移、绝对加速度和弯矩峰值。八度 21 组单震中有 15 组最大加速度出现在 123.5 m。'],
['24:31—25:20','薄弱位置和\n可能破坏形式','钢件查屈服需求，混凝土查局部受拉和承压。另用接触模型检查水平缝与承托面的分离。'],
['25:23—26:53','改哪里、改多少','按圆环截面抗弯能力选取改动部位，固定输入对照钢壁、混凝土壁和两侧共同加厚。'],
['26:55—29:07','两项研究成果','用同一组时程检验整体位移和局部受力的对应关系。用同一法兰网格辨认应力重分配与峰位转移。'],
['29:46—31:08\n及会议结束前','回复、困难与进度','按章节列出计算结果、需补的外部资料和拟完成时间。第 7、8 页列出会议建议。']],[33,36,99],10.45,16.6,72,center=(0,))
note('时间从 12 月 29 日录音起点计。对自动转写有歧义处只归纳可辨认的意思。12 月早期会议和 26 日补充要求另附 36 项书面回复，含原文时间、段落与论文章节。')
page('从有限元模型到三类荷载时程')
hd('模型初态与一阶频率')
cjk('塔底固结，先张拉 36 束预应力筋，再施加重力。由平衡状态提取振型。原塔整机模型包括柔性叶片，文献的有限元对照采用上部集中质量。OpenFAST 梁模型按侧向静柔度校准，以自由衰减求首阶频率。')
table([['一阶弯曲频率','本文 / Hz','何泽瑜 [1] / Hz','模型用途'],
['Abaqus 有限元','0.149','0.136','整塔及过渡段响应'],
['OpenFAST 等效梁','0.132','0.129','机组与气动荷载计算']],[46,26,38,58],10.5,16,66,center=(1,2))
note('表中均为计算结果。原塔前两阶为两个方向的侧弯，第三、四阶以叶片运动为主。原塔一阶自振周期约 6.70 s，选波需另查该周期附近的谱值。')
hd('风荷载和地震动从哪里来')
table([['机组状态','参考风速 / (m/s)','风模型与取值依据 [2]'],
['运行至切出','9.344、10、11.4、15、\n19.202、24、25','正常湍流和极端湍流。11.4 为额定风速，25 为切出边界。'],
['停驻','40、50','湍流极端风。按Ⅰ类机组取 0.8 × 50 和 50。'],
['停驻','56、70','稳态极端风。取 0.8 × 70 和 1.4 × 50。']],[34,57,77],10.5,15.8,55,center=(1,))
cjk('机舱与风轮合力、合矩共六个分量，连同塔身 144 路风荷载单向传入结构模型。本轮从已有荷载中取 11.4 m/s 正常湍流、25 m/s 极端湍流、50 m/s 停驻湍流极端风。三者机组状态和湍流条件不同，分别作构造对照。')
table([['设防烈度','多遇地震','设防地震','罕遇地震'],['六度','0.180','0.490','1.250'],['七度','0.350','0.981','2.200'],['八度','0.700','1.961','4.000']],[42,42,42,42],10.5,15.7,51,center=(0,1,2,3))
note('表中为标定方向峰值加速度，单位 m/s²。每个水准选 7 对双水平记录，来自共 14 次地震。每对记录按三档烈度调幅，形成 63 组输入。沿两条固定水平轴复核平均反应谱时，9 类有 5 类的最大偏差超过本研究所取 20% 筛选值。')
hd('怎样确定保留的振型数')
cjk('11.4 m/s 风与七度设防第 5 对记录下，30 阶增至 90 阶，机组参考点位移峰值变化 −0.0008%，123.5 m 处绝对加速度峰值变化 +10.29%。据此保留 90 阶，复核各指标。')


page('风、震和风震组合如何比较')
hd('20 年使用期内遇到某级风速的可能性')
cjk('若各年极大风速独立、分布稳定，重现期为 T 年的风速在 20 年中至少被超过一次的概率为 1 − (1 − 1/T)²⁰。取 T 为 5 年和 10 年，概率分别为 98.85% 和 87.84%。它们只描述风速超越情况，求风震同时发生的概率还需两项作用的联合统计资料。')
hd('设计效应和时程相位分别处理')
table([['比较内容','计算方法','结果的使用范围'],
['机组地震工况 [2]','第 11.6 节对规定组合采用 1.0 分项系数，风荷载按机组状态选取。','判断设计工况怎样取值。停驻极端风与地震并置另作参数研究。'],
['高耸结构对照 [3]','按第 3.0.8 条，风效应乘 1.4 × 0.7，水平地震作用效应乘 1.30。','对两个水平弯矩分量分别加权，再合成取峰。完整验算还涉及重力等效应及抗力。'],
['瞬时动力响应','在同一风样 30 s 或 300 s 输入地震，逐时叠加两个方向的动力增量。','保留同一时刻的方向和相位。平衡应力只加一次，再计算等效应力和主应力。']],[37,65,66],10.5,16.2,61)
hd('算例　25 m/s 极端湍流风与七度设防第 7 对记录')
cjk('取混凝土顶节中部加厚 10 mm 的模型，在 30 s 起震。截取地震动持续期内的同一段风。下表比较法兰中面高程 112.05 m 处的水平合弯矩增量。')
table([['取法','时刻 / s','峰值 / (MN·m)'],
['同窗单风','91.870','101.178'],['同窗单震','61.750','92.281'],['逐时合成','95.695','132.551'],['风效应乘 0.98，水平地震效应乘 1.30','95.710','156.149']],[91,32,45],10.4,16.2,55,center=(1,2),tone=[(3,2)])
cjk('单项峰值相加为 193.459 MN·m，比同步峰值大 60.91 MN·m。同步峰值时，风和地震贡献的弯矩模只有 54.774 和 83.369 MN·m，错峰减小 55.32 MN·m。两向量夹角余弦为 0.834，方向差异又减小 5.59 MN·m。')
note('三段风、两种起震时刻、63 组地震输入共组成 378 个窗。该构造有 136 个窗在起震前已出现更大的风弯矩。比较同窗时另保留起震前峰值。完整风与原生同步输入各有核验，组合序列采用线性重建。')
page('成果一　塔顶侧移与过渡段弯曲的峰值为何错开',sz=17)
hd('同一条地震动下的三个控制高程')
cjk('原塔受八度罕遇第 2 对地震动作用。沿塔高检查 72 个环和 146 个实体中间截面，塔顶位移峰值为 0.408 m，最大水平绝对加速度为 11.605 m/s²，出现在 123.5 m，最大截面弯矩增量为 212.876 MN·m，出现在 0.455 m。')
hd('同一时刻，各阶振型对位移和弯矩的贡献')
table([['时刻 / s','响应量','前两阶','第 3 至 90 阶','合计'],
['64.040','塔顶位移 / m','0.222','0.019','0.241'],
['64.040','法兰弯矩 / (MN·m)','3.540','62.371','65.911'],
['66.890','塔顶位移 / m','0.384','0.025','0.408'],
['66.890','法兰弯矩 / (MN·m)','10.305','40.347','50.652']],[26,50,28,36,28],10.35,16.4,60,center=(0,2,3,4),tone=[(2,3),(3,2)])
note('各阶分量向该时刻合响应方向投影，保留正负号。表中为舍入值。两时刻的弯矩均取法兰中面水平合弯矩相对重力平衡状态的增量。')
cjk('塔顶位移取决于该处的振幅，截面弯矩还取决于塔壁在当地的曲率。64.040 s 时，第 3 至 90 阶对当时位移仅贡献 7.77%，对弯矩却贡献 94.63%。随后前两阶弯矩贡献增加 6.765 MN·m，其余各阶合计减小 22.024 MN·m。塔顶继续侧移，过渡段弯矩却下降了 15.259 MN·m。')
cjk('对八度 21 对输入逐一比较，前两阶在位移峰值方向的占比均高于在弯矩峰值方向的占比，两者中位数分别为 99.38% 和 48.38%。')
hd('能否用一个时刻代表四处局部应力')
cjk('用混凝土顶节上下缘两圈外壁节点的竖向位移拟合截面平面，取高程 109.20 m 与 112.00 m 两个截面倾角之差。沿用转角反映弯曲的思路 [4]，把读数与各自全时程峰值逐一比较。')
table([['混凝土侧加厚，378 个组合窗','弯矩低估不超过 1%','四处应力均低估不超过 1%'],
['取塔顶位移最大时刻','24','19'],['取上下缘转角差最大时刻','378','316']],[62,46,60],9.9,15.5,49,center=(1,2),tone=[(2,1),(2,2)])
note('四处指钢塔底节、法兰内区、法兰外区和混凝土顶节。仍有 62 个窗至少一处漏峰超过 1%，因此分别沿各区全时程取峰。1% 是读数误差对照值。重复使用的风样和地震记录不作独立统计样本。')
page('成果二　混凝土减拉后，法兰外区的峰值为何升高',sz=16.7)
hd('先核对上次汇报的第 23 页')
cjk('19.202 m/s 正常湍流风与早期地震记录，取动力步 126.000 s。图中两幅云图按各自色标读取。两种构造在法兰内区的最大等效应力分别为 350.660、328.886 MPa，外区则为 147.893、157.047 MPa。旧方案同时改动了内环、筋端及材料参数。')
pic0=P('../2026-12-31-joint-validation')
if not pic0.exists():pic0=P('..')
pair(pic0/'p23_A100_C19_126_FLANGE_SOLID.png',pic0/'p23_IR120_C19_126_FLANGE_SOLID.png','原构造，内环厚 100 mm','旧改型，内环厚 120 mm')
hd('法兰保持不变，只调整混凝土顶节的内壁')
cjk('将混凝土顶节中部壁厚由 457 mm 增至 467 mm，保持上下缘尺寸和外轮廓不变。八度 21 组单震的混凝土最大主应力均降低，降幅为 0.079 至 0.541 MPa。在原塔外区峰值时刻，外区体积加权平均等效应力均降低。对整圈重新取峰，7 组升高，14 组降低。')
hd('情形一　原控制点应力降低，对侧成为新控制点')
table([['八度设防第 7 对，62.995 s','原塔 / MPa','改后 / MPa','变化 / MPa'],
['原控制点，109.896°','315.630','314.501','−1.129'],['对侧同半径，289.896°','315.151','316.179','+1.027']],[65,34,35,34],10.3,16,53,center=(1,2,3),tone=[(1,1),(2,2)])
cjk('控制点跨到直径对侧，外区峰值增加 0.549 MPa。只比较原控制点会误判加厚效果。')
hd('情形二　控制点未动，平衡与动力偏应力的方向关系改变')
cjk('八度罕遇第 3 对在 54.550 s 的外区峰值由 181.300 增至 181.973 MPa。按等效应力平方展开，再除以改前与改后等效应力之和，平衡项、动力项分别贡献 −0.050 和 −0.040 MPa，交叉项贡献 +0.762 MPa。两项偏应力的夹角变小，叠加后的峰值反而增加。')
note('已有研究讨论了薄弱塔段识别与局部换材 [5]。本次保持法兰几何及网格相同，分别核对同点应力和峰位转移。微小变化需与时间采样及网格的影响一并比较。')


page('本次会议拟定的研究范围与改稿节点')
hd('建议保留现题和六章结构')
cjk('第四章按塔高确定控制截面，检验只取塔顶位移或转角差最大时刻会遗漏哪些局部应力。第五章沿钢塔底节、法兰、混凝土顶节和预应力筋追查传力与峰值位置。建议将逐段搜索算法、逐条记录和全部网格对照表移入附录。')
hd('结构改进怎样选，怎样判断')
cjk('外半径 R、内半径 r 的圆环抗弯截面系数为 π(R⁴ − r⁴)/(4R)。同弯矩下，钢塔底节下缘约 39 mm 增至 40 mm，首层中面名义弯曲应力预计降低 2.18%。混凝土顶节中部增厚 10 mm，顶层中面预计降低 0.53%。实际响应须重算自重、模态与局部约束。')
cjk('保留原塔、钢侧加厚、混凝土侧加厚和两侧同时加厚四种构造。改后各处峰值分别与原塔比较，再检验两项单改能否相加。不同构造的材料参数、预应力输入和法兰网格保持一致。原有换材、法兰改型与接触算例单列。')
hd('会上需要明确的两项资料')
table([['所需资料','对判断的影响及本次处理'],
['场址长周期反应谱','当前输入用于同塔对照。取得设计分组、场地类别与长周期谱后，再判断能否用于机位设计。'],
['承托面与筋端详图','112 m 法兰承托面与 109.20 m 混凝土水平缝是两处界面。预压开距受承托范围和预应力传力位置影响。保留接触算例，分开讨论张开和材料开裂。']],[48,120],10.3,15.6,55)
hd('拟定的会后改稿时间')
table([['时间','阶段交付'],
['1 月 4 日至 7 日','第三、四章。统一风震取值、沿高包络、振型分解与误差表。'],
['1 月 8 日至 14 日','第五章。核对四种构造的响应、实物构造差异及改进取舍。'],
['1 月 15 日至 18 日','第六章、摘要与全文。逐项核对图表、公式、引文和页码。']],[44,124],10.25,15.2,50)
hd('直接依据')
for ref in ['[1] 何泽瑜. 大型混塔式风力机的建模与可靠度分析[D]. 湖南大学, 2024: 25, 表 3-4.',
'[2] GB/T 18451.1—2022　风力发电机组 设计要求. 第 6.3.3.2、11.6 节.',
'[3] GB 50135—2019　高耸结构设计标准. 第 3.0.8 条及表 3.0.8.',
'[4] Pacheco 等. Wind Energy Science, 2020, 5: 983–996. DOI 10.5194/wes-5-983-2020.',
'[5] 邢国华等. 东南大学学报（自然科学版）, 2025, 55(3): 716–725. DOI 10.3969/j.issn.1001-0505.2025.03.011.']:
    word(ref,9.2,False,gray,'宋体',0,1,13)

page('提交讨论的第四章、第五章修改建议',sz=17.5)
cjk('现稿第 4.6 节和第 5.5 节均含六个三级标题，读者容易把选取时刻和减少计算量当成论文的主要贡献。建议把篇幅留给控制部位、传力机制和构造改动的后果。下表供会议讨论，后附原目录。')
hd('第四章　由沿高响应确定过渡段受力时段')
table([['现稿位置','正文建议','对应图表'],
['4.1 至 4.4','保留三类荷载的顺序。以同窗单项值为参照，按响应方向比较风和地震的作用。','沿高位移、绝对加速度、轴力和弯矩包络。同窗弯矩的时刻与方向差。'],
['4.5','将位移、弯矩的峰值时刻和各阶贡献放在一起解释。比较不同记录下规律是否重复。','64.040 s 与 66.890 s 的同刻分解，八度 21 组的有符号振型贡献。'],
['4.6','建议改为“过渡段弯矩与局部应力的峰值时刻”。保留转角差对照和遗漏最大的算例。','按塔顶位移、转角差或截面弯矩选时，与四区独立取峰逐一比较。']],[32,71,65],10.5,16.2,72)
hd('第五章　沿钢塔、法兰、混凝土和筋束追查应力变化')
table([['现稿位置','正文建议','对应图表'],
['5.1 至 5.3','保留预压、内外壁应力和接触复核。先说明原塔为何在该位置出现应力集中。','预压剖面，张拉前后应力，筋束与承托面位置。'],
['5.4','按受力选择厚度与材料，分开比较钢壁、混凝土壁、法兰内环与两侧同改。','同一输入下的峰值变化、增加质量、三类荷载及网格复核。'],
['5.5','建议改为“相邻塔壁改动引起的应力重分配”。先锁定原位置，再核对整圈。','外区均值、原点与对侧的应力，偏应力方向和交叉项。'],
['5.6','保留可能破坏形式。区分弹性应力需求、局部塑性、界面分离和材料开裂。','对照绑定模型、接触模型与材料本构的适用范围。']],[32,71,65],10.5,16.2,70)
hd('拟保留在附录的计算工作')
cjk('附录给出组合比例连续区间的检验、时刻删选、应力估计与校准、时间步及角向抽样误差。正文列出误差会改变判断的算例和原始数据位置。')

def topics(i):
    rows=[['节','现稿三级标题']]
    for block in chs[i]['blocks']:
        if block['kind']=='h2':rows.append([block['text'],[]])
        if block['kind']=='h3':rows[-1][1].append(block['text'])
    return [rows[0]]+[[k,'\n'.join(v)if v else '—']for k,v in rows[1:]]
for j,(a,b) in enumerate([(1,2),(3,4),(5,6)]):
    page('附录　论文工作室现稿目录　'+['第一、二章','第三、四章','第五、六章'][j],True,16.5)
    if j==0:note('沿用 12 月 31 日研究稿，列出 6 章、34 节和 86 个三级标题。表中“—”表示该节未设下一级标题。')
    for i in (a,b):
        hd(chs[i]['title'])
        table(topics(i),[56,112],s=[10.5,9.55,9.95][j],h=[16.8,12.55,14.5][j],margin=[57,23,41][j])
doc.save(out)
print(out,out.stat().st_size,len(doc.tables))
