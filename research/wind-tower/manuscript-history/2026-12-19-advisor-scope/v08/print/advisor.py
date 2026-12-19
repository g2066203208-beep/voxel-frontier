"""Written response generated from the current advisor ledger. Inputs and the rendered PDF are hashed separately."""
from pathlib import Path as P
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import json,sys,os,csv,hashlib
src=P(sys.argv[1]);out=P(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
rows=list(csv.DictReader(src.read_text('utf-8-sig').splitlines()))
assert [x['编号']for x in rows]==['A%02d'%i for i in range(1,47)]
d=Document();s=d.sections[0]
s.page_height=Cm(29.7);s.page_width=Cm(21)
s.left_margin=s.right_margin=Cm(2.5);s.top_margin=Cm(2.45);s.bottom_margin=Cm(2.2)
s.header_distance=s.footer_distance=Cm(1.37)
def color(h):return RGBColor.from_string(h)
def font(v,size=11,bold=False,c='202A32',cn='宋体'):
 v.font.name='Times New Roman';v.font.size=Pt(size);v.font.bold=bold;v.font.color.rgb=color(c)
 a=v._element.get_or_add_rPr().get_or_add_rFonts()
 for k in list(a.attrib):
  if 'theme'in k.lower():del a.attrib[k]
 a.set(qn('w:eastAsia'),cn)
 return v
def spacing(p,before=0,after=0,height=18,follow=False):
 f=p.paragraph_format;f.space_before=Pt(before);f.space_after=Pt(after);f.line_spacing=Pt(height);f.keep_with_next=follow;f.keep_together=True
 return p
def line(par,edge='bottom'):
 e=OxmlElement('w:pBdr');b=OxmlElement('w:'+edge)
 for k,v in dict(val='single',sz='5',color='A7B5BC',space='4').items():b.set(qn('w:'+k),v)
 e.append(b);par._p.get_or_add_pPr().append(e)
head=s.header.paragraphs[0];head.alignment=1;line(head)
font(head.add_run('硕士专业学位论文　　导师意见逐项回复　　V31-R52-08'),10,False,'395565')
foot=s.footer.paragraphs[0];foot.alignment=1
a=OxmlElement('w:fldSimple');a.set(qn('w:instr'),'PAGE');foot._p.append(a)
font(d.styles['Normal']);font(d.styles['Heading 1'],16,True,'15374A','黑体')
font(d.styles['Heading 2'],12,True,'15374A','黑体')
ranges=[
 (1,9,'讨论起点与学生原有设想'),
 (10,15,'结合部的研究任务和模型展示'),
 (16,19,'模态对照与频率精度'),
 (20,23,'不同强度的地震输入与高风速'),
 (24,27,'概率、荷载参数与组合方法'),
 (28,33,'章节安排、结构特征与工程背景'),
 (34,38,'薄弱部位及三类荷载下的改进验证'),
 (39,42,'模型细节、成果汇报与书面回复'),
 (43,46,'汇报安排及逐节说明')]
def complete(s):return s.rstrip('。；')+'。'
status={'DONE':'已落实','PARTIAL':'部分落实','NOT DONE':'未完成','BLOCKED':'待确认'}
for k,(start,end,title)in enumerate(ranges,1):
 p=spacing(d.add_paragraph(style='Heading 1'),0,9,24,True);p.paragraph_format.page_break_before=(k>1);p.add_run(f'{k}　{title}')
 if k==1:
  p=spacing(d.add_paragraph(),0,7,18)
  font(p.add_run('风与地震荷载作用下钢—混凝土混合式风力机塔筒动力响应及结构性能研究'),11,True,'15374A','黑体')
  p=spacing(d.add_paragraph(),0,4,17)
  font(p.add_run('两位老师的主要意见从12:52起逐条答复。下文沿用转录中的说话人编号，1、2为点评人，3为汇报人。时标为分、秒。先说明学生原有设想，避免把汇报中的试算、疑问和备选方向误列为导师要求。'),10.5)
 for j in range(start,end+1):
  x=rows[j-1];uid=x['编号'];st=status[x['状态']]
  if j<=9 or j in {34,39,46}:st='已核对'
  if j==43:st='未发送'
  p=spacing(d.add_paragraph(style='Heading 2'),5 if k==1 else 9,1,17 if k==1 else 20,True)
  font(p.add_run(uid+'　'+x['原意转述']),11 if k==1 else 12,True,'15374A','黑体')
  loc=x['论文位置']
  p=spacing(d.add_paragraph(),0,1,14,True)
  font(p.add_run('　'.join([x['时标'],x['发言及性质'],loc,st])),10,False,'435C64')
  reply=x.get('落实答复') or ''
  thought=x['本人理解及科学问题'];evidence=x['已有证据'];gap=x['尚缺及限制']
  if k==1:
   p=spacing(d.add_paragraph(),0,1,16)
   font(p.add_run(complete(reply or thought+'，'+evidence)),10.5)
  else:
   p=spacing(d.add_paragraph(),0,1,17,True)
   font(p.add_run(complete(thought)),11)
   p=spacing(d.add_paragraph(),0,2,17)
   if reply:font(p.add_run(complete(reply)),11)
   else:font(p.add_run(complete(evidence)+' '+complete(gap)),11)
 if k==9:
  p=spacing(d.add_paragraph(),14,5,20,True)
  font(p.add_run('书面材料与签批'),12,True,'15374A','黑体')
  p=spacing(d.add_paragraph(),0,3,18)
  font(p.add_run('本轮匿名审阅稿依专业学位专题研究类参考格式排印。因学位类别、申请信息和审签尚未确认，封面信息留空。电子稿省去书脊。独创性声明、使用授权和学位申请人AI工具使用声明须由申请人和导师据实审核、填写及签署。'))
  p=spacing(d.add_paragraph(),0,3,18)
  font(p.add_run('ChatGPT及Codex参与了原始意见梳理、资料检索、章节组织、代码编写与核查、数据后处理、图表制作、文字起草与修订、排印及汇报准备。送审前须核实以上使用范围，逐项核对研究设计、证据和论证，并按学校要求标注与披露。'))
d.core_properties.author='';d.core_properties.title='导师意见逐项回复';d.core_properties.subject='V31-R52-08'
d.save(out/'Advisor.docx')
print('Ledger SHA256',hashlib.sha256(src.read_bytes()).hexdigest(),flush=True)
