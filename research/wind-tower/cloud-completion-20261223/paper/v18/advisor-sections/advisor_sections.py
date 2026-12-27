"""Build the meeting supplement (2026-12-27).
Use bundled Python and python-docx. Run --build to read the chapter files, or
--snapshot to draw the same Word file from sections_all.json alone.
Use --render in a separate local Windows Python with pywin32 and WPS.
Use --check with bundled pypdf, pdfplumber and Poppler. No FE or network access.
"""
import sys,os,json,re,hashlib,shutil,subprocess,zipfile
from collections import Counter
from pathlib import Path as P
D=P(__file__).resolve().parent;R=D.parent;V=R.parent;W=V.parent
assert __debug__ and D.drive.upper()=='D:'
os.chdir(D)
sys.dont_write_bytecode=True
os.environ.update(TEMP=str(D),TMP=str(D),TMPDIR=str(D),PYTHONDONTWRITEBYTECODE='1',MPLCONFIGDIR=str(D))
stem='梁宇_论文逐章逐节工作汇报_20261227'
DOC=D/(stem+'.docx'); PDF=D/(stem+'.pdf');SNAP=D/'sections_all.json'
load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,j):p.write_text(json.dumps(j,ensure_ascii=False,indent=2),encoding='utf8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def norm(t):return re.sub(r'\s+','',str(t))
def prep():
 f={1:R/'review_preview.json',2:R/'condensed/chapter02.json',3:R/'condensed/chapter03.json',4:V/'ch4_revision/window_check/chapter04_updated.json',5:V/'ch5_revision/integrated/chapter05.json',6:R/'review_preview.json'}
 src=[R/'condensed/sections23.json',V/'ch4_revision/window_check/sections4.json',V/'ch5_revision/integrated/sections5.json']
 memo=V/'meeting_data.json';notes=W/'advisory_audit_20261227/ADVISOR_REQUIREMENTS_MASTER.md'
 source={str(p.relative_to(W)).replace('\\','/'):sha(p)for p in [*f.values(),*src,memo,notes]}
 c={i:(load(p)['chapters'][i] if i in (1,6) else load(p))['blocks'] for i,p in f.items()}
 c[6]=c[6][:next(i for i,t in enumerate(c[6])if t.get('text','')=='参考文献')]
 headings={i:[x for x in c[i]if x['kind'] in ('h1','h2','h3')]for i in c}
 assert [len(h)for h in headings.values()]==[12,17,24,14,19,3]
 assertions=[('4','21个条件中，参考点位移和绝对加速度各有17个'),('4','248.995s的单风响应'),('5','25条时程原始保存帧中'),('5','21.50s'),('5','13.89%和7.37%'),('5','37.08%')]
 for i,assertion in assertions:assert assertion in norm(''.join(x.get('text','')for x in c[int(i)])),assertion
 rows={d['id']:d for p in src for d in load(p)}
 assert len(rows)==74
 intro=[
 ('为什么要从整塔动力响应追踪到钢混交界？','结合高塔几何变化和两类荷载的作用路径提出问题','选取整塔响应与交界传力作为两条相互衔接的研究内容','结论针对本文参考机组及其构造'),
 ('高塔沿高度变化的截面对评价指标有何影响？','对照塔顶变形和钢混过渡处的内力需求','研究对象为10 MW参考机组与158 m混合塔筒','需要同时观察塔顶、基底及钢混交界'),
 ('现有文献可以支撑哪些建模和比较方法？','按模型、单风、单震、组合及连接研究归类','区分整体动力模型、局部受力模型和各自验证手段','比较时交代塔高、机组与连接假定'),
 ('为何整机建模需要保留叶片及预压？','对比集中质量、转动惯量与柔性叶片模型','首阶对照和含叶片整机的振型辨识分别开展','不得将不同质量分布下的频差只归于刚度'),
 ('运行风如何转化为作用在塔筒上的荷载？','对照风轮气动力和沿塔高分布风阻的处理','分别传递风轮六分量及分段风阻','给定气动力时程不反映震致气动反馈'),
 ('地面加速度峰值能否代表高塔响应？','结合长周期谱、输入方向和参与振型分析','选用双水平地震动，同时考察变形和内力','频谱和持时不同的记录须分别核对'),
 ('如何识别风与地震共同作用的影响？','区分耦合分析和给定荷载下的时程分析','在同一基态比较单风、单震及同步加载','核对风机运行状态及地震起始时刻'),
 ('结合部应包括哪些相邻构件？','比较钢混过渡法兰和混凝土变截面研究','保留钢塔底节、法兰内外区和混凝土顶节','混凝土几何转换段的结论不能直接移用'),
 ('现有结论用于本参考塔时仍有哪些疑问？','从模型验证、组合峰值和局部应力三方面归纳','明确振型归属、峰值错时和应力转移三个问题','实测资料与数值模拟结果分开说明'),
 ('各章如何共同回答交界受力问题？','先检验模型与荷载，再筛选整体和局部控制时刻','第四章定位控制工况，第五章评价传力及改进','保留相同的坐标、初态及观测时窗'),
 ('比较哪些量才能判断构造改进效果？','并列位移、加速度、截面内力、应力和筋力','设置内环加厚与同几何屈服参数两类对照','分别说明构造联动和材料假定的影响'),
 ('如何将整塔工况引入局部受力分析？','由各指标的峰值时刻回查同帧截面和构件应力','以同帧传力解释局部响应，以逐帧极值比较方案','复核各模型之间的荷载及边界可比性')]
 close=[
 ('整塔需求与局部应力由同一工况控制吗？','分别核对三类荷载的峰值、峰时及相邻构件受力','控制风样随指标改变，内环加厚后外区应力仍可能增大','结论限于既有构造及输入范围'),
 ('运行风与地震同步作用时，哪些量超过单项峰值？','逐对比较21个相同时窗内的组合峰值和两个单项峰值','160 m参考点位移和绝对加速度各有17项高于两个单项峰值','两项分别计数，不能解释为联合超越概率'),
 ('哪些证据仍不足以判断实际破坏？','分开核查场地谱、加速度取样和局部边界传力','确定先核实配筋及连接，再验证局部模型的初始平衡','局部模型验证通过后再判断开裂、滑移及新增塑性')]
 for i,values in [(1,intro),(6,close)]:
  for h,(q,m,a,n) in zip(headings[i],values):rows[h['id']]=dict(id=h['id'],section=h['text'],question=q,method=m,result=a,remaining=n)
 assert len(rows)==89
 allrows=[]
 for i,items in headings.items():
  for h in items:
   d=rows[h['id']]
   assert d['section']==h['text'],(d['id'],d['section'],h['text'])
   d.update(chapter=i,level=h['kind'])
   for key in ['method','result','remaining']:d[key]=d[key].rstrip('。')
   if not d['question'].endswith('？'):d['question']+='？'
   allrows.append(d)
   if h['id']=='b0794':
    allrows.append(dict(id='supplement-6-1-framecheck',chapter=6,level='paragraph',parent='b0794',section='6.1 选帧检验（续）',question='局部转角可以代替逐帧应力检索吗？',method='核对25条时程的转角梯度、法兰弯矩及部件应力峰时',result='25条的转角梯度模与法兰弯矩增量模均同帧达峰，但R01钢侧和混凝土侧仍漏峰',remaining='转角只辅助选图，各部件仍须分别逐帧取峰'))
 assert len(allrows)==90
 # Concise, semantically equivalent table wording for the meeting.
 entries={i:[r for r in allrows if r['chapter']==i] for i in headings}
 def amend(i,j,**updates):entries[i][j].update(updates)
 amend(2,2,method='由节点反算35节塔段顶面标高、外径和壁厚',result='钢塔尺寸按外径解释，35节几何数据均与所列表值相符')
 amend(2,4,result='底部两节混凝土为C70，其余为C65。钢筒和法兰均为Q355')
 amend(2,9,result='机组155个集中质量单元合计约676.73 t')
 amend(2,12,result='A100反力与自重相差约2.17 N，筋束合力为48.901 MN')
 amend(3,3,method='对21年ERA5资料插值，由10 m和100 m风速推求风切变指数')
 amend(3,9,remaining='气动荷载不含机组自重和结构惯性，防止重复施加')
 amend(3,12,result='额定两组塔身荷载分配后合力矩最大残差为0.002119 N·m')
 amend(3,13,result='40和50 m/s共15条动力时程，56和70 m/s共4项静力扰动')
 amend(3,18,result='组合输入保留带符号的荷载分量、起震时刻及起震前风荷载历史')
 amend(3,19,result='5、10、20年一遇风速在20年内至少超越一次的概率为98.85%、87.84%、64.15%')
 amend(3,21,result='11.4 m/s与D05的原生同窗长度为104.995 s')
 amend(3,22,method='对历史组合与同一单震作同步差分，恢复额定单风，核对重叠窗')
 amend(4,3,result='11.4 m/s下极端湍流使弯矩峰值均值升11.04%，总均方根降8.06%')
 amend(4,4,method='比较50 m/s下六个风场的±8°偏航，逐次剔除一个风场复核')
 amend(4,6,result='九组旋转中位谱均满足研究筛选线，两固定方向同时满足的仅四组')
 amend(4,7,method='对照八度罕遇组的地面峰值和首阶周期谱值，逐次剔除一条记录',result='R06地面加速度峰值最大，R05控制机组位移。剔除R05后位移峰值均值降39.43%')
 amend(4,9,result='11.4 m/s与D05组合的机组位移峰值为2.115 m，两个单项峰值之和为2.718 m')
 amend(4,10,method='用D05三步原生结果核对叠加，恢复长时程后重建三档风与七条记录的组合')
 amend(4,11,method='用15条风样和七条记录改变方向与起震时刻，重建2940个不同条件')
 amend(5,0,question='整体控制时刻能否代表结合部需求，构造调整如何影响各部件？')
 amend(5,3,result='运行风与D05组合的结合部弯矩增量较塔顶位移早34.25 s达峰')
 amend(5,4,result='14.3 m标距下标定系数为395.33 GN·m²，较弹性估计高6.40%')
 amend(5,5,method='保留最大塔顶位移帧，再按基础反力矩或转角梯度取第二帧',result='50 m/s六个风场中钢侧与混凝土侧的低估率中位数均降至零')
 amend(5,7,result='六处控制点的扰动分量叠加最大绝对差为6.50 Pa')
 amend(5,9,result='组合93.50 s时两束筋应力较单风约增减13 MPa')
 amend(5,11,method='以1280 MPa为基准上下扰动1%，作无量纲中心差分')
 amend(5,15,method='固定板厚，对照315 MPa与360 MPa屈服输入',result='预压塑性应变峰值下降37.08%，三类作用下内区应力与屈服输入之比仍超1')
 amend(5,16,result='第1风场外区应力交互差为−0.587 MPa，第2风场仅负偏航成对',remaining='第2风场正8°偏航改进构造仅完成输入检查')
 amend(5,17,result='加厚增加约1224 kg钢材，同厚度提高屈服输入减轻预压塑性')
 # Stand-alone evidence tables supplement only the shorter groups.
 tbl={x['id']:x['rows']for i in (2,3,4,5) for x in c[i] if x['kind']=='table'}
 tab4=tbl['v18-ch4-063'];assert len(tab4)==22
 peakRows=[['160 m参考点及法兰监测量','记录','风速 / (m/s)','组合峰值']]
 for j,(label,unit)in enumerate([('机组水平位移','m'),('机组绝对加速度','m/s²'),('法兰内区等效应力','MPa'),('法兰外区等效应力','MPa')],2):
  peak=max(tab4[1:],key=lambda r:float(r[j]));assert peak[0]=='D07'
  peakRows.append([label,peak[0],peak[1],peak[j]+' '+unit])
 modeRows=[['评价量','输出间隔 / s','单风 / %','单震 / %','组合 / %']]+tbl['r53-model-tab'][1:]
 sensRows=[['控制量','1267.2 MPa','1280 MPa','1292.8 MPa','灵敏度']]+tbl['v18-ch5-064'][1:]
 for k,q in enumerate(['预压末法兰塑性应变峰值 / 10⁻³','重力平衡后筋束合力 / MN','组合单束应力峰值 / MPa','组合混凝土顶节主拉应力 / MPa','组合钢塔底节等效应力 / MPa','组合塔顶环位移峰值 / m'],1):sensRows[k][0]=q
 assert len(sensRows)==7
 typ=load(memo)
 data={'subject':typ['subject'],'title':'论文逐章逐节工作汇报','author':'梁宇','as_of':'2026-12-27','rows':allrows,'headings':dict(Counter(x['level']for x in allrows)),
       'plan':typ['plan'],'support':{'mode':modeRows,'peaks':peakRows,'sensitivity':sensRows},'sources':source}
 write(SNAP,data)
 return data

def word(data):
 from docx import Document
 from docx.shared import Mm,Pt,RGBColor
 from docx.oxml import OxmlElement as O
 from docx.oxml.ns import qn
 from docx.enum.text import WD_ALIGN_PARAGRAPH as A,WD_TAB_ALIGNMENT
 from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
 doc=Document()
 d=doc.core_properties;d.author=data['author'];d.title=data['title'];d.subject=data['subject'];d.keywords='硕士学位论文，钢混混合塔筒，研究进展，逐节汇报'
 s=doc.sections[0];s.page_width=Mm(210);s.page_height=Mm(297)
 s.left_margin=Mm(17);s.right_margin=Mm(17);s.top_margin=Mm(20);s.bottom_margin=Mm(18);s.header_distance=Mm(9.5);s.footer_distance=Mm(9.5)
 navy='153F6C';gray='445D73';ink='172639';tint='E0EBF5';white='FFFFFF'
 for key in ['Header','Footer','Normal','Heading 1','Heading 2','Title']:
  st=doc.styles[key];st.font.name='Times New Roman';st.font.size=Pt(10.5)
  rf=st.element.get_or_add_rPr().rFonts
  for j in ('asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme'):rf.attrib.pop(qn('w:'+j),None)
  rf.set(qn('w:eastAsia'),'宋体')
  st.paragraph_format.tab_stops.clear_all()
  for k in st.element.xpath('./w:pPr/w:pBdr'):k.getparent().remove(k)
 def el(k,**kw):
  e=O('w:'+k)
  for key,a in kw.items():e.set(qn('w:'+key),str(a))
  return e
 def font(run,sz,col=ink,b=False,cn=None):
  run.bold=b;run.font.size=Pt(sz);run.font.name='Times New Roman';run.font.color.rgb=RGBColor.from_string(col)
  rf=run._element.get_or_add_rPr().rFonts
  rf.set(qn('w:eastAsia'),cn or ('黑体'if b else '宋体'))
  for k in ('ascii','hAnsi','cs'):rf.set(qn('w:'+k),'Times New Roman')
  return run
 def fmt(p,line=16,bef=0,aft=0,align=A.LEFT):
  p.alignment=align;pf=p.paragraph_format;pf.line_spacing=Pt(line)
  pf.space_before=Pt(bef);pf.space_after=Pt(aft);pf.first_line_indent=Pt(0)
  pf.keep_together=False;pf.keep_with_next=False;pf.widow_control=False
  z=p._p.get_or_add_pPr()
  for k in ('snapToGrid','autoSpaceDE','autoSpaceDN'):z.append(el(k,val=0))
  return p
 def put(t,size=11.5,line=18,col=ink,b=False,bef=0,aft=0,style=None,cn=None):
  p=fmt(doc.add_paragraph(style=style),line,bef,aft)
  font(p.add_run(t),size,col,b,cn)
  return p
 def edge(p,k):
  tr=el('pBdr');tr.append(el(k,val='single',sz=6,space=4,color='879DB2'));p._p.get_or_add_pPr().append(tr)
 def field(p,name):
  f=el('fldSimple',instr=name)
  p._p.append(f)
 def title(t,first=False):
  p=put(t,18,27,navy,True,0,5,'Title'if first else 'Heading 1')
  if not first:p.paragraph_format.page_break_before=True
  p.paragraph_format.keep_with_next=True
 def sub(t):
  p=put(t,13,20,navy,True,8,3,'Heading 2');p.paragraph_format.keep_with_next=True
 def note(text):put(text,10.5,16,gray,False,4,1)
 def lead(text):put(text,11.5,18,ink,False,0,7)
 h=fmt(s.header.paragraphs[0],14);h.paragraph_format.tab_stops.add_tab_stop(Mm(176),WD_TAB_ALIGNMENT.RIGHT)
 font(h.add_run('武汉理工大学　土木工程与建筑学院'),9,gray)
 font(h.add_run('\t硕士学位论文阶段汇报附件　2026 年 12 月'),9,gray);edge(h,'bottom')
 f=fmt(s.footer.paragraphs[0],14);f.paragraph_format.tab_stops.add_tab_stop(Mm(176),WD_TAB_ALIGNMENT.RIGHT)
 font(f.add_run('梁宇　钢混混合塔筒研究进展与讨论安排'),9,gray)
 font(f.add_run('\t第 '),9,gray);field(f,'PAGE');font(f.add_run(' 页　共 '),9,gray);field(f,'NUMPAGES');font(f.add_run(' 页'),9,gray)
 edge(f,'top')
 def make_table(rows,widths,size=10,line=14.8,pad=4,levels=None,nums=False):
  assert abs(sum(widths)-176)<.01 and all(len(k)==len(widths)for k in rows)
  t=doc.add_table(rows=len(rows),cols=len(widths));t.autofit=False;t.alignment=WD_TABLE_ALIGNMENT.CENTER
  pr=t._tbl.tblPr;pr.find(qn('w:tblW')).set(qn('w:w'),str(round(176*1440/25.4)));pr.find(qn('w:tblW')).set(qn('w:type'),'dxa')
  borders=el('tblBorders')
  for k in ('top','bottom','left','right','insideH','insideV'):
   if k=='bottom':borders.append(el(k,val='single',sz=5,color='8AA0B6'))
   elif k in ('insideV','insideH'):borders.append(el(k,val='single',sz=3,color='D8E3EF'))
   else:borders.append(el(k,val='nil'))
  pr.append(borders)
  mar=el('tblCellMar')
  for k in ['left','right','top','bottom']:mar.append(el(k,type='dxa',w=65 if k in ('left','right')else 0))
  pr.append(mar)
  for j,w in enumerate(widths):t.columns[j].width=Mm(w)
  for i,row in enumerate(t.rows):
   h=i==0;tr=row._tr.get_or_add_trPr();tr.append(el('cantSplit'))
   if h:tr.append(el('tblHeader'))
   lvl=levels[i-1]if levels and i else None
   for j,cell in enumerate(row.cells):
    cell.width=Mm(widths[j]);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
    color=tint if h else ('EDF4FA' if lvl=='h1' else ('F5F8FB' if i%2==0 else white))
    cell._tc.get_or_add_tcPr().append(el('shd',fill=color))
    p=fmt(cell.paragraphs[0],line,3.5 if h else pad,3.5 if h else pad,A.RIGHT if nums and j>0 else A.LEFT)
    if h:p.paragraph_format.keep_with_next=True
    a=rows[i][j]
    if levels and j==0 and i:
     no,sep,txt=a.partition(' ')
     if lvl=='h1':font(p.add_run(no+'\n'+txt),size,navy,True)
     else:
      font(p.add_run(no+'\n'),size,navy,True)
      font(p.add_run(txt),size,navy,lvl=='h2',cn='黑体' if lvl=='h2' else '宋体')
    else:font(p.add_run(a),size if not h else max(size,10),navy if h or not j else ink,h)
  return t
 grouped={i:[x for x in data['rows']if x['chapter']==i] for i in range(1,7)}
 used=[]
 def sect(i,l=0,u=None,size=10,line=14.5,pad=4.5):
  rs=grouped[i][l:u];used.extend([r['id']for r in rs])
  cols=['论文目录','研究问题','具体做法','已有结果或取值','待核事项及适用范围']
  vals=[[r[k]for k in ('section','question','method','result','remaining')] for r in rs]
  make_table([cols]+vals,[30,31.5,36,42.5,36],size,line,pad,[r['level']for r in rs])
 title(data['title'],True)
 put('汇报人　梁宇　　　2026 年 12 月 27 日',10.8,17,gray,False,0,2)
 put('《'+data['subject']+'》',11.5,18,navy,False,0,6)
 lead('两位老师好！按上次讨论中逐章、逐节说明工作的要求，我把各节的问题、做法、结果和待核事项列在同一行。此次请老师重点指导代表荷载的选择、钢混交界的控制指标和局部验证范围。')
 sub('上次讨论意见与落实位置')
 make_table([['讨论时间','老师意见要点','本次汇报位置及处理'],
 ['12:52–15:25','突出高塔整体响应和钢混连接特点','第 1、4、5 章沿塔高追踪内力，并比较钢塔底节、法兰与混凝土顶节。'],
 ['15:27–18:53','交代模型构造和前四阶振型','第 2 章核对文献首阶模拟值，结合机组和塔顶相对运动辨识本模型四阶振型。'],
 ['18:56–28:03','增加风速及地震强度，说明组合依据','第 3 章区分烈度、水准和时间概率。第 4 章用同一时间窗对照三类响应。'],
 ['40:35–45:53','查找薄弱部位，评价构造及材料调整','第 5 章核对预压、网格和应力转移。第 6 章说明结论与验证范围。'],
 ['50:28–52:24','记录意见、逐节说明工作，准备讨论','后附六章逐节表。本人负责汇总进度、协作事项及困难，拟提前在群内发出。']],[29,46,101],10.3,14.8,4)
 note('时间取自 12 月讨论转录，意见为概括。协作与排期另按会后补充要求列出，下列日期均为拟议。')
 sub('我负责的工作与协同安排')
 make_table([['拟定时间','安排与待交材料'],
 ['12 月 29 日前','由我牵头与金宇辉核对塔底标高、坐标、力矩正号和基础边界。我另行复核塔筒构造与模态图。'],
 ['1 月 2 日前','核实长周期谱假定、风机运行状态与组合依据，列明尚缺的机位场地资料。'],
 ['1 月 5 日前','整理分指标控制工况。拟与金宇辉交换同一参考点的三向力和三向力矩时程，校核单位、初态和时间轴。'],
 ['1 月 7 日前','整理钢混交界同帧云图、构造及材料对照，汇总双方困难并提前发出讨论材料。'],
 ['拟于 1 月 8 日','拟请两位老师指导代表工况、各部位控制指标和局部验证范围。具体时间以两位老师回复为准。'],
 ['1 月 9 日至 2 月','先核对局部模型的初态和传力。争取 1 月底形成完整修改稿，2 月核对全文和送审格式，拟每两周汇报。']],[34,142],10.4,15,4)
 note('以上日期跨 2026 年 12 月至 2027 年 2 月。当前困难在于缺少机位场地资料，局部峰值对网格敏感，绑定接缝无法反映真实的开口和滑移。')
 title('第一章　研究问题和文献依据')
 lead('从塔顶到钢混交界，风轮推力与地震惯性力的传递路径不同。比较构造方案时，需先查明各部位在何种荷载、哪个时刻出现较大需求。')
 sect(1,size=9.5,line=13.6,pad=3.6)
 note('文献分工见论文表 1-1。塔筒几何及首阶模拟参照何泽瑜的研究，机组参数采用 DTU 10 MW 公开参考风机。连接受力另与 Dong 等及 Wang 等的混塔研究比较。')
 title('第二章　从实际构造到整机模型')
 lead('原构造 A100 的混凝土段高 112 m，其上依次为 0.10 m 过渡法兰和 45.90 m 钢筒。以下区分参考构造中已有的构件和本次计算实际离散的构件。')
 sect(2,0,11,size=9.5,line=13.7,pad=3.8)
 note('见论文表 2-2 至表 2-5。按每束 1120 mm²、36 束及 1280 MPa 初始应力，名义张拉力合计 51.6096 MN。A100 重力平衡末态合力为 48.901 MN，后续分析沿用该初态。')
 title('第二章　平衡、振型与取样检验')
 lead('文献首阶模拟值为 0.1361 Hz，原型复现模型为 0.1372 Hz。A100 前四阶频率依次为 0.1492、0.1497、0.5257 和 0.5745 Hz。两种模型的上部质量分布、预压和接缝假定不同。')
 sect(2,11,size=10.5,line=15,pad=4.8)
 sub('同一输出时刻，保留 90 阶相对 30 阶的峰值变化率')
 make_table(data['support']['mode'],[65,31,26,26,28],10.3,15.5,4,nums=True)
 note('据论文表 2-8。单风采用 11.4 m/s 正常湍流，单震采用七度设防候选记录 D05。三类动力工况的结构积分步长均为 0.005 s。正值表示 90 阶结果较大。')
 put('单震算例在 123.5 m 处的加速度峰值随模态阶数增加而上升 10.85%。固定为 90 阶后，把取样间隔从 0.25 s 缩短到 0.005 s，峰值又由 2.0546 增至 2.7341 m/s²。两个检验分别针对模态截断和时间取样。',11,17.5,ink,False,6,0)
 title('第三章　运行风速和湍流样本的选取')
 lead('区域气象资料用于选取有代表性的运行风速，机组等级和运行状态用于设定风场。两者的统计高度、时间尺度和用途分别说明。')
 sect(3,0,9,size=10,line=14.8,pad=5.4)
 note('据论文第 3.2.2 节，100 m 高度年最大风速按广义极值分布拟合的 5 年、10 年和 20 年一遇风速为 15.77、16.39 和 16.91 m/s。三档运行风另按轮毂高度风速和机组额定点选取。')
 title('第三章　荷载传递和双水平地震动')
 lead('从风轮与塔身的同步外力入手，逐时核对合力和力矩。地震输入则按设防烈度、地震水准和双水平记录分别编号。')
 sect(3,9,18,size=10,line=14.7,pad=5.2)
 note('研究用地震动共 21 对记录、14 个事件。每一水准内，同一记录采用三个调幅系数。两固定方向均满足 20% 研究筛选线的为六、七、八度多遇和七度设防四组，详见论文表 3-6 至表 3-8。')
 title('第三章　组合依据、起震时间及比较时窗')
 lead('先问什么样的风与地震可能同时出现，再问给定两条时程同时作用时结构怎样响应。前者依赖时间尺度和统计假定，后者需要逐时保留有符号的力和基底运动。')
 sect(3,18,size=10,line=14.3,pad=3.9)
 sub('三档运行风与七条记录如何形成 21 个完整配对')
 make_table([['对照项目','实际处理','可复查的时间或条件'],
 ['原生三步','11.4 m/s 风作用 30 s 后引入 D05。','共同观察窗为起震后 104.995 s，直接保留原生结果。'],
 ['较长记录','D01、D03、D04 超过额定单风原生步的可用时长。','三条记录分别需要 111.845、106.335、209.995 s。'],
 ['恢复单风','同一基态下，历史组合步 C11 减去对应单震步 E07 的同步扰动。','恢复 248.995 s 的额定单风响应，逐分量核对原生重叠时间窗。'],
 ['重建与复核','按每条记录完整持时加入新地震项。','既有 18 项的五个指标峰时与峰值位置均一致，另补齐三项。']],[32,70,74],10.5,15,3.5)
 note('据论文第 4.4.1 节。恢复的额定风响应仅在相同线性系统内使用。分离历史地震项后，未将该历史记录作为第八条七度设防记录。')
 title('第四章　单风和单震的控制工况')
 lead('在单独作用下，比较塔顶变形、机组加速度、结合部弯矩与筋力各自对应的风况和地震记录，为组合分析保留多组候选。')
 sect(4,0,9,size=10,line=14.2,pad=3.8)
 note('R01 至 R07 是八度罕遇候选组中的七条记录。R05 代表较大的侧移需求，R03 用于核对首阶周期处接近目标谱的样本。')
 title('第四章　组合效应及控制工况的选择')
 lead('比较三档运行风和七条七度设防记录时，各指标在同窗内独立取峰。停驻组合另改变地震输入方向和起震时刻，比较相同风样下的响应差异。')
 sect(4,9,size=10,line=14.8,pad=4.4)
 sub('同一地震记录下，位移、加速度和法兰应力由不同风样控制')
 make_table(data['support']['peaks'],[69,25,37,45],10.5,15.5,4,nums=True)
 note('据论文表 4-8 对 21 个配对条件逐列取最大值。位移与加速度取 160 m 的机组参考点。法兰数值限于 48 个共同监测积分点，不能代替完整场的峰值。')
 put('D07 对应表中四个最大值，但逐条固定地震记录比较风样时，有三条记录的最大位移出现在 9.344 m/s，另四条出现在 11.4 m/s。七条记录的最大加速度均出现在 19.202 m/s。这里的排序还受风场实现和机组状态影响。',11,17.5,ink,False,6,0)
 title('第五章　从整塔变形追踪到交界传力')
 lead('在同一时刻核对钢塔底节、过渡法兰和混凝土顶节的弯矩方向与应力分布。为判断代表性云图会遗漏哪些峰值，再用全时程结果逐项检查选帧效果。')
 sect(5,0,6,size=10.5,line=15,pad=4.5)
 sub('为什么转角可以帮助选图，却不能代替逐帧检索')
 make_table([['检验对象','在同一记录内比较','观察结果'],
 ['25 条时程','以 109.2 m 和 123.5 m 两个取样环计算平均转角梯度。','转角梯度模与法兰中层弯矩增量模均在同一保存帧达到峰值。'],
 ['R02 单震','保留塔顶位移最大帧，分别用基础反力矩或两环转角梯度确定第二帧。','前者低估钢侧 45.68%、混凝土侧 34.66%。后者捕获两侧应力峰值。'],
 ['R01 单震','钢侧和混凝土侧应力在 21.50 s 达峰，两种规则均选到 22.50 s 和 24.50 s。','两种方法都漏掉较早的应力峰值。钢侧低估 13.89%，混凝土侧低估 7.37%。']],[30,73,73],10.4,15,3.8)
 note('据论文第 5.1.3 和 5.1.4 节。25 条时程包括 15 条停驻风、7 条八度罕遇候选单震及运行风与 D05 配套的 3 条时程。保存帧同峰不说明转角可以精确恢复任意时刻的弯矩分量。')
 title('第五章　钢混交界受力与预压敏感性')
 lead('将预压、重力平衡和后续动力扰动分开检查。针对局部峰值，同时改变预压力或网格会混淆原因，以下分别进行比较。')
 sect(5,6,13,size=10,line=14.2,pad=4)
 sub('固定网格后，初始预应力上下改变 1% 的影响')
 make_table(data['support']['sensitivity'],[65,29,27,29,26],10,14.4,2.4,nums=True)
 note('据论文表 5-6，组合采用 11.4 m/s 正常湍流风和 D05。灵敏度为响应相对变化对预应力相对变化的中心差分近似，依据未舍入的响应计算。数值仅适用于该基准点附近。')
 title('第五、六章　构造改进、主要结论与待核问题')
 lead('IR120 将法兰内环由 100 mm 加厚至 120 mm。N100 保持原厚度，按 Q420N 钢板相应厚度档调整屈服参数。两者分别检查构造联动和材料参数对预压及后续受力的影响。')
 sect(5,13,size=9.5,line=13.3,pad=3.2)
 sub('第六章　从研究结果到适用范围')
 sect(6,size=9.5,line=13.3,pad=3.2)
 note('拟请两位老师讨论，是否先以同帧合力和变形验证局部模型，再针对法兰外区、钢塔底节和混凝土顶缘检查屈服、受拉开裂及界面状态。')
 assert used==[r['id']for r in data['rows']]
 doc.save(DOC)
 print('Word',DOC.name,len(used),'rows',DOC.stat().st_size)

def render():
 import win32com.client as wc,pythoncom
 assert DOC.is_file()
 folder=D/'tmp'/sha(DOC)[:12];folder.mkdir(exist_ok=True,parents=True)
 dest=folder/'wps.pdf';fn=folder/'writeproof.docx'
 if not dest.exists():
  shutil.copyfile(DOC,fn)
  pythoncom.CoInitialize()
  w=wc.DispatchEx('KWPS.Application',clsctx=pythoncom.CLSCTX_LOCAL_SERVER)
  print('WPS',w.Version,'documents',w.Documents.Count,flush=True)
  if int(w.Documents.Count)!=0:raise RuntimeError('Existing WPS session, did not open, change or quit any document.')
  version=w.Version;w.Visible=False;w.DisplayAlerts=0
  try:
   try:w.AutomationSecurity=3
   except Exception:pass
   p=w.Documents.Open(str(fn),False,True,False)
   try:
    p.Repaginate()
    print('WPS Word pages',p.ComputeStatistics(2),flush=True)
    p.ExportAsFixedFormat(str(dest),17)
   finally:p.Close(0)
  finally:w.Quit(0);pythoncom.CoUninitialize()
  write(folder/'render.json',dict(docx=sha(fn),pdf=sha(dest),engine='WPS Writer '+str(version)))
 proof=load(folder/'render.json')
 assert proof['docx']==sha(DOC)and proof['pdf']==sha(dest)
 shutil.copyfile(dest,PDF);write(D/'render_receipt.json',proof)
 print('PDF',PDF.name,PDF.stat().st_size)

def checks():
 import pdfplumber
 from pypdf import PdfReader
 from docx import Document
 snap=load(SNAP);doc=Document(DOC);out=load(D/'render_receipt.json')
 assert out['docx']==sha(DOC)and out['pdf']==sha(PDF)
 pdf=PdfReader(str(PDF));print('pages',len(pdf.pages))
 dirs=D/'tmp'/'pages';dirs.mkdir(parents=True,exist_ok=True)
 pop=shutil.which('pdftoppm')
 assert pop
 subprocess.run([pop,'-r','96','-png',str(PDF),str(dirs/'page')],check=True)
 out.update(pages=len(pdf.pages),tables=len(doc.tables),title_counts=snap['headings'],audit=[])
 text=[]
 with pdfplumber.open(str(PDF))as ff:
  for i,p in enumerate(ff.pages,1):
   plain=p.extract_text()or'';linear=norm(plain);text.append(linear)
   body=[c for c in p.chars if 42<c['top']<802]
   bottom=max((x['bottom'] for x in body),default=0)
   page={'page':i,'last_baseline':round(bottom,2),'chars':len(body),'heading':plain.splitlines()[1][:40] if len(plain.splitlines())>1 else '', 'footer':plain.splitlines()[-1][-25:],'page_ok':f'第{i}页共{len(pdf.pages)}页'in linear}
   print(i,page['heading'],page['chars'],page['last_baseline'],page['footer'])
   out['audit'].append(page)
 rows=[r for tb in doc.tables if tb.rows[0].cells[0].text=='论文目录' for r in tb.rows[1:]]
 assert len(rows)==len(snap['rows'])==90
 for d,r in zip(snap['rows'],rows):
  for key,cell in zip(['section','question','method','result','remaining'],r.cells):
   assert norm(d[key])==norm(cell.text),(d['id'],key,cell.text)
 out['native_rows']=len(rows)
 out['all_page_fields']=all(p['page_ok']for p in out['audit'])
 out['required_terms']={k:any(k in p for p in text)for k in ['梁宇','金宇辉','1月8日','17项','21个','25条','13.89%','7.37%','37.08%','11.4m/s','R01','34.25s']}
 write(D/'qa.json',out)
 print(out['all_page_fields'],out['required_terms'])

if __name__=='__main__':
 if '--build'in sys.argv:word(prep())
 if '--snapshot'in sys.argv:word(load(SNAP))
 if '--render'in sys.argv:render()
 if '--check'in sys.argv:checks()
