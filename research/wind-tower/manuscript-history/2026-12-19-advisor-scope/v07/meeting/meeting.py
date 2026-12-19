"""Build the editable two-page briefing beside this script with python-docx.
Export with ../print/render.ps1, then run with --assemble for the PDF set (PyMuPDF).
"""
from pathlib import Path
import sys
root=Path(__file__).resolve().parent
if '--assemble' in sys.argv:
    import fitz, hashlib
    source=root.parent/'deliver'/'Advisor.pdf'
    def digest(page):
        return hashlib.sha256(page.get_pixmap(alpha=False).samples).digest()
    with fitz.open(root/'Meeting.pdf') as cover, fitz.open(source) as reply:
        assert len(cover)==2 and len(reply)==9
        assert '修改答复' in cover[0].get_text().replace(' ','') and '讨论议程' in cover[1].get_text().replace(' ','')
        checks=[digest(page) for pdf in (cover,reply) for page in pdf]
        packet=fitz.open()
        packet.insert_pdf(cover)
        packet.insert_pdf(reply)
        packet.set_toc([[1,'个人答复与研究依据',1],[1,'讨论议程及进度计划',2],[1,'附录　导师意见逐项回复',3]]+[[2,'原回复第 %d 页'%(n+1),3+n] for n in range(len(reply))])
        packet.set_metadata({'title':'混合塔筒论文修改答复、讨论议程及逐项回复','subject':'V31-R52-07　2026年12月19日'})
        packet.save(root/'Briefing.pdf',garbage=3,deflate=True)
        packet.close()
    with fitz.open(root/'Briefing.pdf') as test:
        assert len(test)==11 and checks==[digest(p) for p in test]
        print('11 / 11 pages match the two source PDFs at 72 dpi')
    sys.exit()
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement as O
d=Document()
s=d.sections[0]
s.page_height=Cm(29.7); s.page_width=Cm(21)
s.left_margin=s.right_margin=Cm(2.45); s.top_margin=Cm(2.3); s.bottom_margin=Cm(2.05)
s.header_distance=s.footer_distance=Cm(1.25)
ink='202F38'; blue='193D53'; teal='166964'; mist='506674'
def mark(parent,name,**kw):
    x=O('w:'+name)
    for k,v in kw.items():x.set(qn('w:'+k),str(v))
    parent.append(x)
    return x
def run(p,txt='',size=11.5,col=ink,b=False,cn='宋体'):
    x=p.add_run(txt);x.font.name='Times New Roman'
    x.font.size=Pt(size);x.font.color.rgb=RGBColor.from_string(col);x.bold=b
    x._element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'),cn)
    return x
def fmt(p,lh=18,bf=0,af=0):
    f=p.paragraph_format; f.line_spacing=Pt(lh);f.space_before=Pt(bf);f.space_after=Pt(af)
    f.keep_together=True;f.widow_control=True
    return p
def line(p,side):
    mark(mark(p._p.get_or_add_pPr(),'pBdr'),side,val='single',sz='6',space='5',color='98B8B8')
p=fmt(s.header.paragraphs[0],16);p.alignment=1;line(p,'bottom')
run(p,'硕士专业学位论文　　钢—混凝土混合式风力机塔筒　　V31-R52-07',10,blue)
p=fmt(s.footer.paragraphs[0],16);p.alignment=1;line(p,'top')
run(p,'会前材料　　2026 年 12 月 19 日　　　',9.5,mist)
mark(p._p,'fldSimple',instr='PAGE')
run(p,'  /  2',10,mist)
def title(t,new=False):
    p=fmt(d.add_paragraph(),30,0,5)
    if new:p.paragraph_format.page_break_before=True
    run(p,t,19,blue,True,'黑体')
def heading(t,ref=''):
    p=fmt(d.add_paragraph(),22,7,1)
    run(p,t,13.5,teal,True,'黑体')
    if ref:run(p,'　　'+ref,10,mist)
def body(t):
    p=fmt(d.add_paragraph(),18.5,0,1);run(p,t)
def small(t):
    p=fmt(d.add_paragraph(),15,5);run(p,t,10,mist)
def step(l,t):
    p=fmt(d.add_paragraph(),18,1,1);run(p,l+'　',11,blue,True,'黑体');run(p,t,11)
def table(rows):
    tab=d.add_table(rows=0,cols=3);tab.autofit=False;tab.alignment=1
    x=mark(tab._tbl.tblPr,'tblCellMar')
    for key,num in [('top',66),('bottom',66),('left',94),('right',88)]:mark(x,key,w=num,type='dxa')
    widths=[3.12,4.15,8.83]
    for col,w in zip(tab.columns,widths):col.width=Cm(w)
    for i,row in enumerate(rows):
        obj=tab.add_row()
        mark(obj._tr.get_or_add_trPr(),'cantSplit')
        if not i:mark(obj._tr.get_or_add_trPr(),'tblHeader')
        for j,(c,w,t) in enumerate(zip(obj.cells,widths,row)):
            c.width=Cm(w);c.vertical_alignment=1
            mark(c._tc.get_or_add_tcPr(),'shd',fill=blue if not i else ('E8F1F2' if i%2 else 'F5F8F9'))
            p=fmt(c.paragraphs[0],15)
            run(p,t,10.5,'FFFFFF' if not i else ink,not i,'黑体' if not i else '宋体')
title('混合塔筒论文修改答复与研究依据')
body('两位老师好。上次讨论后，我把论文的重点放在两个相互联系的问题上。风与地震组合作用下，塔筒哪些部位的响应会增大？针对钢混结合部的薄弱位置调整构造，能改善哪些指标，又会把受力转移到哪里？以下是我的处理办法和仍有困难的地方。')
heading('一　前四阶振型怎样验证','第 2 章　图 2-12、图 2-13')
body('我在模型图上交代混凝土段与钢段的分界、配筋和预应力路径，并说明机舱与风轮的质量及连接方式。详细整塔模型前四阶频率为 0.1540、0.1546、0.5269 和 0.5723 Hz。前两阶以塔筒水平弯曲为主，后两阶有明显的叶片振动。')
body('文献［9］的 0.1361 Hz 来自数值模拟。原型复现模型的一阶偏差为 0.79%，这一偏差不能用于详细整塔模型。目前缺少同构型第二至四阶外部对照。文中已将文献比较和振型辨识分开，并标明投影图和原生云图的模型来源。')
heading('二　各类荷载为什么这样选','第 3 章第 6 节、第 4 章第 6 节　表 3-34')
body('我把风速和运行状态配对，分别比较不同设防烈度与同一烈度下的多遇、设防、罕遇地震。在年最大值平稳且逐年独立的假设下，5 年和 10 年一遇的水平在 20 年内至少被超越一次的概率分别为 98.85% 和 87.84%。这两个概率不能用来缩放时程。')
body('组合计算逐项交代输入幅值、作用方向、起震时刻和比较时窗。EQ07 虽在首阶周期处匹配，部分短周期谱值仍偏低。我列出了谱值偏差，仅用该记录比较强度效应。')
heading('三　为什么还要检查结合部','第 4 章　表 4-14、图 4-16')
body('以加厚方案 IR120 为例，在同一时窗内，风与 EQ04 组合相对单风的 160 m 参考点位移峰值降低 1.25%，绝对加速度峰值提高 16.93%。两者的峰值时刻不同，风、震分量在相应时刻分别部分抵消和相互增强。')
body('我进一步比较了 80 个整秒配对帧。固定在风时程 57 s，近底部和 109.55 m 处混凝土截面弯矩相对单风分别降低 9.90% 和提高 5.39%。风、震弯矩在下部部分抵消，在上部相互增强。这里仅计混凝土的贡献。')
heading('四　改进是否有效，有什么代价','第 5 章　表 5-13、图 5-11')
body('针对内伸板受弯，我将内环厚度由 100 mm 增至 120 mm。按相同输入对比保存帧，单风、单震、组合下全法兰最大重建等效应力分别降低 6.85%、7.72% 和 6.74%。')
body('加厚后控制位置发生转移，组合下外缘应力峰值增加 5.67%。考虑厚度对应的名义屈服强度变化，组合应力比仅从 1.0904 降至 1.0858。逐帧复核还发现，303 对中有 11 对的应力比略升，最大升幅约 0.067%。这限制了对加厚效果的判断。')
small('讨论时标见附录《导师意见逐项回复》。文中解释与建议为本人判断，供两位老师审阅。')
title('下次见面讨论议程与进度计划',True)
body('拟于 2026 年 12 月 22 日前后讨论 30 分钟。请两位老师确定时间、地点或线上方式。会上拟确认模型验证范围、代表工况的适用条件和结合部改进的评价依据。')
heading('一　会前材料与讨论重点')
step('会前准备','请两位老师先看第一页的四项答复。会上我将带上逐项回复、六章目录、模型与振型图、工况对照表、沿高响应图和法兰改进对比表。')
step('前 5 分钟','说明第一章提出的问题怎样由第四、五章回答，第六章哪些结论可以推广。建议将疲劳移出主线，已有辅助分析仅用于解释机制和局限。')
step('第 6 至 15 分钟','对照图 2-12、图 2-13 和表 3-34。一阶文献对照加前四阶振型辨识是否足够？谱值不足的记录是否仅用于敏感性分析？需补哪段周期的对照？')
step('第 16 至 25 分钟','结合图 4-16 与表 5-13，讨论局部受力与整塔响应的差别。建议保留内环加厚方案，明确控制位置转移和应力比仍偏高的限制。这些证据能否支持第五章的构造改进结论？')
step('最后 5 分钟','逐项确认需要修改的图表、责任人和完成日期。确需新增计算时，先指出现有结果答不了的具体问题，明确最少需要补充的工况和判断标准。')
heading('二　本人拟定的进度与交付物')
table([('拟定时间','本人负责的事项','交付物及核对办法'),
('12 月 19 日','整理意见与答复','已更新六章、逐项回复和汇报稿，补充同刻弯矩及逐帧应力比对照。'),
('12 月 21 日前','协调会期与材料','汇总进展和困难，拟将答复与议程分别发群，并向老师确认时间与形式。'),
('会后 24 小时内','整理会议纪要','列明意见、做法、负责人和期限，拟将纪要与更新后的计划发群。未决事项单列。'),
('12 月 27 日前','复核第 2、3 章','提交模型与文献对照表、工况选择依据和反应谱偏差表，标出可比较的范围。'),
('1 月 3 日前','复核第 4、5 章','交付三类荷载沿高对比图及改进前后表，核对时窗、单位、控制位置和应力比。'),
('1 月 7 日前','统一六章与汇报稿','核对摘要、结论、图表、引文和逐项答复，逐页检查论文与汇报稿的数字和版式。'),
('1 月 8 日前后','拟集中汇报','报告修改前后差别及未决事项。会期由老师确定。')])
heading('三　两位同学如何配合')
body('我负责协调会期、汇总共同议题并跟进未决事项。两人各自核实本人课题的进展、困难、办法和日期。遇到阻碍，及时说明影响、备选办法及需要老师协助的地方。')
small('表中 12 月为 2026 年，1 月为 2027 年。日期由本人拟定，会期如有变化，先完成独立复核。')
d.core_properties.author='';d.core_properties.last_modified_by=''
d.core_properties.title='混合塔筒论文修改答复与讨论议程'
d.save(root/'Meeting.docx')

