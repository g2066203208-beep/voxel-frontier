"""Produce a chapter-by-chapter reply to the December request. Keep calculation status separate from manuscript status."""
from pathlib import Path as P
from docx import Document
from docx.shared import Pt,Mm,RGBColor
from docx.oxml import OxmlElement as OX
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align
from docx.enum.table import WD_TABLE_ALIGNMENT as TA,WD_CELL_VERTICAL_ALIGNMENT as VA
from validate_december import save,sha,split
import json,math,re,sys,datetime
draft=sys.argv[1]
assert re.fullmatch(r'draft0[45]',draft)
home=P('../../thesis_20261228')
f=home/draft/'manuscript.json';man=json.loads(f.read_text('utf8'))
idx={};docrows=[]
data={x[0]:x[1:]for x in split('section_key.txt',4)}
assert len(data)==86
dates=['2027年1月7日','2026年12月29日','2027年1月2日','2027年1月5日','2027年1月7日','2027年1月底']
for i,c in enumerate(man['chapters'][1:7],1):
 bs=c['blocks']
 for j,b in enumerate(bs):
  k=b['kind']
  if k not in ('h2','h3'):continue
  sec,title=b['text'].split(maxsplit=1)
  assert sec in data and sec not in idx and sec.startswith(str(i)+'.')
  sub=[]
  for t in bs[j+1:]:
   if t['kind']in ('h2','h1')or k=='h3'and t['kind']=='h3':break
   if t['kind']=='text':sub.append(t['id'])
  assert sub,(sec,title)
  how,done,nextstep=data[sec]
  idx[sec]=dict(节号=sec,章节=title,方法=how,当前证据=done,待办或限制=nextstep,拟交日期=dates[i-1],章节标识=b['id'],首段标识=sub[0],末段标识=sub[-1])
assert list(idx)==list(data)
save('section_86.csv',list(idx.values()))
src=dict(title=man['title'],source=draft,source_sha256=sha(f),sections=len(idx),h2=sum(1 for x in idx if x.count('.')==1),h3=sum(1 for x in idx if x.count('.')==2),table_sha256=sha(P('section_86.csv')))
P('section_trace.json').write_text(json.dumps(src,indent=2,ensure_ascii=False)+'\n','utf-8')
D=Document()
D.core_properties.author='梁宇'
D.core_properties.title='12月讨论意见回复附件　论文分章分节进度与计划'
s=D.sections[0];s.page_width=Mm(210);s.page_height=Mm(297);s.top_margin=Mm(20);s.bottom_margin=Mm(18);s.left_margin=s.right_margin=Mm(17);s.header_distance=Mm(9);s.footer_distance=Mm(9)
navy='123F73';blue='0E5590';ink='1C354C';sub='486279';teal='086C71'
def fmt(p,before=0,after=0,ht=15):
 a=p.paragraph_format;a.space_before=Pt(before);a.space_after=Pt(after);a.line_spacing=Pt(ht)
 for x in ['widow_control','keep_with_next']:setattr(a,x,False)
 return p
def run(p,t,size=10,bold=False,col=ink,face='微软雅黑'):
 r=p.add_run(t);r.font.name='Arial';r.font.size=Pt(size);r.font.bold=bold;r.font.color.rgb=RGBColor.from_string(col)
 r._element.rPr.rFonts.set(qn('w:eastAsia'),face)
 return r
def par(t,size=10.5,bold=False,c=ink,before=0,after=5,ht=16):
 p=fmt(D.add_paragraph(),before,after,ht);run(p,t,size,bold,c);return p
def field(p,typ):
 f=OX('w:fldSimple');f.set(qn('w:instr'),typ);p._p.append(f)
a=fmt(s.header.paragraphs[0],ht=14);run(a,'武汉理工大学    土木工程与建筑学院',9,True,navy);run(a,'           硕士学位论文分节进度与计划                            2026 年 12 月',9,False,sub)
a=fmt(s.footer.paragraphs[0],ht=14);a.alignment=Align.CENTER;run(a,'梁宇     /     12 月讨论意见回复附件          ·          ',9,False,sub);field(a,'PAGE');run(a,'   /   ',9,False,sub);field(a,'NUMPAGES')
def tab(rows,widths,size=10.1,pad=70,h=14.8):
 t=D.add_table(rows=len(rows),cols=len(widths));t.autofit=False;t.alignment=TA.CENTER
 for j,mm in enumerate(widths):t.columns[j].width=Mm(mm)
 prop=t._tbl.tblPr;z=OX('w:tblCellMar')
 for key,w in [('top',pad),('bottom',pad),('left',92),('right',92)]:
  b=OX('w:'+key);b.set(qn('w:w'),str(w));b.set(qn('w:type'),'dxa');z.append(b)
 prop.append(z)
 for i,row in enumerate(rows):
  tr=t.rows[i];tr._tr.get_or_add_trPr().append(OX('w:cantSplit'))
  if not i:tr._tr.get_or_add_trPr().append(OX('w:tblHeader'))
  for j,v in enumerate(row):
   cl=t.cell(i,j);cl.width=Mm(widths[j]);cl.vertical_alignment=VA.CENTER
   bg=OX('w:shd');bg.set(qn('w:fill'),navy if i==0 else 'F0F5FA'if i%2 else 'FAFCFD');cl._tc.get_or_add_tcPr().append(bg)
   pieces=v if isinstance(v,list)else[v]
   for ii,tt in enumerate(pieces):
    pp=fmt(cl.add_paragraph()if ii else cl.paragraphs[0],ht=h)
    run(pp,tt,size,i==0 or j==0 or ii==1,'FFFFFF'if not i else navy if not j else teal if ii else ink)
 return t
pg=[
 (1,11,'从高塔整体响应追到钢混交界','12:52–15:25、28:03–33:20','老师提出要突出混合塔的结构特点，并把现有问题、研究内容和技术路线连起来。','第一章提出两个问题。控制塔顶位移的荷载是否也控制交界应力？法兰某处应力下降时，其他部位是否承担了更高需求？第四章回答前者，第五章用同条件对照回答后者。'),
 (12,21,'真实构造与有限元简化','15:27–16:42、33:20–38:00','我按实际进入计算的单元、连接及材料赋值说明模型。材料库中的名称不能证明已建相应构件。','109.2 m至112.0 m为混凝土顶节，112.0 m至112.1 m为原构造法兰，112.1 m至123.5 m为钢塔底节。钢混承托面和109.2 m处的混凝土水平缝应分开讨论。'),
 (22,27,'文献对照与模型检验','16:42–18:53','文献值、复现值和现用整机频率分别列示。原始精度留作核查，汇报主图采用简化显示。','文献与对应模型的首阶相对差约0.8%。原型复现与现用整机的构造和简化有所区别，这个相对差不适用于A100。第三、四阶的叶片主导运动也不能按塔身高阶弯曲命名。'),
 (28,35,'从区域风统计选取研究风况','21:31–23:32、38:48–40:34','区域风资料用于确定研究背景。另按参考机组状态选取运行与极端工况，不将扩展情景写作现场复现。','同一高度和平均时距下，5年一遇风速的两种分布估计值均为15.77 m/s，10年一遇为16.39和16.59 m/s。它们来自100 m高度的逐时风资料，不可直接充当轮毂十分钟设计风速。'),
 (36,44,'风荷载传递及地震情景','18:56–23:32、36:50–38:00','我区分风荷载生成、输入检查、原生结构计算和由原生结果重建的情景。各自的数量分开统计。','固定双轴的筛选条件由本文提出。三档罕遇组在首两阶周期处的两轴均谱比约为1.77。若要求两轴都在同一目标的0.8至1.2倍内，比值上限是1.5。整组同倍调幅不能改变两轴比值。'),
 (45,50,'重现期、机组状态与同步加载','23:32–28:03、36:50–38:00','我把单项超越概率、设计组合所用代表值和动力分析中的时程分别处理。','论文将20年作为统计示例。要说明地震到达时所处的风况，还需要相应时段的运行状态与条件概率。现有数据适合比较条件响应，尚不足以给出现场联合超越概率。'),
 (51,59,'单风与单震如何筛选控制工况','18:56–23:32、46:11–50:20','同一随机种子、同一偏航对或同一地震记录内作比较，保留位置和时刻，避免把不同分组混成一条风速规律。','在50 m/s的六对停驻风中，偏航角由−8°变为+8°后，机组绝对加速度的配对几何平均变化率为−25.40%，法兰截面弯矩增量为+32.06%。这两项指标对同一因素的变化方向相反。'),
 (60,64,'三类作用的沿高响应与控制时刻','12:52–15:25、23:32–28:03','按同一时间窗读取原生计算。每个高度独立取峰，曲线不对应同一时刻的受力形态。','11.4 m/s与D05组合下，72个节点环中最大绝对加速度出现在123.5 m和89.00 s，达到1.988 m/s²。塔顶环位移峰值为2.063 m，出现在93.50 s。法兰截面弯矩增量在59.25 s达峰。'),
 (65,73,'结合部传力与关键帧选择','12:52–15:25、28:03–30:30','把截面弯矩和两环转角与局部应力对照，分别检查整体变形、两侧应力、法兰分区及筋束。','在同一时间窗改变输入记录，D07中的塔顶环位移与交界弯矩在95.75 s共同达到保存帧峰值。D05中的34.25 s时差有明确的工况限制。展示云图前须先按每一指标的完整时程找峰。'),
 (74,84,'从局部需求检验改进效果','40:35–45:53、46:11–50:20','三类作用下都对照原构造与已有改进构造。板厚、预压和材料参数的作用分别解释。','内环加厚构造使全板等效应力峰值降低，外区却有升高。屈服参数对照减小了预压塑性应变峰值，但尚未证明能避免动力屈服。现阶段不确定最优结构，不将接触试算异常解释为真实开裂。'),
 (85,86,'结论边界、协作与下次讨论','50:28–52:24、12月26日补充','下表和时间安排是我的工作计划。实际发送、协作核对和会议时间以双方回执为准。','我拟负责汇总两人的问题清单和接口材料。交换数据前，先核对同一参考点、坐标与力矩正号，再检查单位、平衡初态、步长和时间轴。金宇辉的研究进展由本人确认后再并入汇报。')]
for page,(a,b,title,ts,intro,answer)in enumerate(pg,1):
 if page>1:D.add_page_break()
 keys=list(idx)[a-1:b];n=int(keys[0][0]);assert all(k.startswith(str(n)+'.')for k in keys)
 stamp='第'+str(n)+'章     '+keys[0]+' 至 '+keys[-1]+'      /      对应讨论 '+ts
 par(stamp,9.6,True,teal,0,3,15);par(title,18,True,navy,1,6,26);par(intro,10.5,False,ink,0,8,16.5)
 rows=[['节号与研究内容','做法与已有结果','待办或结论边界']]
 for k in keys:
  u=idx[k];rows.append([k+'  '+u['章节'],[u['方法'],u['当前证据']],u['待办或限制']])
 tab(rows,[49,76,51],10.45,113 if len(keys)<10 else 92,15.6)
 if page==3:
  par('一阶频率的三种口径',12,True,navy,10,5,18)
  tab([['来源','频率 / Hz','能说明的问题'],['何泽瑜学位论文表3-4','0.1361','文献中的数值模拟结果'],['原型复现模型','0.1372','与原文同基准比较'],['A100整机模型','0.1492','现用整机的动力特性']],[65,30,81])
 if page==6:
  par('年最大值独立平稳时的单项超越概率',12,True,navy,10,5,18)
  tab([['重现期','单年概率','20年内至少超越一次','计算式']]+[[f'{x}年',f'{100/x:.1f}%',f'{100*(1-(1-1/x)**20):.2f}%',f'1 − (1 − 1/{x})²⁰']for x in (5,10,20)],[32,38,59,47])
 if page==8:
  p=fmt(D.add_paragraph(),12,4,190);p.paragraph_format.line_spacing=1.0;p.alignment=Align.CENTER
  p.add_run().add_picture('tower_D05_profile.png',width=Mm(165))
  par('A100三步原生结果。震后104.995 s，按0.25 s和末帧取峰。弯矩为截面应力积分近似值。',9.0,False,sub,1,3,14)
 par('我的回复',11.5,True,navy,9,3,18);par(answer,10.5,False,ink,0,6,17)
 if page==11:
  par('拟交付时间和讨论事项',12,True,navy,6,5,18)
  tab([['时间','拟交付内容及困难处理'],['12月29日','核对模型与振型图，同步塔底标高、坐标和边界条件。'],['1月2日','对照荷载参数、机位资料和长周期适配。资料不足时明确研究假设。'],['1月5日','汇总沿高响应和控制样本，拟交换三向力与三向力矩时程。'],['1月7日','汇总原生图和加强效果。接触结果未通过时仅列问题与复核办法。'],['1月8日（拟）','讨论代表工况、分部位评价指标和局部验证范围。时间待老师确认。'],['1月底、2月','争取形成修改稿，再按教师反馈与学校安排核查全文及送审材料。']],[39,137],10.1,85,15)
  par('目前需讨论的困难',12,True,navy,9,4,18)
  par('长周期场址谱尚待核实，法兰外区应力仍需局部网格复核，接触模型在预压时已有异常开距。拟先处理初态平衡和边界传力，再确定哪些局部算例需要补充。',10.5,False,ink)
 par('拟交付节点    '+dates[n-1]+'      ·      时间由本人拟定，以上按已有证据说明进展。',9,False,sub,3,0,15)
assert sum(b-a+1 for a,b,*_ in pg)==86
D.save('Chapter_reply.docx')
print(src)
