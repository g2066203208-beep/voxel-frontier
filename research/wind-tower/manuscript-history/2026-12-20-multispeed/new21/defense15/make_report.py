"""Rebuild the six-topic group report from Report.md and both original Viewer files."""
import sys,os,re,hashlib,json,shutil
from pathlib import Path
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align
from docx.enum.table import WD_TABLE_ALIGNMENT as TA, WD_CELL_VERTICAL_ALIGNMENT as VA
from docx.enum.style import WD_STYLE_TYPE as ST
root=Path(__file__).resolve().parent
source=root/'Report.md'
doc=Document()
sec=doc.sections[0]
sec.page_width=Cm(21);sec.page_height=Cm(29.7)
sec.left_margin=Cm(2.4);sec.right_margin=Cm(2.4)
sec.top_margin=Cm(2.15);sec.bottom_margin=Cm(2.0);sec.header_distance=Cm(1.2);sec.footer_distance=Cm(1)
def el(tag,**kw):
    x=OxmlElement('w:'+tag)
    for k,z in kw.items():x.set(qn('w:'+k),str(z))
    return x
def style(name,cn,size,line,before=0,after=0,bold=False,color='161D21',keep=False):
    s=doc.styles[name]if name in doc.styles else doc.styles.add_style(name,ST.PARAGRAPH)
    s.font.name='Times New Roman';s.font.size=Pt(size);s.font.bold=bold;s.font.italic=False;s.font.color.rgb=RGBColor.from_string(color)
    f=s.element.get_or_add_rPr().rFonts;f.attrib.clear()
    for tag in ('ascii','hAnsi','cs','eastAsia'):f.set(qn('w:'+tag),cn if tag=='eastAsia'else'Times New Roman')
    g=s.paragraph_format;g.space_before=Pt(before);g.space_after=Pt(after);g.line_spacing=Pt(line);g.keep_with_next=keep;g.widow_control=True
    for z in s.element.xpath('./w:pPr/w:pBdr'):z.getparent().remove(z)
    s.element.get_or_add_pPr().append(el('snapToGrid',val=0))
    return s
style('Normal','宋体',12,19,1,4)
style('Title','黑体',18,27,0,4,True,keep=True)
style('Heading 1','黑体',15.5,24,3,4,True,keep=True)
style('Heading 2','黑体',12.5,20,4,3,True,'1A4556',True)
style('Cap','黑体',10.5,17,4,3,False,keep=True)
style('Details','宋体',10,15,3,4,False,'3F5058')
style('Meta','黑体',10,16,0,9,False,'405460')
style('Cell','宋体',10.5,15)
style('Head','黑体',10.5,15,0,0,True,'153F51')
style('HF','宋体',9,14,0,0,False,'586971')
hf=sec.header.paragraphs[0];hf.style='HF';hf.paragraph_format.tab_stops.add_tab_stop(Cm(13.26))
hf.add_run('风与地震荷载作用下钢—混凝土混合式风力机塔筒动力响应及结构性能研究')
fp=sec.footer.paragraphs[0];fp.style='HF';fp.alignment=Align.CENTER
fp.add_run('第 ');fp._p.append(el('fldSimple',instr='PAGE'));fp.add_run(' 页')
def para(t,s='Normal',center=False):
    q=doc.add_paragraph(t,style=s)
    if center:q.alignment=Align.CENTER
    elif s=='Normal':
        q.paragraph_format.first_line_indent=Pt(24)
        q.alignment=Align.JUSTIFY
    return q
def table(A,widths,idx):
    T=doc.add_table(rows=len(A),cols=len(A[0]))
    T.autofit=False;T.alignment=TA.CENTER
    for j,w in enumerate(widths):T.columns[j].width=Cm(w)
    bd=el('tblBorders')
    for edge in ['top','bottom','insideH','insideV','left','right']:
        bd.append(el(edge,val='single' if edge not in ['insideV','left','right']else'nil',sz='8' if edge in ['top','bottom']else'4',color='5D7A85'if edge in ['top','bottom']else'C3D0D4'))
    T._tbl.tblPr.append(bd)
    mar=el('tblCellMar')
    for edge in ('top','bottom','left','right'):mar.append(el(edge,type='dxa',w=90 if edge in ['left','right'] else (76 if idx in [1,4] else 58)))
    T._tbl.tblPr.append(mar)
    for i,row in enumerate(A):
        tr=T.rows[i]._tr.get_or_add_trPr()
        if i==0:tr.append(el('tblHeader',val='1'))
        tr.append(el('cantSplit'))
        for j,val in enumerate(row):
            c=T.cell(i,j);c.width=Cm(widths[j]);c.vertical_alignment=VA.CENTER
            if i==0 or i%2==0:c._tc.get_or_add_tcPr().append(el('shd',fill='DFEBEF'if not i else 'F4F7F8'))
            q=c.paragraphs[0];q.style='Head' if not i else 'Cell'
            q.alignment=Align.LEFT if (idx in [1,5,6]and j==0)or(idx in (4,7) and j<2)else (Align.CENTER if idx==7 else Align.RIGHT)
            q.add_run(val)
            if i==0:q.paragraph_format.keep_with_next=True
ws=[[5.2,2.75,2.75,2.75,2.75],[3.6,2.5,3.2,3.2,3.7],[2.7,2.8,3.65,3.65,3.4],[3.7,6.3,2.9,3.3],[1.65,2.15,2.65,2.36,2.14,2.72,2.53],[3.35,3.3,3.4,2.7,3.45],[3.7,8.7,3.8]]
def pair():
    T=doc.add_table(rows=1,cols=2);T.autofit=False;T.alignment=TA.CENTER
    for j,mm in enumerate([100,120]):
        T.columns[j].width=Cm(8.1)
        c=T.cell(0,j);c.width=Cm(8.1)
        q=c.paragraphs[0];q.paragraph_format.line_spacing=1;q.alignment=Align.CENTER;q.paragraph_format.keep_with_next=True
        q.add_run().add_picture(str(root.parent/'viewerR'/('R%d_C11.png'%mm)),width=Cm(7.48))
        a=c.add_paragraph('（a）原构造，内环厚 100 mm' if not j else '（b）内环加厚至 120 mm',style='Details')
        a.alignment=Align.CENTER
lines=source.read_text('utf-8-sig').splitlines()
A=[];idx=0
for line in lines+['']:
    if line.startswith('|'):
        if '---' not in line:A.append(line.strip('|').split('|'))
        continue
    if A:table(A,ws[idx],idx+1);A=[];idx+=1
    if not line:continue
    if line.startswith('### '):para(line[4:],'Heading 2')
    elif line.startswith('## '):
        q=para(line[3:],'Heading 1')
        if not line.startswith('## 一'):q.paragraph_format.page_break_before=True
    elif line.startswith('# '):para(line[2:],'Title',True)
    elif line.startswith('_'):para(line.strip('_'),'Meta',True)
    elif line.startswith('**表'):para(line.strip('*'),'Cap',True)
    elif line.startswith('!['):pair()
    elif line.startswith('**图'):para(line.strip('*'),'Cap',True)
    elif line.startswith('> '):para(line[2:],'Details')
    else:para(line)
doc.core_properties.author='';doc.core_properties.title='混合塔筒钢混结合部的受力与内环加厚效果'
doc.core_properties.subject='硕士学位论文阶段研究汇报'
doc.save(root/'Report.docx')
if len(sys.argv)>1:
    sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
    import render
    shutil.copyfile(render.render(root/'Report.docx'),root/'Report.pdf')
