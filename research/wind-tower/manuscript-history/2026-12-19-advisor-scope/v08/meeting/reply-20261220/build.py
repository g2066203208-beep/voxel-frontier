"""Rebuild using python-docx beside V31-R52-08. Read only the saved paper and CSVs."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, csv, json
from docx import Document
from docx.shared import Pt,Cm,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
root=Path(__file__).resolve().parent
v=root.parents[1]
src=v/'manuscript-advisor-v31.json'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='cfa8a08c13ad154fb6b2f98ecfd06011abfb08ea17a242da072ff51bb1ad837a'
B=[c['blocks'] for c in json.loads(src.read_bytes())['chapters']]
def data(n):
    with (v/n).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
jobs=data('../audit/jobs.csv')
assert [sum(r['procedure']==i and r['result']=='completed' for r in jobs) for i in ['modal_dynamic','local_static','whole_tower_initial']]==[5,6,2]
assert sum(r['result']=='interrupted' for r in jobs)==1
R=B[4][14]['rows'][1:]
assert [sum((r[0]!='—',r[1]!='—')==k for r in R) for k in [(True,False),(False,True),(True,True)]]==[2,7,14]
comb=R[9:]
assert [max(comb,key=lambda r:float(r[k]))[1]for k in [2,3]]==['EQ05','EQ04']
assert round(100*(1-float(max(comb,key=lambda r:float(r[2]))[3])/max(float(r[3]) for r in comb)),2)==9.19
F=B[5][111]['rows'][1:]
assert [x[3]for x in F]==['6.85','7.72','6.74']
Q=data('global/flange.csv')
assert [i['ratio_rise_frames']for i in Q if i['zone']=='anchor' and i['top_n_base_flange']=='111']==['99','99']
assert sum(i['n_positive']=='80'for i in data('global/omit31.csv'))==14
S=data('loads/I8D_bounds.csv')
assert len(S)==52 and round(100*max(float(r['max_ratio_6s'])for r in S),2)==71.99
assert round(float(data('analysis/bounds.csv')[1]['P_minus_C_over_C_pct']),2)==35.29
assert len(data('ADVISOR_REQUIREMENTS_MASTER.csv'))==46
d=Document()
s=d.sections[0]
s.page_width=Cm(21);s.page_height=Cm(29.7)
s.left_margin=s.right_margin=Cm(2.4);s.top_margin=Cm(2.25);s.bottom_margin=Cm(2.1)
s.header_distance=s.footer_distance=Cm(1.15)
ink='202F38';blue='193D53';teal='166964';mist='506674'
for name,sz,cn,colour in [('Normal',12,'宋体',ink),('Title',19,'黑体',blue),('Heading 1',14,'黑体',teal),('Heading 2',12,'黑体',blue)]:
    st=d.styles[name];st.font.name='Times New Roman';st.font.size=Pt(sz);st.font.color.rgb=RGBColor.from_string(colour)
    fonts=st.element.get_or_add_rPr().get_or_add_rFonts()
    for k in list(fonts.attrib):
        if 'theme' in k.lower():del fonts.attrib[k]
    fonts.set(qn('w:eastAsia'),cn)
    for e in st.element.xpath('./w:pPr/w:pBdr'):e.getparent().remove(e)
def tag(el,n,**attrs):
    k=OxmlElement('w:'+n)
    for a,t in attrs.items():k.set(qn('w:'+a),str(t))
    el.append(k);return k
def txt(p,t,size=12,c=ink,b=False,font='宋体'):
    x=p.add_run(t);x.font.name='Times New Roman';x.font.color.rgb=RGBColor.from_string(c);x.bold=b;x.font.size=Pt(size)
    x._r.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'),font)
    return x
def fmt(p,line=19,before=0,after=3):
    f=p.paragraph_format;f.space_before=Pt(before);f.space_after=Pt(after)
    f.line_spacing=Pt(line);f.widow_control=True;f.keep_together=True
    return p
def line(p,side):
    tag(tag(p._p.get_or_add_pPr(),'pBdr'),side,val='single',sz=5,space=5,color='B0C6C7')
p=fmt(s.header.paragraphs[0],15,0,0);p.alignment=1;line(p,'bottom')
txt(p,'硕士学位论文　　钢—混凝土混合式风力机塔筒　　导师意见回复',10,blue)
p=fmt(s.footer.paragraphs[0],15,0,0);p.alignment=1;line(p,'top')
txt(p,'2026 年 12 月 20 日　　　论文审阅稿 V31-R52-08　　　第 ',9.5,mist)
tag(p._p,'fldSimple',instr='PAGE');txt(p,' 页',9.5,mist)
def title(t,new=False):
    p=fmt(d.add_paragraph(style='Title'),29,0,7)
    p.paragraph_format.page_break_before=new
    txt(p,t,19,blue,True,'黑体')
def link(p,label,url):
    a=tag(p._p,'hyperlink');a.set(qn('r:id'),p.part.relate_to(url,RT.HYPERLINK,is_external=True))
    x=txt(p,label,10.5,'365C71');x.underline=True;a.append(x._r)
site='https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/downloads/V31-R52-08/'
def h(t,ref='',n=None):
    p=fmt(d.add_paragraph(style='Heading 1'),22,7,2)
    p.paragraph_format.keep_with_next=True
    txt(p,t,14,teal,True,'黑体')
    if ref:
        txt(p,'　',10)
        if isinstance(n,tuple):
            for j,(cap,page) in enumerate(zip(ref.split('、'),n,strict=True)):
                if j:txt(p,'　',9)
                link(p,cap,site+'Thesis.pdf#page='+str(page))
        elif n:link(p,ref,site+'Thesis.pdf#page='+str(n))
        else:txt(p,ref,10,mist)
def body(t):
    p=fmt(d.add_paragraph(),18.5,0,3);p.alignment=3;txt(p,t,11.5)
def note(t):
    p=fmt(d.add_paragraph(),15.5,3,3);txt(p,t,10.5,mist)
def point(a,t):
    p=fmt(d.add_paragraph(),18,1,3);txt(p,a+'　',11.5,blue,True,'黑体');txt(p,t,11.5)
def table(widths,rows,align=(),pad=70):
    assert abs(sum(widths)-16.2)<.01
    tab=d.add_table(rows=0,cols=len(widths));tab.autofit=False;tab.alignment=1
    mar=tag(tab._tbl.tblPr,'tblCellMar')
    for side,num in [('top',pad),('bottom',pad),('left',94),('right',94)]:tag(mar,side,w=num,type='dxa')
    for c,w in zip(tab.columns,widths):c.width=Cm(w)
    for i,row in enumerate(rows):
        obj=tab.add_row();pr=obj._tr.get_or_add_trPr();tag(pr,'cantSplit')
        if not i:tag(pr,'tblHeader')
        for j,(cell,st,w) in enumerate(zip(obj.cells,row,widths,strict=True)):
            cell.width=Cm(w);cell.vertical_alignment=1
            tag(cell._tc.get_or_add_tcPr(),'shd',fill=blue if not i else ('EAF3F4' if i%2 else 'F5F8F9'))
            p=fmt(cell.paragraphs[0],15.5,0,0);p.alignment=2 if j in align else 0
            txt(p,st,10.5,'FFFFFF' if not i else ink,not i,'黑体' if not i else '宋体')
title('混合塔筒论文修改进展与导师意见回复')
body('两位老师好！上次汇报时，我准备把第五章写成疲劳寿命分析。听了两位老师的意见，我把第五章改为钢混结合部受力与构造改进，着重回答两个问题。塔底受力减小时，结合部的需求会不会增大？针对薄弱部位调整构造后，哪些地方得到改善？')
h('一、怎样突出高塔和钢混结合部的特点','第 1.3 节、图 1-4',(14,16))
body('我在第一章补写了现有研究的不足，并用技术路线图说明各章的联系。第二章交代模型和验证依据，第三章说明荷载怎么取，第四章沿塔高找出受力变化明显的截面，第五章专门分析结合部并对比改进前后的结果。第六章分别写出哪些判断有数据支持、哪些还不能下结论。疲劳不再单独成章。')
point('计算进度','首批 7 项 Abaqus 计算全部沿用。后续完成了 4 项局部静力对照和 2 项换材初始平衡计算。另有 1 项整塔预压未达到平衡，未计入完成数。本轮利用已保存结果补做振型配对、峰值和分区应力对比，没有重复求解。')
point('现有材料','六章已整理成 153 页审阅稿。我还按章、节列出了研究问题、方法和结果，整理了 9 页逐项回复和 15 页汇报稿，供下次讨论时对照。')
h('二、模型依据是什么，前四阶能否对上','表 2-9、图 2-12、图 2-13',(31,38,39))
body('我在模型图中标明了 112 m 混凝土段与 46 m 钢段的分界，分列 31 节混凝土塔和 4 节钢塔的尺寸，补充配筋、预应力筋与连接示意图。整塔图保持竖轴直立，表 2-11 分开列出各模型采用的预压、接缝和风轮机舱简化方式。')
body('我回查了湖南大学何泽瑜学位论文的表 3-4 和表 4-1。0.1361 Hz 来自数值自由衰减分析。原型复现首频为 0.1372 Hz，偏高 0.79%。包含柔性叶片的低预压详细模型首频为 0.1540 Hz，偏高 13.18%。两种偏差已分开报告。')
body('详细模型前四阶为 0.1540、0.1546、0.5269、0.5723 Hz。为了区分前两阶接近的频率，表中保留四位小数。我用两套模型的 35 个塔段顶环和 155 个风轮机舱质量点核对振型，前两阶以塔身水平弯曲为主，后两阶以叶片运动为主。相同构型第二至第四阶的外部对照仍缺。')
h('三、风速提高后，哪个指标更不利','表 3-9、表 4-13',(62,116))
body('我整理了 9.344、11.4、19.202 m/s 三档风速下的 36 组整机结果，每档分正常和极端湍流，各取 6 个随机样本。两类湍流的塔底弯矩峰值组均值都在 11.4 m/s 最大，单次最大值却出现在 9.344 m/s 的极端湍流样本。')
body('我另取原构造的 11.4 和 22 m/s 两条正常湍流算例对比。相同 110 s 内，后者参考点位移峰值低 22.34%，绝对加速度峰值高 29.38%。因此我保留了两项指标，并注明两条记录的荷载传递方式也有差别，不能把差异全归因于风速。')
note('嘉鱼地区的风环境用于选取研究工况。塔筒采用 10 MW 参考机组的研究模型，缺少具体机位勘察资料，文中没有把它写成当地已建机组的实测复现。')

title('风与地震怎样组合，结合部改进有多大作用',True)
h('四、重现期和概率如何用于选取荷载','图 3-8、表 3-24、表 4-15',(47,83,119))
body('我核对了《建筑结构荷载规范》的条文说明和风力机设计标准。根据 100 m 高度逐时资料的 21 个年最大值，估计 5 年、10 年一遇风速为 15.77、16.39 m/s。若年超越概率恒定且各年相互独立，20 年内至少超越一次的概率分别为 98.85%、87.84%。这些风速不能直接用作 10 m 高度的 10 min 设计风速。')
body('我把 6 个风速区间和 3 个互斥震强区间组成 18 类情景，权重用于选样，不乘入时程幅值。基准工况先施加风荷载，30 s 后加入双水平地震动。以加厚方案的正常湍流与 EQ04 组合为例，把单风、单震的加速度峰值直接相加会比同步计算高 35.29%。文中统一采用“风与地震荷载组合”。')
h('五、地震强度扩大后，哪里需要重点检查','表 4-1、表 4-12、图 4-16',(95,115,120))
body('我用同一条地震记录 EQ07 按首阶谱值调幅，风况固定为 11.4 m/s 极端湍流。固定设防地震水准，6、7、8 度下的组合位移峰值分别为 1.8267、1.8565、2.0483 m。固定 7 度和 0.10g，多遇、设防、罕遇三种水准下则为 1.8267、1.8565、2.1349 m。这两组对照分别回答烈度变化和地震水准变化的影响。')
body('我另用 30 阶降阶模型的 23 项基准结果筛选工况，包括单风 2 项、单震 7 项、组合 14 项。组合位移与加速度分别由极端湍流与 EQ05、EQ04 的组合控制。只按位移选一个工况，会低估加速度峰值 9.19%。')
body('再看内环厚 120 mm 的整塔算例。在额定风速正常湍流下加入 EQ04，组合相对同窗单风的塔底倾覆弯矩峰值降低 2.29%。对齐 80 个整秒场后，109.55 m 处混凝土截面弯矩峰值却提高 5.39%。再逐一去掉一对整秒场，用余下 79 帧重取峰值，上部 14 个截面的组合弯矩仍高于单风，近底部在去掉 60 s 后却由减小转为增大。')
h('六、为什么加厚内环，改后是否有效','表 5-13、图 5-11',(137,139))
body('把预压、自重与动力应力在同一积分点合成后，我发现原法兰内侧承压带受弯明显。先对照 100、120、140 mm 三种厚度的单震结果。继续增至 140 mm 后全法兰峰值没有进一步下降，因此选 120 mm 方案与原构造作三类对比。')
table([3.35,3.51,3.74,2.47,3.13],[('作用','原峰值 / MPa','改后峰值 / MPa','应力降幅','应力比降幅')]+[(t,a[1],a[2],a[3]+'%',a[6]+'%') for t,a in zip(['单风','单震 EQ04','风与 EQ04'],F)],(1,2,3,4),55)
note('每行在相同时间窗比较全法兰重建等效应力的保存帧峰值。原构造和改后方案分别按 315、295 MPa 的名义屈服强度计算应力比。组合峰值应力比从 1.0904 降至 1.0858，仍大于 1。')

title('尚未解决的问题和下一次讨论安排',True)
h('七、改进后还存在哪些问题','图 5-11、图 5-12、表 5-16',(139,142,143))
body('我核对了 303 对保存帧。加厚后各帧全法兰最大等效应力均下降，但控制位置移向锚固带。单风和组合各 111 帧中，锚固带各有 99 帧的应力比升高，组合外缘应力峰值也增加了 5.67%。我在第六章据此说明，加厚可缓解原控制区受弯，仍要关注内伸板屈服和锚固带压剪风险。')
body('我按毛坯厚度重新核对了材料强度。加厚后名义屈服强度下降约 6.35%，抵消了大部分应力降幅。组合下应力峰值降低 6.74%，但按强度归一化后只改善了 0.417%，还不能认定法兰已满足强度要求。')
body('换用 Q420N 后，原构造与加厚方案在重力平衡时的最大等效塑性应变较同厚度 Q355 分别降低 37.08% 和 45.26%，仍存在初始塑性。两节混凝土局部模型在施加地震选帧位移前已有拉伸损伤。我把初态与加载增量分开报告，没有将初始损伤或计算中止写成地震破坏。')
h('八、目前的困难和我的处理办法')
point('振型资料','我会把文献首频对照与整机前四阶内部辨识分开汇报。想请老师帮忙对接同构型的高阶模态资料，拿到后先核对质量、边界和叶片表示，再判断能否逐阶比较。')
point('地震记录','EQ07 的短周期谱值偏低。我另查 52 组候选记录，在 8 度设防情景下限制 1 s 均谱不超过目标的 120%，6 s 均谱最多达到目标的 71.99%，低于本文 80% 的筛查下限。现有结果仅用于参数对照。若需补充，先筛新记录，再确定工况。')
point('沿高加速度','三类整塔结果只保存了参考点加速度。我另查了单风下 1.763～30.965 m 范围内 9 个测点的短时记录，只比较同一时刻的下部响应，没有外推全塔加速度。')
h('九、我拟定的进度与交付内容')
table([3.15,13.05],[
('拟定时间','我负责的工作'),
('12 月 21 日前','与另一位同学核实各自进度、困难和空余时间，由我汇总议题、提前发群。'),
('12 月 22 日前后','拟讨论 30 分钟，会后 24 小时内发出纪要，列明分工和期限。'),
('12 月 27 日前','按意见修订第二、三章，提交模态对照和地震谱偏差表。'),
('1 月 3 日前','修订第四、五章，检查时窗、测点和应力定义，提交构造对比表。'),
('1 月 7 日前','核对六章逐节说明、摘要、结论及汇报稿，拟于 1 月 8 日前后集中汇报。')],pad=56)
h('十、下次讨论想请两位老师指导的三个问题')
body('拟用三个 10 分钟分别讨论三个问题。第一，首频文献对照和前四阶振型辨识还需补什么依据？第二，代表地震动是否只用于参数对照，是否需要增选记录？第三，内环加厚后局部仍有不利变化，第五章对方案效果的判断是否恰当？')
note('12 月为 2026 年，1 月为 2027 年。时间是我的建议，请两位老师确定会期和讨论方式。')
d.core_properties.author='';d.core_properties.last_modified_by=''
d.core_properties.title='混合塔筒学位论文修改答复与讨论安排'
d.core_properties.created=d.core_properties.modified=datetime(2026,12,20,tzinfo=timezone.utc)
d.save(root/'Advisor-Reply.docx')

