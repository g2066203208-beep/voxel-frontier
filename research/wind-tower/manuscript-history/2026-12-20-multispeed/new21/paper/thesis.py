"""Typeset the review manuscript in a working copy of the professional master's thesis reference.
Use an authorized local template. No source paper, private details or school logo are distributed.
"""
from pathlib import Path as P
import json,os,re,sys,subprocess,unicodedata,io,hashlib,zipfile
from copy import deepcopy as clone
from lxml import etree as E
from docx import Document
from docx.shared import Pt,Cm,RGBColor
from docx.enum.text import WD_TAB_ALIGNMENT,WD_TAB_LEADER
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from PIL import Image
def digest(blob):return hashlib.sha256(blob).hexdigest()
def el(nm,**attrs):
 t=OxmlElement(nm)
 for k,v in attrs.items():t.set(qn('w:'+k),str(v))
 return t
def font(r,cn='宋体',size=12,bold=False,latin='Times New Roman'):
 r.font.name=latin;r.font.size=Pt(size);r.font.bold=bold;r.font.italic=False;r.font.color.rgb=RGBColor.from_string('000000')
 f=r._element.get_or_add_rPr().get_or_add_rFonts()
 for k in list(f.attrib):
  if 'theme' in k.lower():del f.attrib[k]
 f.set(qn('w:eastAsia'),cn)
 return r
def blocks(f):
 return [b for c in json.loads(P(f).read_text('utf-8-sig'))['chapters']for b in c['blocks']]
def replace(p,value):
 runs=p.runs
 if runs:
  runs[0].text=value
  for r in runs[1:]:r.text=''
  return runs[0]
 return p.add_run(value)
def length(x):return sum(1 if unicodedata.east_asian_width(c) in 'FWA' else .54 for c in x)
repo=P(os.getenv('REPO','../../repo'))
oldbase=P(os.getenv('OLD',repo/'research/wind-tower/manuscript-history/2026-12-18-followup/deliver/Thesis.docx'))
oldjson=P(os.getenv('OLD_JSON','../../docs/publish/manuscript-advisor-v31.json'))
src=P(sys.argv[1]);out=P(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
source_blocks=blocks(src)
# Printed contents come from headings. Keep the established bookmark numbers.
bs=[b for b in source_blocks if b['id']!='toc-pairwind-468'];bmap={b['id']:b for b in bs}
assert len(bmap)==len(bs)
templ=P(os.getenv('TEMPLATE','template.docx'))
assert digest(templ.read_bytes())=='04833102cdca0bec2bd1c5e2f2b5be744580a74899927bc4c52e788b5974a9d0'
old=Document(oldbase);obs=blocks(oldjson)
oldimgs={}
for b,im in zip([b for b in obs if b.get('figure_asset')],old.inline_shapes,strict=True):
 blip=im._inline.graphic.graphicData.pic.blipFill.blip
 oldimgs[b['id'],b['figure_asset']]=old.part.related_parts[blip.get(qn('r:embed'))].blob
eqs={}
for b,p in zip([b for b in obs if b.get('equation_latex')],[p for p in old.paragraphs if p._p.xpath('.//m:oMath')],strict=True):
 assert p.text.strip()==b['text']
 eqs[b['id'],b['equation_latex']]=clone(p._p.xpath('.//m:oMath')[0])
added=[b for b in bs if b.get('equation_latex') and (b['id'],b['equation_latex']) not in eqs]
if added:
 eqfile=out/'new_eq.docx'
 subprocess.run([os.getenv('PANDOC','../../docs/tools/pypandoc/files/pandoc.exe'),'-f','markdown','-t','docx','-o',str(eqfile)],input='\n\n'.join('$$'+b['equation_latex']+'$$'for b in added).encode(),check=True)
 for b,v in zip(added,Document(eqfile).element.xpath('.//m:oMath'),strict=True):eqs[b['id'],b['equation_latex']]=clone(v)
d=Document(templ)
pp=d.paragraphs;pt=d.tables;body=d.element.body
oldsec=[clone(s._sectPr)for s in d.sections]
def delnode(t):t.getparent().remove(t)
def slimsect(p,num):
 s=clone(oldsec[num])
 for g in s.xpath('./w:docGrid'):delnode(g)
 p._p.get_or_add_pPr().append(s)
def scrub(p):
 for n in p._p.xpath('./w:commentRangeStart|./w:commentRangeEnd|./w:r[w:commentReference]|./w:r[w:drawing]|./w:r[w:pict]|./w:bookmarkStart|./w:bookmarkEnd'):delnode(n)
# Anonymous electronic review copy. Keep actual cover and title-page tables.
for p in pp[:47]:scrub(p)
for n in list(body):
 if n in [p._p for p in pp[:13]+pp[37:47]] or n in [t._tbl for t in pt]:continue
 body.remove(n)
for n in body.xpath('.//w:commentRangeStart|.//w:commentRangeEnd|.//w:r[w:commentReference]|.//w:r[w:drawing]|.//w:r[w:pict]|.//w:bookmarkStart|.//w:bookmarkEnd'):delnode(n)
font(replace(pp[1],bs[0]['text']),'宋体',14);pp[1].alignment=1
replace(pp[2],'（申请硕士专业学位论文）')
title=bs[2]['text'];title_en='Dynamic Response and Structural Performance of a Steel–Concrete Hybrid Wind Turbine Tower under Wind and Earthquake Loads'
replace(pp[5],title.replace('作用下','作用下\n').replace('塔筒','塔筒\n'))
replace(pp[11],bs[3]['text'])
for ix in [6,8,9]:delnode(pp[ix]._p)
for r in pp[38].runs:
 if '10497' in r.text:r.text='     '
replace(pp[46],bs[3]['text'])
for i,j,txt in [(0,1,title),(1,1,title_en),(7,2,'硕士'),(9,2,' '),(10,2,' '),(11,2,' '),(12,2,' ')]:
 p=pt[1].cell(i,j).paragraphs[0];r=replace(p,txt);font(r,'楷体',12 if i==1 else 14);p.alignment=1;r.underline=False
 if i<2:p.paragraph_format.line_spacing=Pt(22)
for ix in [39,41,43]:delnode(pp[ix]._p)
slimsect(pp[46],1)
# Keep front and body footer formats. Remove the old sample author, comments and school graphics.
for relation in ['rId21','rId3','rId4','rId24','rId16','rId17','rId18','rId19','rId14']:
 if relation in d.part.rels:del d.part.rels[relation]
header=d.part.rels['rId13'].target_part.element
for j,t in enumerate(header.xpath('.//w:t')):t.text='硕士学位论文' if not j else ''
bodys=clone(oldsec[7])
for n in bodys.xpath('./w:headerReference[@w:type="even"]|./w:docGrid'):delnode(n)
body.append(bodys)
for n in d.settings.element.xpath('./w:evenAndOddHeaders|./w:trackRevisions|./w:updateFields'):delnode(n)
d.settings.element.append(el('w:updateFields',val='true'))
for st,sz,cn,pre,post,spacing in [('Heading 1',18,'黑体',6,30,20),('Heading 2',16,'黑体',6,18,20),('Heading 3',14,'黑体',3,12,20),('ThesisBody',12,'宋体',0,0,20),('Caption',10.5,'宋体',3,6,16),('ThesisRef',10.5,'宋体',3,0,17)]:
 a=d.styles[st] if st in d.styles else d.styles.add_style(st,WD_STYLE_TYPE.PARAGRAPH)
 font(a,cn,sz);f=a.paragraph_format
 f.space_before=Pt(pre);f.space_after=Pt(post);f.line_spacing=Pt(spacing)
 if st.startswith('Heading'):
  f.keep_with_next=True;f.keep_together=True
  for n in a.element.xpath('w:autoRedefine'):delnode(n)
def txt(p,line,sz=12):
 for part in re.split(r'(\[\d+(?:[-~–—，,]\s*\d+)*\]|(?<![A-Za-z_])(?:p_t|M_P|J_G|J_T|F_[XYZ]|M_[XYZ])(?![A-Za-z_]))',line):
  if not part:continue
  if re.fullmatch(r'(p_t|M_P|J_G|J_T|F_[XYZ]|M_[XYZ])',part):
   p.add_run(part[0]).italic=True;p.add_run(part[2:]).font.subscript=True;continue
  r=p.add_run(part)
  if part.startswith('[') and part.endswith(']') and len(part)<45:r.font.superscript=True
def widths(rows):
 n=len(rows[0]);vals=[]
 for j,col in enumerate(zip(*rows)):
  v=sorted(length(str(z)) for z in col)
  vals.append(max(2.7,max(v)**.45*(sum(v)/len(v))**.29))
 return [14.56*v/sum(vals)for v in vals]
def puttable(b):
 rows=b['rows'];n=len(rows[0]);w=widths(rows);sz=10.5 if n<5 else 9.5 if n<7 else 9 if n<9 else 8
 assert all(len(v)==n for v in rows)
 if b['id']=='j21-plate':w=[1.15,1.92,2.10,2.10,1.70,1.70,1.88,1.98]
 if b['id']=='j21-overall':w=[1.47,2.15,2.25,2.87,2.95,2.85]
 if b['id']=='pairwind-main':w=[2.46,1.50,3.27,3.8,3.51]
 if b['id']=='rev08-peak-table':w=[3.54,2.15,2.52,2.27,2.02,2.04]
 if b['id']=='eq-r10-008'and n==11:w=[1.05,1.12,.98,1.98,1.05,1.12,1.34,1.28,1.43,1.6,1.6]
 if b['id']=='r55-rna-006'and n==8:w=[1.3,1.48,1.78,1.78,1.78,2.14,2.14,2.14]
 if b['id']=='b0451' and n==4:w=[1.85,2.66,2.88,7.15]
 t=d.add_table(rows=len(rows),cols=n);t.autofit=False;t.alignment=1
 for col,v in zip(t.columns,w):col.width=Cm(v)
 margin=el('w:tblCellMar')
 for z in ('top','bottom','left','right'):margin.append(el('w:'+z,w=0 if z in ['top','bottom']else 28 if n>=7 else 54,type='dxa'))
 t._tbl.tblPr.append(margin)
 edges=el('w:tblBorders')
 for edge in ('top','bottom'):edges.append(el('w:'+edge,val='single',sz=10,color='000000'))
 t._tbl.tblPr.append(edges)
 keeprows=b["id"] in ["r54-height-tab","rev08-peak-table","pairwind-main","j21-plate","j21-overall","j21-levels"] or len(rows)<=4 and sum(max(length(str(v))/max(1,w[j]) for j,v in enumerate(r))for r in rows)<30
 for i,(row,rr) in enumerate(zip(t.rows,rows)):
  pr=row._tr.get_or_add_trPr();pr.append(el('w:cantSplit'))
  if i==0:pr.append(el('w:tblHeader'))
  for j,(cell,v)in enumerate(zip(row.cells,rr)):
   cell.width=Cm(w[j]);cell.vertical_alignment=1
   p=cell.paragraphs[0];p.alignment=0 if i and length(str(v))>w[j]*3.2 else 1
   f=p.paragraph_format;f.line_spacing=Pt(sz+3.2);f.space_before=f.space_after=Pt(2.4)
   f.keep_with_next=(i==0 or keeprows and i<len(rows)-1)
   if i==0:
    br=el('w:tcBorders');br.append(el('w:bottom',val='single',sz=6,color='000000'));cell._tc.get_or_add_tcPr().append(br)
   val=str(v)
   if i==0 and b['id']=='j21-plate':
    val=['工况','风速\n(m·s⁻¹)','原构造\nMPa','IR120\nMPa','峰值降幅\n%','外缘增幅\n%','原构造\n应力比','IR120\n应力比'][j]
   if i==0 and b['id']=='j21-levels':
    val=val.replace('组合 / MPa','\n组合 / MPa')
   if i==0 and b['id']=='r55-rna-006':
    val=val.replace('max/', 'max\n/').replace('采样点','采样\n点')
   if i==0 and b['id']=='v35-contrib-table':val=val.replace('/(', '\n/(')
   if re.search(r'(?<![A-Za-z_])(?:J_[GT]|[FM]_[XYZ])(?![A-Za-z_])',val):
    txt(p,val,sz)
    for r in p.runs:font(r,'宋体',sz,i==0)
   else:r=font(p.add_run(val),'宋体',sz,i==0)
def cap(t,follow):
 p=d.add_paragraph(t,'Caption');p.alignment=1;p.paragraph_format.keep_with_next=follow;p.paragraph_format.keep_together=True
def place(b):
 i=b['id'];asset=b['figure_asset'];dong=i=='ch1-integrated-20261206-012'
 key=i,asset
 if key in oldimgs:blob=oldimgs[key];source='V31-R52-10'
 else:
  path=repo/'public/thesis-studio'/asset
  if not path.is_file():path=P(__file__).resolve().parent.parent/asset
  if not path.is_file():path=P(__file__).resolve().parent/'fig'/P(asset).name
  blob=path.read_bytes();source=asset
 with Image.open(io.BytesIO(blob))as im:w,h=im.size
 if dong:w,h=w*.77,h*.46
 width=min(14.54,(18.8 if i=='r57-dimensioned-front-elevation' or 'R4_modes.'in asset or 'R57_observations.'in asset else 11.0 if i in ['b0344','b0346']else 15.3)*w/h)
 if dong:width=min(width,10.85)
 if i in ("j21-base","j21-improved"):width=13.75
 p=d.add_paragraph();p.alignment=1;f=p.paragraph_format;f.keep_with_next=True;f.space_before=Pt(4);f.space_after=Pt(0);f.line_spacing=1
 if i=="j21-base":f.page_break_before=True
 sh=p.add_run().add_picture(io.BytesIO(blob),width=Cm(width),height=Cm(width*h/w))
 if dong:
  z=OxmlElement('a:srcRect');z.attrib.update({'l':'10000','r':'13000','t':'34000','b':'20000'})
  sh._inline.graphic.graphicData.pic.blipFill.insert(1,z)
 sh._inline.docPr.set('descr',b['text'])
 figures.append(dict(id=i,asset=asset,source=source,sha256=digest(blob),title=b['text']))
 cap(b['text'],False)
figures=[];equations=[]
heads=[(ix,b) for ix,b in enumerate(bs) if b['kind'] in ['h1','h2','h3']and b['text'] not in ('目录','致谢')]
cachefile=out/'cache.json';cache=json.loads(cachefile.read_text('utf8'))if cachefile.is_file()else {}
def contents():
 for ix,b in heads:
  lvl=int(b['kind'][-1]);p=d.add_paragraph();p.alignment=0
  f=p.paragraph_format;f.space_before=f.space_after=Pt(0);f.line_spacing=Pt(20);f.left_indent=Pt((lvl-1)*21)
  f.tab_stops.add_tab_stop(Cm(14.5),WD_TAB_ALIGNMENT.RIGHT,WD_TAB_LEADER.DOTS)
  font(p.add_run(b['text']),'宋体',11.5 if lvl==1 else 10.5)
  p.add_run('\t');g=el('w:fldSimple',instr=f'PAGEREF h{ix} \\h')
  if b['id'] in ('b0138','b0141'):
   # Front matter has its own Roman numbering. Keep these fixed entries as bookmark links.
   a=el('w:hyperlink',anchor='h'+str(ix));r=el('w:r');t=el('w:t');t.text=cache.get(b['id'],'I' if b['id']=='b0138' else 'III')
   r.append(t);a.append(r);p._p.append(a)
   continue
  if b['id']in cache:
   z=el('w:r');v=el('w:t');v.text=str(cache[b['id']]);z.append(v);g.append(z)
  p._p.append(g)
 slimsect(p,4)
for ix,b in enumerate(bs[4:],4):
 i=b['id'];k=b['kind'];t=b.get('text','')
 if i.startswith('toc-')or t=='致谢':continue
 if k in ['h1','h2','h3']:
  p=d.add_paragraph(style='Heading '+k[-1]);p._p.append(el('w:bookmarkStart',id=ix,name='h'+str(ix)));r=p.add_run(t);p._p.append(el('w:bookmarkEnd',id=ix))
  f=p.paragraph_format
  if k=='h1':
   p.alignment=1
   if i not in ('b0138', 'ch1-integrated-20261206-001'):f.page_break_before=True
   if i in ['b0138','b0141','b0010']:font(r,'黑体',15 if i!='b0010' else 17,i=='b0141');f.space_before=f.space_after=Pt(18)
  else:p.alignment=0
  if i in ('v25-ch4-summary-title','pairwind-title','j21-h49','j21-h546'):f.page_break_before=True
  if i=='b0010':contents()
 elif b.get('equation_latex'):
  p=d.add_paragraph();f=p.paragraph_format;f.tab_stops.add_tab_stop(Cm(7.26),WD_TAB_ALIGNMENT.CENTER);f.tab_stops.add_tab_stop(Cm(14.5),WD_TAB_ALIGNMENT.RIGHT)
  f.space_before=f.space_after=Pt(4);f.line_spacing=1.1;f.keep_together=True
  p.add_run('\t');v=eqs[i,b['equation_latex']];p._p.append(v);font(p.add_run('\t'+t),'宋体',11)
  equations.append(dict(id=i,number=t,latex=b['equation_latex'],method='Pandoc'if b in added else 'PR64 native OMML'))
 elif b.get('figure_asset'):place(b)
 elif k=='table':puttable(b)
 elif k=='caption':cap(t,True)
 else:
  for line in t.splitlines():
   if not line.strip():continue
   if re.match(r'^\[\d+\]\s*',line):
    p=d.add_paragraph(line,'ThesisRef');p.alignment=0;f=p.paragraph_format
    f.left_indent=Pt(17.45);f.first_line_indent=Pt(-17.45);f.keep_together=True
    for v in ['w:autoSpaceDE','w:autoSpaceDN']:p._p.get_or_add_pPr().append(el(v,val='0'))
    if 71<=int(re.match(r'^\[(\d+)\]',line)[1])<76:f.keep_with_next=True
   else:
    p=d.add_paragraph(style='ThesisBody');p.alignment=3;f=p.paragraph_format
    f.widow_control=True
    if i=='v31-con-fat':f.keep_together=True
    if i in ('b0139','b0142') and line==t.strip().splitlines()[-1]:
     f.keep_together=True;f.keep_with_next=True
    if ix+1<len(bs) and bs[ix+1].get('id')=='adv31-ch1-route-fig': f.keep_together=True;f.keep_with_next=True
    if ix+1<len(bs) and bs[ix+1].get('equation_latex'):f.keep_with_next=True
    for v in ['w:autoSpaceDE','w:autoSpaceDN']:p._p.get_or_add_pPr().append(el(v,val='0'))
    if re.match(r'^(关键词|Key\s*words)\s*[:：]',line,re.I):
     n=re.search(r'[:：]',line).end();p.add_run(line[:n]).bold=True;p.add_run(line[n:]);p.alignment=0
    else:
     f.first_line_indent=Pt(24)
     txt(p,line)
for prop in ('author','last_modified_by','comments','keywords','category','identifier','language'):setattr(d.core_properties,prop,'')
d.core_properties.title=title;d.core_properties.subject=''
d.core_properties.revision=1
from datetime import datetime,timezone
d.core_properties.created=d.core_properties.modified=datetime(2026,12,21,tzinfo=timezone.utc)
# Remove identifying personal metadata. Keep all unaffected opaque template parts byte-for-byte.
buf=io.BytesIO();d.save(buf)
with zipfile.ZipFile(buf)as z,zipfile.ZipFile(templ)as ref,zipfile.ZipFile(out/'Thesis.docx','w',compression=zipfile.ZIP_DEFLATED,compresslevel=4)as dest:
 for name in z.namelist():
  payload=z.read(name)
  if name.startswith(('customXml/','word/theme/','word/fontTable.xml','word/footer')) and name in ref.namelist():payload=ref.read(name)
  if name in ('docProps/custom.xml','docProps/app.xml'):
   x=E.fromstring(payload)
   for node in list(x):x.remove(node)
   payload=E.tostring(x,encoding='utf-8',xml_declaration=True)
  dest.writestr(name,payload)
(out/'source_to_print.json').write_text(json.dumps(dict(source_sha256=digest(src.read_bytes()),template_sha256=digest(templ.read_bytes()),blocks=len(source_blocks),figures=figures,equations=equations,contents=len(heads),tables=len(d.tables)-2),ensure_ascii=False,indent=2),'utf8')
print('Tables, pictures, headings, formulas',len(d.tables)-2,len(d.inline_shapes),len(heads),len(equations),flush=True)

