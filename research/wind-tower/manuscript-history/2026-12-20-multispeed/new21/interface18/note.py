from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import csv,sys
p=Path(__file__).resolve().parent
pdfmetrics.registerFont(TTFont('CN',sys.argv[1] if len(sys.argv)>1 else 'simsun.ttc',subfontIndex=0))
d=canvas.Canvas(str(p/'Joint112.pdf'),pagesize=(595,842),invariant=1)
d.setTitle('112 m 钢混结合部 | 预压与自重平衡复核')
ink='#122e40';grey='#465c68';sea='#076963';accent='#9b4326'
def text(x,y,s,size=10.8,color=ink,align='left'):
 d.setFillColor(color);d.setFont('CN',size)
 width=pdfmetrics.stringWidth(s,'CN',size)
 assert (width<=x-35 if align=='right' else x+width<=562),(s,width)
 (d.drawRightString if align=='right' else d.drawString)(x,y,s)
def rule(y,color='#bccbd0',w=.55):
 d.setStrokeColor(color);d.setLineWidth(w);d.line(43,y,552,y)
def para(y,lines):
 for j,s in enumerate(lines):text(43,y-17*j,s)
def section(y,name):
 text(43,y,name,13,sea);rule(y-9)
def box(y,ht):
 d.setFillColor('#eaf3f2');d.rect(43,y,509,ht,fill=1,stroke=0)
def table(y,title,rows):
 xx=[50,287,405,544]
 box(y-9,24)
 for k,row in enumerate([title]+rows):
  for i,val in enumerate(row):
   text(xx[i],y-24*k,val,10.5,ink if k==0 else (sea if i==3 else grey),'right' if i else 'left')
  rule(y-9-24*k)
with (p/'equilibria.csv').open(encoding='utf8')as stream:
 values={(r['case'],r['step']):float(r['outer138_MPa']) for r in csv.DictReader(stream)}
def row(name,a,b,step):
 x=values[a,step];y=values[b,step]
 return [name,'%.4f'%x,'%.4f'%y,'%.4f'%(x-y)]
text(43,795,'钢—混凝土混合式风力机塔筒    /    第五章计算补充',10,sea)
text(552,795,'局部静力分析     01 / 01',9,grey,'right')
rule(784,sea,1.2)
text(43,748,'112 m 钢混结合部的初始受力与绑定顺序',20)
text(43,724,'法兰内环由 100 mm 加厚至 120 mm，混凝土顶节外层的拉应力如何变化？',11,grey)
box(648,54)
text(54,681,'两种绑定顺序下，138 号单元的轴向拉应力均降低。',13.1,sea)
text(54,661,'重力末态的降幅从 0.5166 变为 0.3563 MPa，相差 31.0%。降幅对界面离散方式敏感。',10.7)
section(620,'01   计算方法与基准核对')
para(590,['从两套整塔模型读取 109.20 m 和 123.50 m 截面共 192 个节点的三向位移，按保存时刻分段',
'线性插值。保留 36 束全长预应力筋及 108 条上端约束方程。先平衡 1 280 MPa 初始筋应力，',
'再施加自重。每种厚度各取原绑定顺序及交换顺序两例，共 4 个 Abaqus/Standard 静力作业。',
'原顺序下，重力末态两种厚度的混凝土应力分量与整塔逐点对照，最大绝对差小于 0.0012 MPa。'])
section(499,'02   顶节外层轴向应力对照')
text(43,469,'高程 111.65 m，方位角 -48.75°，第 31 节第 138 号单元积分点 1。拉为正，单位为 MPa。',10.3,grey)
table(438,['平衡阶段及从面','100 mm','120 mm','加厚前减加厚后'],[
 row('预压末态，混凝土从面','B100','B120','P'),row('预压末态，法兰从面','R100','R120','P'),
 row('重力末态，混凝土从面','B100','B120','G'),row('重力末态，法兰从面','R100','R120','G')])
text(43,309,'差值以未舍入数据计算。比较同一积分点的轴向正应力，未将不同位置的主应力极值相减。',9.7,grey)
section(275,'03   对第五章结论的影响')
para(246,['固定各厚度的截面位移后，交换绑定主从面使重力末态的外层拉应力分别降低 0.8001 和',
'0.6399 MPa。两者均大于原绑定顺序下的加厚降幅。外层受拉在预压末态已经出现，故应',
'同时报告改进效果对界面处理的敏感性。原模型的初态差占比仅适用于原有网格和绑定条件。',
'本次没有改变接触本构，没有施加风或地震。两侧仍为绑定，不能据此判定张开、滑移、开裂',
'或承载力。交换主从面也不能替代网格收敛分析。'])
rule(131)
text(43,111,'复核依据    equilibria.csv  /  checks.csv  /  sensitivity.csv  /  source.json',9.4,grey)
text(43,90,'每项作业保留 INP、ODB、STA、DAT、MSG 及提取的材料点结果。原整塔作业未重复求解。',9.5,grey)
text(43,54,'研究记录    GitHub Issue #52    ·    interface18',9,sea)
d.showPage();d.save()