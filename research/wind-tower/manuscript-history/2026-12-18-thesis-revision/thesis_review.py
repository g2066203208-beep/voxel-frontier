from pathlib import Path as P
import json, os, re,sys, subprocess, copy, unicodedata, io, zipfile
from docx import Document
from docx.shared import Pt,Cm,RGBColor
from docx.enum.text import WD_TAB_ALIGNMENT,WD_TAB_LEADER
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from PIL import Image
o=P('publish')
m=json.loads((o/'manuscript-advisor-v31.json').read_text('utf8'))
version=m['online_revision']['version'];assert version=='V31-R52-05'
bs=[b for c in m['chapters'] for b in c['blocks']]
eqs=[b for b in bs if b.get('equation_latex')]
cp=subprocess.run([os.getenv('PANDOC','pandoc'),'-f','markdown','-t','docx','-o','eq.docx'],input='\n\n'.join('$$'+b['equation_latex'].replace(r'\rm eq',r'\mathrm{eq}').replace(r'\rm abs',r'\mathrm{abs}')+'$$' for b in eqs).encode(),check=True)
ma=Document('eq.docx').element.xpath('.//m:oMath')
print('native equations',len(ma),len(eqs),flush=True)
assert len(ma)==len(eqs)
eq={b['id']:x for b,x in zip(eqs,ma)}
d=Document()
s=d.sections[0];s.page_width=Cm(21);s.page_height=Cm(29.7)
s.left_margin=Cm(2.65);s.right_margin=Cm(2.35);s.top_margin=Cm(2.3);s.bottom_margin=Cm(2.1)
s.header_distance=Cm(1.2);s.footer_distance=Cm(1.1);s.different_first_page_header_footer=True
def tag(tagname,**attrs):
 el=OxmlElement(tagname)
 for k,v in attrs.items():el.set(qn('w:'+k),str(v))
 return el
for st,sz,cn,bold in [('Normal',11.5,'宋体',False),('Heading 1',17,'黑体',True),('Heading 2',14,'黑体',True),('Heading 3',12,'黑体',True),('Caption',10,'宋体',False),('Header',9,'宋体',False),('Footer',9,'宋体',False)]:
 a=d.styles[st]; a.font.name='Times New Roman';a.font.size=Pt(sz);a.font.bold=bold;a.font.italic=False;a.font.color.rgb=RGBColor.from_string('151515')
 f=a.element.rPr.rFonts
 for k in list(f.attrib):
  if 'theme' in k.lower():del f.attrib[k]
 f.set(qn('w:eastAsia'),cn)
 a.paragraph_format.space_after=Pt(4);a.paragraph_format.space_before=Pt(9 if st.startswith('Heading') else 0);a.paragraph_format.line_spacing=1.22
a=s.header.paragraphs[0];a.alignment=1;a.add_run('武汉理工大学　　钢—混凝土混合式风力机塔筒动力响应及结构性能研究　　'+version)
a=s.footer.paragraphs[0];a.alignment=1;a._p.append(tag('w:fldSimple',instr='PAGE'))
def h(txt,size,space):
 p=d.add_paragraph();p.alignment=1;p.paragraph_format.space_before=Pt(space);p.paragraph_format.line_spacing=1.45
 r=p.add_run(txt);r.font.size=Pt(size);r.bold=True
 r._r.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'),'黑体')
h(bs[0]['text'],23,60);h(bs[1]['text'],19,24);h('研究稿　'+version,12,12);h(bs[2]['text'].replace('钢—混凝土','钢—混凝土\n'),21,100);h(bs[3]['text'],15,130)
def length(x):return sum(1 if unicodedata.east_asian_width(c) in 'FWA' else .58 for c in x)
def widths(rows):
 n=len(rows[0]);vals=[]
 for j,col in enumerate(zip(*rows)):
  v=sorted(length(str(z)) for z in col)
  vals.append(max(2.5,max(v)**.48*(sum(v)/len(v))**.31))
 floor=min(1.8,16/n*.68)
 return [floor+(16-n*floor)*v/sum(vals) for v in vals]
def puttable(rows):
 n=len(rows[0]); w=widths(rows); sz=10 if n<6 else 9 if n<9 else 8
 t=d.add_table(rows=len(rows),cols=n);t.autofit=False
 # Keep genuinely short tables intact; keep first/last two rows together for long tables.
 estimated=sum(max(1,max(length(str(z))/max(wj*3.4,1) for z,wj in zip(rr,w))) * (sz*1.15+5.6) for rr in rows)
 keep_short=len(rows)<=9 and estimated<320
 for col,v in zip(t.columns,w):col.width=Cm(v)
 edges=tag('w:tblBorders')
 for edge in ('top','bottom','insideH'):
  edges.append(tag('w:'+edge,val='single',sz=8 if edge!='insideH' else 3,color='263F4B' if edge!='insideH' else 'B7C2C9'))
 t._tbl.tblPr.append(edges)
 for i,(row,rr) in enumerate(zip(t.rows,rows)):
  pr=row._tr.get_or_add_trPr();pr.append(tag('w:cantSplit'))
  if i==0:pr.append(tag('w:tblHeader'))
  for j,(cell,v) in enumerate(zip(row.cells,rr)):
   cell.width=Cm(w[j]);p=cell.paragraphs[0];p.alignment=0 if length(str(v))>w[j]*4 else 1
   p.paragraph_format.line_spacing=1.08;p.paragraph_format.space_before=p.paragraph_format.space_after=Pt(2.8)
   p.paragraph_format.keep_with_next=(i<len(rows)-1 and (keep_short or i<2 or i==len(rows)-2))
   if i==0:cell._tc.get_or_add_tcPr().append(tag('w:shd',fill='EAF1F3'))
   r=p.add_run(str(v));r.font.size=Pt(sz);r.bold=(i==0)
def jump(p):
 p.paragraph_format.page_break_before=True
def cap(txt,following):
 p=d.add_paragraph(txt,'Caption');p.alignment=1;p.paragraph_format.keep_with_next=following;p.paragraph_format.keep_together=True;p.paragraph_format.space_before=Pt(3);p.paragraph_format.space_after=Pt(6)
def place(b):
 i=b['id'];dong=i=='ch1-integrated-20261206-012'
 f=P('images/journal-pages/dong2025/page-004.jpg') if dong else P('rendered')/(i+'.png')
 with Image.open(f) as im:w,h=im.size
 if dong:w,h=w*.77,h*.46
 width=min(15.6,(10.85 if i in ['b0344','b0346'] or re.match('图4-[3456]　',b['text']) else 13.8)*w/h)
 p=d.add_paragraph();p.alignment=1;p.paragraph_format.keep_with_next=True;p.paragraph_format.space_before=Pt(5);p.paragraph_format.space_after=Pt(0);p.paragraph_format.line_spacing=1
 sh=p.add_run().add_picture(str(f),width=Cm(width),height=Cm(width*h/w))
 if dong:
  z=OxmlElement('a:srcRect');z.attrib.update({'l':'10000','r':'13000','t':'34000','b':'20000'})
  sh._inline.graphic.graphicData.pic.blipFill.insert(1,z)
 cap(b['text'],False)
tocidx=0
for ix,b in enumerate(bs[4:],4):
 k=b['kind'];i=b['id'];t=b.get('text','')
 if i in ('v32-acknowledgments','toc-v32-acknowledgments'):continue
 if i.startswith('toc-'):
  if not re.match('^　{0,2}[^　]',t):continue
  p=d.add_paragraph();p.paragraph_format.space_after=Pt(1);p.paragraph_format.line_spacing=1.10
  if t.startswith('　　'):p.paragraph_format.left_indent=Cm(.48)
  p.paragraph_format.tab_stops.add_tab_stop(Cm(15.8),WD_TAB_ALIGNMENT.RIGHT,WD_TAB_LEADER.DOTS)
  z=p.add_run(t.lstrip('　') if t.startswith('　　') else t);z.font.size=Pt(10 if t.startswith('　　') else 10.5);z.bold=not t.startswith('　');p.add_run('\t')
  mid=next(j for j,v in enumerate(bs) if v['id']==i[4:])
  p._p.append(tag('w:fldSimple',instr=f'PAGEREF h{mid} \\h'));tocidx+=1
 elif k in ('h1','h2','h3'):
  lvl=int(k[1]);p=d.add_paragraph(style='Heading '+str(lvl))
  p._p.append(tag('w:bookmarkStart',id=ix,name='h'+str(ix)));p.add_run(t);p._p.append(tag('w:bookmarkEnd',id=ix))
  if lvl==1:p.alignment=1;jump(p)
 elif i in eq:
  p=d.add_paragraph();f=p.paragraph_format;f.tab_stops.add_tab_stop(Cm(7.7),WD_TAB_ALIGNMENT.CENTER);f.tab_stops.add_tab_stop(Cm(15.9),WD_TAB_ALIGNMENT.RIGHT)
  p.add_run('\t');p._p.append(copy.deepcopy(eq[i]));p.add_run('\t'+t);f.keep_together=True
 elif b.get('figure_asset'):place(b)
 elif k=='table':puttable(b['rows'])
 elif k=='caption':cap(t,True)
 else:
  for line in t.splitlines():
   p=d.add_paragraph();p.alignment=3
   if re.match(r'^\[\d+\]',line):
    p.paragraph_format.left_indent=Cm(.85);p.paragraph_format.first_line_indent=Cm(-.85)
    p.paragraph_format.keep_together=True;p.paragraph_format.line_spacing=1.06;p.alignment=0
    p.add_run(line).font.size=Pt(10)
   else:
    p.paragraph_format.first_line_indent=Pt(23) if i not in ('b0140','b0143','b0142') else Pt(0)
    p.add_run(line)
d.core_properties.title=bs[2]['text'];d.core_properties.subject=version+' 研究排印稿';d.core_properties.author=''
d.save(o/'Thesis-R52-05-review.docx');print('tables, images, toc',len(d.tables),len(d.inline_shapes),tocidx)



