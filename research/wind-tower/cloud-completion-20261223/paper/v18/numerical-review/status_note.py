"""Prepare the two-page numerical scope and ledger, keeping thesis and source images unchanged."""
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
D.core_properties.author='梁宇';D.core_properties.title='论文数值研究目标、流程与验收表';D.core_properties.subject=src['subject']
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
field(f,'PAGE');font(f.add_run(' 页　共 2 页'),9,gray);edge(f,'top')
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
from pathlib import Path as P
import csv
def rows(n):return list(csv.DictReader(open(n,encoding='utf-8-sig')))
q=rows('ch4_revision/window_check/publication21.csv')
c=rows('ch5_revision/design_check/cell_inventory.csv')
assert len(q)==len({(u['record'],u['wind']) for u in q})==21
assert len(c)==8 and sum(x['state']=='screen_solved_and_extracted'for x in c)==7
assert [x['case'] for x in c if x['state']=='fine_DC_only']==['U50_1EWM50_S02_YP8_IR120']
title('论文数值研究目标、流程与验收表',True)
par('10 MW 级 158 m 钢—混凝土混合式风力机塔筒　　2026 年 12 月 27 日',11,17,gray)
par('目标是查明何种荷载分别控制整塔和钢混交界，解释上下塔段的传力差异，并检验加强方案能否同时改善各部位的受力。三阶段是本研究的执行方法。',12,19,navy,True,bef=4)
heading('一　荷载敏感性　确定控制工况','第 3、4 章')
par('已有样本完成条件性筛选。36 组 OpenFAST 运行风、15 条 A100 停驻动力风、4 个稳态静力步分开统计。运行风与设防候选记录已补齐 3 × 7 组同窗对照。旧七度罕遇 14 组保留，新版七条八度罕遇原生结果与九种情景的线性重构分别标注。')
par('接下来核对长周期地震谱、固定方向、场地及运行状态，说明 5 年、10 年重现期与 20 年使用期的关系。交付每种响应的控制工况、时刻和位置。风切变现有剖面不作为独立结构效应。',11.5,18,navy)
heading('二　结构参数敏感性　定位薄弱部位','第 4、5 章')
par('沿 72 个取样环和 143 个参考截面比较位移、加速度与内力。按共同时间窗追踪钢塔底节、法兰内外区、混凝土顶节和预应力筋。已复核预应力输入 ±1%、同几何屈服参数以及网格、模态和输出间隔。')
par('接下来把初始应力与动力增量分开，检查网格变化后高应力区是否仍在相同位置。交付同帧截面内力、分区应力、局部参数灵敏度与离散误差表。不能用线性超限判定材料已经破坏。',11.5,18,navy)
heading('三　荷载与改进方案的交互　检验收益和代价','第 5、6 章')
par('已有内环加厚前后单风 4 对、单震 1 对、组合 5 对，另有稳态 4 对。同厚度材料对照另作三步比较。加厚降低了全板峰值，但十对的法兰外区峰值均升高。两个风场的双偏航与双构造交叉表已有 7 格正式结果。')
par('现有七格的输入与取样条件已核对。下一步分部位检查改善幅度能否跨工况保持。第二风场还缺正 8° 的 IR120 正式结果，仅在需要复核偏航与构造的交互时补这一格。两种方案暂不作总排名。',11.5,18,navy)
heading('汇报前拟提交的材料')
grid([['拟定时间','可检查的成果'],['12 月 29 日','模型与原生工况核对表，确认与基础研究采用的坐标和传力位置。'],['1 月 2 日','地震目标谱与运行状态说明、组合依据及限制。'],['1 月 5 日','沿高包络、各响应控制工况和同刻六分量传力数据。'],['1 月 7 日','三类荷载下的改前改后对照，列明尚需验证的局部机制。']],[35,133],10.5,14.5,2.8)
cap('计划于 2027 年 1 月 8 日讨论，时间待两位老师确认。')
title('已完成的数值与仍需验证的结论')
heading('1　补齐运行风与七条设防候选地震的对照')
par('此前 11.4 m/s 风在起震后可用时长仅 104.995 s。核对同一 A100 基态、荷载通道、地震起点与法兰张量后，用已有组合扰动减去对应的单震扰动，恢复 248.995 s 单风响应。由此补齐以下三格，原有 18 格另作重叠核对。')
grid([['记录','参考点位移 / m','绝对加速度 / (m/s²)','内区 / MPa','外区 / MPa']]+[[t['record']]+[f"{float(t[k]):.3f}"for k in ['U_m','A_abs_mps2','inner_VM_MPa','outer_VM_MPa']] for t in q if t['wind']=='W11' and t['record'] in ['D01','D03','D04']],[21,36,46,33,32],10,15,3,True)
cap('以上为线性重构。参考点位于 160 m，法兰仅含内区 32 点、外区 16 点。峰值逐项取自完整共同窗，不代表同一时刻的状态。')
par('保留完整时窗关系到控制峰值的判定。D04 若仍只取前 104.995 s，位移峰值将由 2.714 m 降为 2.018 m，漏估 25.65%，加速度峰值则漏估 35.24%。',11.5,18,navy,True)
par('21 个条件中，组合位移和绝对加速度峰值分别有 17 个超过相同时间窗内两项单独作用的较大峰值。最大位移、绝对加速度和法兰监测点应力均对应 D07，分别由 9.343881、19.20214 和 11.4 m/s 风样控制。')
heading('2　整体响应与钢混结合部的代表时刻')
par('对 25 条已存时程的 41,112 帧，按塔顶位移选时，钢侧与混凝土侧分别捕获 8 和 9 条应力峰值。改用两环转角差选时，分别为 23 和 22 条。最大单束应力却由 17 条降至 8 条。每个部位需保留自己的峰值和对应云图。')
par('R01 的两侧应力在 21.50 s 达峰。保留塔顶位移与转角差峰值两帧时，钢侧仍低估 13.89%，混凝土侧低估 7.37%。该方法适合选图，不能替代完整时程评价。')
heading('3　改进以后谁受益、谁更不利')
grid([['对照','数值发现','允许得出的结论'],['IR120 内环加厚','10 对全板峰值降 6.18%～6.31%，外区升 5.34%～9.19%。','需评价应力重分布，不能仅看全板最大值。'],['N100 材料调整','预压 PEEQ 峰值降 37.08%，组合内区名义比约 1.111。','仅评价给定屈服参数影响，不等于实际屈服已消除。'],['50 m/s 偏航与加厚','外区应力在第一风场两偏航下均升高。第二风场负 8° 下升 7.18%。','第二风场正 8° 改型仅有数据检查，不能补作正式结果。']],[36,68,64],10.4,15.4,3)
heading('当前不能直接下的结论')
par('九组候选地震输入按固定两轴同时核对，仅四组满足内部 20% 比较线。该线不作为规范允许偏差。绑定约束不能观测接触滑移，弹性混凝土不能预测真实裂缝。若要判定破坏过程，须另行核实材料、边界与局部非线性。',11.4,18,navy)
dest=P(sys.argv[1]);dest.parent.mkdir(parents=True,exist_ok=True);D.save(dest);print(dest,dest.stat().st_size)