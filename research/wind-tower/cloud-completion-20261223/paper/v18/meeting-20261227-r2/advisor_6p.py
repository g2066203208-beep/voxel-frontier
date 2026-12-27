"""Prepare the six-page advisor memo, keeping thesis and source images unchanged."""
from pathlib import Path as P
from docx import Document
from docx.shared import Cm,Mm,Pt,RGBColor
from docx.oxml import OxmlElement as O
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH as A,WD_TAB_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
import json,sys
src=json.loads(P('meeting_data.json').read_text(encoding='utf8'))
D=Document()
D.core_properties.author='梁宇';D.core_properties.title=src['title'];D.core_properties.subject=src['subject']
D.styles['Footer'].paragraph_format.tab_stops.clear_all()
D.styles['Header'].paragraph_format.tab_stops.clear_all()
s=D.sections[0];s.page_width=Mm(210);s.page_height=Mm(297);s.left_margin=Mm(21);s.right_margin=Mm(21);s.top_margin=Mm(20.5);s.bottom_margin=Mm(18.5);s.header_distance=Mm(10);s.footer_distance=Mm(9)
navy='153F6C';gray='445D73';ink='172639'
def font(run,sz,clr=ink,b=False,cn=None,en='Times New Roman'):
    run.bold=b;run.font.size=Pt(sz);run.font.name=en;run.font.color.rgb=RGBColor.from_string(clr)
    f=run._element.get_or_add_rPr().rFonts
    f.set(qn('w:eastAsia'),cn or ('黑体' if b else '宋体'))
    for k in ('ascii','hAnsi','cs'):f.set(qn('w:'+k),en)
    return run
def fmt(p,l=18,bef=0,aft=0,align=A.LEFT,ind=0):
    p.alignment=align;ph=p.paragraph_format
    ph.line_spacing=Pt(l);ph.space_before=Pt(bef);ph.space_after=Pt(aft);ph.first_line_indent=Pt(ind);ph.keep_together=False;ph.keep_with_next=False;ph.widow_control=False
    el=O('w:snapToGrid');el.set(qn('w:val'),'0');p._p.get_or_add_pPr().append(el)
    return p
def par(t,sz=11.5,l=18.2,col=ink,b=False,align=A.JUSTIFY,bef=0,aft=2,ind=0,cn=None,style=None):
    p=fmt(D.add_paragraph(style=style),l,bef,aft,align,ind);font(p.add_run(t),sz,col,b,cn);return p
def edge(p,side):
    k=O('w:pBdr'); o=O('w:'+side)
    for key,val in [('val','single'),('sz','6'),('space','4'),('color','879DB2')]:o.set(qn('w:'+key),val)
    k.append(o);p._p.get_or_add_pPr().append(k)
h=fmt(s.header.paragraphs[0],14)
h.paragraph_format.tab_stops.add_tab_stop(Mm(168),WD_TAB_ALIGNMENT.RIGHT)
font(h.add_run('武汉理工大学　土木工程与建筑学院'),9,gray,cn='宋体');font(h.add_run('\t硕士学位论文阶段汇报　·　2026 年 12 月'),9,gray)
edge(h,'bottom')
f=fmt(s.footer.paragraphs[0],14)
f.paragraph_format.tab_stops.add_tab_stop(Mm(168),WD_TAB_ALIGNMENT.RIGHT)
font(f.add_run('梁宇　｜　风与地震荷载作用下钢混混合塔筒研究'),9,gray)
font(f.add_run('\t第 '),9,gray)
def field(p,n):
    el=O('w:fldSimple');el.set(qn('w:instr'),n);p._p.append(el)
field(f,'PAGE');font(f.add_run(' 页　共 6 页'),9,gray);edge(f,'top')
def title(t,first=False):
    p=par(t,18.5,28,navy,True,A.LEFT,0,5,style='Heading 1')
    if not first:p.paragraph_format.page_break_before=True
def heading(t,tm=''):
    p=par(t,13.3,21,navy,True,A.LEFT,7,2,style='Heading 2')
    if tm:font(p.add_run('　'+tm),9,gray,False)
def btable(r,c,widths):
    t=D.add_table(rows=r,cols=c);t.autofit=False;t.alignment=WD_TABLE_ALIGNMENT.CENTER
    pr=t._tbl.tblPr
    for i,x in enumerate(widths):t.columns[i].width=Mm(x)
    borders=O('w:tblBorders')
    for tag in ('top','bottom','left','right','insideH','insideV'):
        e=O('w:'+tag);e.set(qn('w:val'),'nil');borders.append(e)
    pr.append(borders)
    for row in t.rows:
        row._tr.get_or_add_trPr().append(O('w:cantSplit'))
        for j,c in enumerate(row.cells):
            c.width=Mm(widths[j]);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
    return t
def grid(rows,widths,sz=10.5,lin=15,space=3,nums=False):
    t=btable(len(rows),len(widths),widths)
    for i,row in enumerate(rows):
        for j,x in enumerate(row):
            cell=t.cell(i,j);prop=cell._tc.get_or_add_tcPr()
            el=O('w:shd');el.set(qn('w:fill'),('DEE9F4' if i==0 else ('F3F6FA' if i%2==0 else 'FFFFFF')));prop.append(el)
            p=fmt(cell.paragraphs[0],lin,space,space,A.RIGHT if j>0 and nums else A.LEFT)
            font(p.add_run(x),sz,navy if not i or not j else ink,not i,'黑体' if i==0 else '宋体')
    return t
def photos(names,tags,w):
    k=len(names)
    t=btable(1,k,[168/k]*k)
    for j,(path,tag) in enumerate(zip(names,tags)):
        c=t.cell(0,j)
        p=c.paragraphs[0];p.alignment=A.CENTER;p.paragraph_format.space_before=Pt(1);p.paragraph_format.space_after=Pt(0);p.paragraph_format.line_spacing=1.0
        sh=p.add_run().add_picture(path,width=Mm(w));sh._inline.docPr.set('descr',tag)
        p=fmt(c.add_paragraph(),13,1,0,A.CENTER);font(p.add_run(tag),9.4,navy,False,'宋体')
def cap(t):par(t,9.5,14,gray,False,A.LEFT,3,3)
def block(i,num=True,also=True):
    q,tm,ask,work,nxt=src['sections'][i]
    heading((str(i+1)+'　' if num else '')+q,tm)
    par(ask,10.5,16.2,gray,cn='楷体')
    par(work)
    if also:par(nxt)
title(src['title'],True)
par('汇报人　梁宇　　　2026 年 12 月 27 日',10.5,16,gray,False,A.LEFT)
par('《'+src['subject']+'》',11.5,18,navy,False,A.LEFT,aft=5)
par('两位老师好！以下按上次讨论的意见逐项回复，并列出会后补充要求中的工作安排、困难与拟讨论事项。各节标题后的时间对应 12 月讨论转录，意见按原意概括。')
block(0);block(1)
photos(['../advisory_audit_20261227/A100_mode_0%d.png'%i for i in range(1,5)],['一阶　0.1492 Hz','二阶　0.1497 Hz','三阶　0.5257 Hz','四阶　0.5745 Hz'],35.8)
cap('图 1　A100 整机前四阶振型。Abaqus/Viewer 原图，取自 MODAL_30 步。前两阶以塔身两个水平方向的弯曲为主，第三、四阶以叶片运动为主。图中位移为归一化振型幅值。')
title('扩大荷载范围后，哪些响应更不利？')
block(2);block(3);block(4)
cap('计算说明　重现期为 T 年时，在上述假设下，20 年内至少一次超越的概率为 1 − (1 − 1/T)²⁰。三类动力步在同一平衡状态上计算，按相同地震时窗对照。下表为各指标分别取峰的结果。')
grid([['A100 响应量','单风','单震','组合作用'],['158 m 塔顶环平均水平位移 / m','1.966','0.680','2.063'],['基底水平弯矩增量 / (MN·m)','287.854','113.641','288.229'],['钢塔底节等效应力 / MPa','131.226','62.665','131.305'],['混凝土顶节最大主应力 / MPa','26.143','14.683','26.157']],[81,27,27,33],10.4,14.5,2,True)
cap('表 1　11.4 m/s 正常湍流风和七度设防候选记录 D05。采用 30 阶模态，场输出常规间隔为 0.25 s，比较窗口为起震后的 104.995 s。不同指标的峰值可发生在不同时刻。')
title('从整塔响应追到钢混交界受力')
block(5)
heading('同一时刻比较钢塔、法兰与混凝土')
photos(['stress_'+a+'_237.png'for a in ('SSEG_01','FLANGE_SOLID','CSEG_31')],['钢塔底节　131.305 MPa','过渡法兰　354.020 MPa','混凝土顶节　26.157 MPa'],49.5)
photos(['stress_'+a+'_374.png'for a in ('SSEG_01','FLANGE_SOLID','CSEG_31')],['钢塔底节　119.305 MPa','过渡法兰　352.301 MPa','混凝土顶节　24.278 MPa'],49.5)
cap('图 2　A100 组合作用步 WE_114_D05。上排为 59.25 s，下排为 93.50 s。钢塔和法兰取等效应力，混凝土取最大主应力。Viewer 图例为 Pa，各列内部同色标。标注为重力平衡应力与扰动应力按六分量相加后求得的同帧积分点极值。')
block(6)
title('用什么时刻的云图检查结合部？')
heading('从一个峰值错开的算例扩展到 25 条时程','12:52–15:27，42:45–44:09')
par('我重新读取了 15 条停驻风、7 条八度罕遇候选单震和运行风与 D05 配套的三条时程，共 41,112 帧。先按 158 m 处塔顶位移选时，再单独用 109.2 m 和 123.5 m 两个节点环竖向位移拟合的转角差选时。随后用逐帧应力极值核对两种方法。')
grid([['选中峰值的时程数','钢塔底节','混凝土顶节','法兰全区','最大单束应力'],['按塔顶位移选时','8','9','10','17'],['按两环转角差选时','23','22','18','8']],[47,26,32,26,37],10.2,14,2.7,True)
cap('表 2　钢塔与法兰取等效应力，混凝土取最大主拉应力，预应力筋取 36 束中最大总拉应力。部分时程共享输入，命中条数不代表发生概率。')
heading('同样最多取两帧，改变第二帧的选择依据')
p=D.add_paragraph();p.alignment=A.CENTER;p.paragraph_format.space_before=Pt(1);p.paragraph_format.space_after=Pt(1);p.paragraph_format.line_spacing=1.
p.add_run().add_picture('selection/frame_selection.png',width=Mm(137))
cap('图 3　两种方法均保留塔顶位移最大帧。圆圈按基础反力矩增量选第二帧，菱形按转角差选第二帧。S01 至 S06 为 50 m/s 风场编号，各取正负偏航中较大的低估率。R01 至 R07 为单震记录。')
par('六组风场中，钢塔与混凝土的峰值低估率中位数分别由 7.98%、5.37% 降到 0。七条单震中两侧均有三条改善、四条持平。对 R01，两侧应力在 21.50 s 达峰，两种方法却都选到 22.50 s 和 24.50 s，钢侧仍低估 13.89%，混凝土侧低估 7.37%。')
par('25 条时程中，两环转角差与结合部弯矩增量均在同一保存帧达峰。转角差可帮助选择展示传力的云图。正式评价仍按全时程逐项取峰，尤其保留预应力筋单独的控制时刻。',11.5,18.2,navy,True)
title('构造调整后，钢塔、法兰和混凝土如何共同受力？')
heading('70 m/s 稳态极端风下的同条件对照')
par('在相同静力扰动步下，我对照原构造 A100 和内环加厚构造 IR120。按上部钢塔、法兰和下部混凝土的顺序查看同一受力状态。以下两排图的每一列均使用相同视角、应力指标与色标。')
photos(['meeting_build/A100_static_'+k+'.png'for k in ['S01']]+['meeting_build/A100_static.png','meeting_build/A100_static_C31.png'],['S01　197.13 MPa','法兰　382.33 MPa','C31　37.02 MPa'],48.7)
photos(['meeting_build/IR120_static_S01.png','meeting_build/IR120_static.png','meeting_build/IR120_static_C31.png'],['S01　196.30 MPa','法兰　358.95 MPa','C31　36.32 MPa'],48.7)
cap('图 4　上排 A100，下排 IR120。Abaqus/Viewer 原图，S70_F_CONTROL 静力步末帧。前两列为等效应力，第三列为最大主应力。图例单位为 Pa，标注为积分点极值。')
par('钢塔底节、法兰全板和混凝土顶节的应力峰值分别下降 0.42%、6.11% 和 1.89%。法兰外区由 215.17 增至 223.17 MPa，上升 3.72%。相邻塔段降幅较小，法兰外区还需单独核查。')
heading('另一批三类动力工况中的受力变化')
grid([['响应量','单风 4 对','单震 1 对','组合 5 对'],['钢塔底节等效应力','−0.63%','−0.93%','−0.54%'],['法兰全板等效应力','−6.20%','−6.31%','−6.18%'],['法兰外区等效应力','+6.55%','+9.19%','+6.13%'],['混凝土顶节最大主应力','−2.44%','−2.89%','−2.27%'],['36 束预应力筋合力','+0.22%','+0.22%','+0.22%'],['160 m 参考点水平位移','+0.12%','+0.03%','−0.03%']],[75,31,31,31],10,13.5,1.7,True)
cap('表 3　按每对峰值相对 A100 的变化率分组取中位数。单震仅一对。IR120 同时改变板厚分布、筋束端部标高和厚板屈服输入，数据反映整套构造的影响。上方静力结果单独列示。')
title('加强方案的比较与下次讨论安排')
block(7)
heading('下一阶段计划与研究衔接','50:28–52:24 及 12 月 26 日补充')
grid([['拟定时间','主要工作与拟交付的材料']]+src['plan'],[38,130],10.5,15,2.6)
cap('时间跨 2026 年 12 月和 2027 年 1—2 月。以上为我的工作计划，拟每两周主动汇报一次。')
heading('拟与两位老师讨论的问题')
for j,(k,a)in enumerate(src['agenda'],1):
    p=fmt(D.add_paragraph(),17.5,1,3,A.JUSTIFY)
    font(p.add_run(str(j)+'．'+k+'　'),11,navy,True)
    font(p.add_run(a),11)
cap('会上拟结合原生振型、交界应力云图和两种方案的对照结果逐项说明。')
dest=P(sys.argv[1]);dest.parent.mkdir(parents=True,exist_ok=True)
D.save(dest);print(dest,dest.stat().st_size)
