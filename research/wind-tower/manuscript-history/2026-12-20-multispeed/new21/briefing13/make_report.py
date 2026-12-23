"""Build the editable advisor report from Report.md. Use no ODB and run no solver."""
from pathlib import Path
import re, json, csv, hashlib
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.oxml import OxmlElement as el
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.enum.text import WD_TAB_ALIGNMENT
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.style import WD_STYLE_TYPE
root=Path(__file__).resolve().parent
n=root.parent
src=(root/'Report.md').read_text(encoding='utf8')
src=src.replace('\r','')
url='https://github.com/g2066203208-beep/voxel-frontier/blob/8108b5ca3c60cce5f3a04d37b2f368d5b9d2e5bf/research/wind-tower/manuscript-history/2026-12-20-multispeed/new21/'
assert re.findall(r'^### (\d{2})　',src,re.M)==[f'{i:02d}' for i in range(1,24)]
for line in (n/'ADVISOR_STATUS.md').read_text(encoding='utf8').splitlines():
    if re.match(r'\| \d\d ',line):
        vals=[x.strip() for x in line.split('|')]
        section=src.split('### '+vals[1]+'　',1)[1].split('### ',1)[0]
        assert vals[4] in section,vals[1]
doc=Document()
s=doc.sections[0];s.page_height=Cm(29.7);s.page_width=Cm(21)
s.left_margin=Cm(2.35);s.right_margin=Cm(2.35);s.top_margin=Cm(2.18);s.bottom_margin=Cm(2.05)
s.header_distance=Cm(1.08);s.footer_distance=Cm(1.05)
W=16.3
ink='172C3A';blue='153D55';teal='086962';dim='48616F'
def xml(tag,**attr):
    x=el('w:'+tag)
    for k,v in attr.items():x.set(qn('w:'+k),str(v))
    return x
def font(ob,size,color,bold,cn,latin):
    fo=ob.font;fo.name=latin;fo.size=Pt(size);fo.bold=bold;fo.color.rgb=RGBColor.from_string(color)
    nm=ob._element.get_or_add_rPr().rFonts
    for k in list(nm.attrib):
        if 'theme' in k.lower():del nm.attrib[k]
    nm.set(qn('w:eastAsia'),cn)
def style(name,size,color,bd,space,bef,aft,sans=False):
    st=doc.styles[name] if name in doc.styles else doc.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH)
    font(st,size,color,bd,'微软雅黑' if sans else '宋体','Arial' if sans else 'Times New Roman')
    pf=st.paragraph_format;pf.line_spacing=Pt(space);pf.space_before=Pt(bef);pf.space_after=Pt(aft)
    pf.widow_control=True
    for z in st.element.xpath('./w:pPr/w:pBdr'):z.getparent().remove(z)
    if name in ['Title','Heading 1','Heading 2','Mark']:pf.keep_with_next=True
    st.element.get_or_add_pPr().append(xml('snapToGrid',val='0'))
style('Normal',11.5,ink,False,18.7,0,5.5)
style('Title',17.5,blue,True,29,0,5,True)
style('Heading 1',17.5,blue,True,29,0,7,True)
style('Heading 2',13.2,teal,True,21,6,3,True)
style('Mark',9.6,dim,False,15.6,0,4,True)
style('Note',10,dim,False,15.5,3,4)
style('Nav',9,dim,False,14,0,0,True)
style('Cell',10.5,ink,False,15,0,0)
style('Picture',10,dim,False,13,2,2)
doc.styles['Picture'].paragraph_format.line_spacing=1
def link(p,label,path):
    ref=p.part.relate_to(url+path,RT.HYPERLINK,is_external=True)
    x=el('w:hyperlink');x.set(qn('r:id'),ref)
    r=p.add_run(label)
    font(r,9,teal,False,'微软雅黑','Arial')
    x.append(r._r);p._p.append(x)
def nav(p):
    p.style='Nav'
    p.paragraph_format.tab_stops.add_tab_stop(Cm(W-.03),WD_TAB_ALIGNMENT.RIGHT)
a=s.header.paragraphs[0];nav(a)
a.add_run('硕士学位论文　　钢—混凝土混合式风力机塔筒').bold=True
a.add_run('\t导师意见回复　2026 年 12 月')
bd=xml('pBdr');bd.append(xml('bottom',val='single',color='ABC3C7',sz=6,space=4));a._p.get_or_add_pPr().append(bd)
a=s.footer.paragraphs[0];nav(a)
link(a,'论文 V13','paper/v13/print/Thesis.pdf');a.add_run('　　 ');link(a,'逐节索引','paper/v13/SECTION_RESULTS.md');a.add_run('　　 ');link(a,'24 页汇报','paper/v13/meeting/Progress.pdf')
a.add_run('\t第 ');a._p.append(xml('fldSimple',instr='PAGE'));a.add_run(' 页')
layouts=[
([2.9,10.7,2.7],[]),([4.2,3,3,3,3.1],[1,2,3,4]),
([6.1,3.4,3.4,3.4],[1,2,3]),([2.3,2.3,3.6,4.65,3.45],[0,1,2,3,4]),
([3.1,4.1,3.0,6.1],[1,2,3]),([3.25,5.7,7.35],[]),
([2.8,2.55,2.55,3.02,3.02,2.36],[1,2,3,4,5]),
([9.4,3.8,3.1],[1,2]),([2.25,2.95,3.13,2.2,2.2,3.57],[1,2,3,4,5]),
([4,4.1,8.2],[]),([5,2,9.3],[1]),([3.25,5.95,7.1],[])]
def table(b):
    lines=[[a.strip()for a in line.strip('|').split('|')]for line in b.splitlines()]
    del lines[1]
    layout,nums=layouts[sum(len(x.rows)>1 for x in doc.tables)]
    assert abs(sum(layout)-W)<.01 and all(len(l)==len(layout)for l in lines)
    tb=doc.add_table(rows=len(lines),cols=len(layout));tb.autofit=False
    for c,w in zip(tb.columns,layout):c.width=Cm(w)
    margins=xml('tblCellMar')
    for tag,v in [('top',60),('bottom',60),('left',73),('right',73)]:margins.append(xml(tag,w=v,type='dxa'))
    tb._tbl.tblPr.append(margins)
    for i,line in enumerate(lines):
        tr=tb.rows[i]._tr.get_or_add_trPr();tr.append(xml('cantSplit'))
        if i==0:tr.append(xml('tblHeader',val='1'))
        for j,txt in enumerate(line):
            cell=tb.cell(i,j);cell.width=Cm(layout[j]);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cell._tc.get_or_add_tcPr().append(xml('shd',fill=blue if i==0 else 'EEF4F5' if i%2 else 'F8FAFB'))
            p=cell.paragraphs[0];p.style='Cell';p.alignment=2 if j in nums else 0
            p.paragraph_format.keep_with_next=i==0
            r=p.add_run(txt)
            if i==0:font(r,9.3,'FFFFFF',True,'微软雅黑','Arial')
            elif j in nums:font(r,10.2,ink,False,'宋体','Times New Roman')
    p=doc.add_paragraph();p.paragraph_format.line_spacing=Pt(3);p.paragraph_format.space_after=Pt(0)
prev=''
for b in src.strip().split('\n\n'):
    if b.startswith('# '):doc.add_paragraph(b[2:],'Title')
    elif b.startswith('## '):
        p=doc.add_paragraph(b[3:],'Heading 1');p.paragraph_format.page_break_before=True
    elif b.startswith('### '):doc.add_paragraph(b[4:],'Heading 2')
    elif b.startswith('|'):table(b)
    elif b.startswith('!['):
        photos=re.findall(r'!\[(.*?)\]\((.*?)\)',b)
        if len(photos)>1:
            pair=doc.add_table(rows=1,cols=2);pair.autofit=False
            pair.rows[0]._tr.get_or_add_trPr().append(xml('cantSplit'))
            for c in pair.columns:c.width=Cm(W/2)
        for j,(alt,path) in enumerate(photos):
            p=pair.cell(0,j).paragraphs[0] if len(photos)>1 else doc.add_paragraph()
            p.style='Picture';p.alignment=1;p.paragraph_format.keep_with_next=True
            q=p.add_run().add_picture(str(root/path),width=Cm(7.42 if len(photos)>1 else 12.3))
            q._inline.docPr.set('descr',alt)
    elif b.startswith('*') and not b.startswith('**'):
        doc.add_paragraph(b.strip('*'),'Mark' if prev.startswith(('# ','### ')) else 'Note')
    else:
        p=doc.add_paragraph()
        for j,v in enumerate(b.split('**')):
            if not v:continue
            r=p.add_run(v)
            if j%2:font(r,11.5,blue,True,'微软雅黑','Arial')
    prev=b
props=doc.core_properties
props.author='';props.last_modified_by='';props.title=src.splitlines()[0][2:];props.subject='混合塔筒动力响应与钢混结合部';props.comments=''
assert len(doc.tables)==len(layouts)+1
doc.save(root/'Report.docx')
print(len(doc.tables),'tables',len(doc.inline_shapes),'native images')
