"""Update the three-page discussion record and insert a separate evidence page."""
from pathlib import Path as P
from copy import deepcopy as cp
from docx import Document
from docx.text.paragraph import Paragraph
from docx.table import Table
from docx.oxml.ns import qn
from docx.shared import Pt
import csv,json
home=P(__file__).resolve().parent
root=home.parent
out=home/'v12/meeting'
out.mkdir(parents=True,exist_ok=True)
doc=Document(root.parent/'v09/deliver/Advisor-Reply.docx')
ps=doc.paragraphs
pcount=json.loads((home/'v12/print/pages.json').read_bytes())['page_count']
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
change(1,'两位老师好！我把论文重点放在混合塔筒的整体动力响应和 112 m 钢混结合部，围绕两个问题修改。塔底弯矩降低时，接近结合部的截面是否也减载？按照受力薄弱位置调整内环厚度后，法兰各区域及相邻混凝土的需求怎样变化？')
ps[4].runs[1].text='首批 7 项 Abaqus 计算全部沿用，另保留已有局部静力和换材初始平衡结果。此次在两种构造上共完成 18 个整塔模态动力步，每种构造包括 4 个单风、1 个单震、4 个组合。'
ps[5].runs[1].text=f'六章共 {pcount} 页，汇报稿 19 页。新增计算及其边界见本回复第 3 页，拟定进度和下次讨论议题见第 4 页。'
change(9,'低预压模型前四阶为 0.1540、0.1546、0.5269、0.5723 Hz。按 35 个顶环和 155 个风轮机舱质量点辨识，前两阶以塔身弯曲为主，后两阶以叶片运动为主。此次动力对照所用原构造前四阶为 0.1492、0.1497、0.5257、0.5745 Hz。高阶外部校核资料仍缺。')
change(12,'三档风速、两类湍流与七组地震动组成 42 项降阶对照，其中 14 项沿用、28 项为非额定组合。为进一步研究钢混结合部，我又生成 15、24 m/s 正常湍流风场，分别计算气动荷载和塔身风阻。')
change(19,ps[19].text.replace('我用同一条地震记录 EQ07 按首阶谱值调幅','降阶分析对 EQ07 按首阶目标谱值调幅'))
change(26,'七、改进后还存在哪些问题　图 5-11、图 5-15　表 5-18')
change(27,ps[27].text.replace('我核对了 303 对保存帧','额定风与 EQ04 对照共有 303 对保存帧'))
change(28,ps[28].text.replace('组合下','额定风与 EQ04 组合下'))
change(36,'拟用三个 10 分钟讨论。第一，首频文献对照和前四阶振型辨识还需补哪些依据？第二，能否将首阶定幅结果限于地震情景对比？第三，内环加厚后的外缘增载和名义应力比变化，是否足以界定第五章的改进效果及局限？')
ps[37].runs[0].text='日期为我拟定的安排，跨 2026 年 12 月与 2027 年 1 月。会期和讨论方式请两位老师确定。'
for i,txt in [(1,'分别核实我和金宇辉的进度与困难，由我整理议题和拟讨论时间。'),(2,'拟与两位老师讨论 30 分钟，确认后发群，会后 24 小时内整理纪要。'),(3,'按讨论意见复查第二、三章的振型依据、选波与目标谱偏差。'),(4,'按意见复核第四、五章各项峰值的测点、时刻及名义应力比。')]:
    p=doc.tables[1].rows[i].cells[1].paragraphs[0];fill(p,txt)
fill(doc.tables[1].rows[1].cells[0].paragraphs[0],'12 月 21 日')
def table(p):return list(csv.DictReader(p.open(encoding='utf8')))
R={(r['mm'],r['case']):r for g in 'AB' for r in table(root/('results'+g)/'peaks.csv')}
assert len(R)==18
def resp(mm,code,col):return float(R[str(mm),'C'+code][col])
add(14,'提高风速后，钢混结合部的需求怎样变化')
add(2,'两档新风与同一地震动　表 4-17、表 5-14')
add(3,'我用 TurbSim 生成两档新风场，再用 OpenFAST 计算气动荷载，每档计算 700 s，风轮与塔身使用同一风场。按结构分析窗统计，15 至 24 m/s 的风轮顺风向力均值从 0.799 降到 0.510 MN，结合部以上塔身平均顺风阻力却从 14.59 增至 36.73 kN。24 m/s 是高风速运行样本。')
add(3,'在预压和自重平衡后，每种构造保留 30 阶振型。组合先经历 30 s 风振，再持续施风并加入 EQ07 双水平地震动。下表比较起震后 248.995 s，风速单位为 m/s，位移、加速度为原构造 160 m 参考点水平合量峰值，法兰两列为全区保存帧等效应力峰值。')
z=cp(doc.tables[0]._tbl);ps[25]._p.addprevious(z);ta=Table(z,doc._body)
z.append(cp(ta.rows[-1]._tr))
for j,r in enumerate([['风速','位移 / m','加速度 / (m/s²)','原构造 / MPa','IR120 / MPa']]+[[s]+['%.3f'%resp(100,k,col)for col in ('U_m','Aa_m_s2','plate_MPa')]+['%.3f'%resp(120,k,'plate_MPa')]for k,s in [('09','9.344'),('15','15'),('19','19.202'),('24','24')]]):
    for c,value in zip(ta.rows[j].cells,r):
        p=c.paragraphs[0];fill(p,value);p.runs[0].font.size=Pt(10)
add(2,'结合部的受力与改进　图 5-12 至图 5-14')
add(3,'9.344 m/s 组合下，按整秒帧读取，法兰应力在 126 s 达峰，混凝土侧合弯矩和顶节第一主应力在 131 s 达峰。另取 48 个积分点按 0.05 s 检查，原构造选点峰值为 368.132 MPa，出现在 153.25 s。因此我分别给出全区保存帧与局部加密时程的结果。')
add(3,'同一组合下，加厚后全区保存帧峰值下降 6.20%，外缘峰值却增加 5.34%。两种厚度对应的名义屈服强度不同，名义峰值应力比未降低。结合部存在局部受力重新分布，不能仅凭内环应力降低认定整体安全裕量提高。')
add(3,'24 m/s 组合下，两侧合弯矩和法兰外缘应力在 143 s 同时达到整秒峰值，全法兰应力却早在 130 s 达到整秒峰值。外缘峰值随内环加厚从 150.958 升至 160.478 MPa。四档组合的名义峰值应力比均未降低，因此我将改进效果限定为降低内侧局部峰值。')
add(2,'地震作用的适用范围　表 5-15')
add(3,'地震输入沿用 EQ07，按 7 度罕遇研究情景的降阶模型首阶目标谱值定幅。在整塔原构造前四阶周期处，谱值高出目标约 15%～20%，在 0.40 s 处仅达目标的 40.38%。其余地震水准用单震扰动张量线性重建，未作为独立求解计数。本组对照不能替代场地多记录验算。')
r=doc.sections[0].footer.paragraphs[0].runs[0];r.text=r.text.replace('20 日','21 日').replace('R52-09','R52-12')
doc.save(out/'Advisor-Reply.docx')
