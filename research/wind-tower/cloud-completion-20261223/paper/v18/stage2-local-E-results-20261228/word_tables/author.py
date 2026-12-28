import csv,json,hashlib
from pathlib import Path
from docx import Document
from docx.shared import Pt,Mm,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH as A
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT as VA,WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from math import isclose
from zipfile import ZipFile
from lxml import etree as et
base=Path(__file__).resolve().parent
assert base.name=='word_tables' and base.drive.upper()=='D:'
ss=base.parent/'summary'
def rows(name):
    with (ss/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
P={(w['job'],w['metric']):w for w in rows('peaks')}
S={(w['parameter'],w['metric']):w for w in rows('selected')}
v=json.loads((ss/'verify.json').read_text(encoding='utf-8-sig'))
spec=[
('U158_m','塔顶环（158 m）','水平位移','m','塔顶环水平位移'),
('RNA_Aabs_mps2','机组参考点（160 m）','水平绝对加速度','m/s²','机组参考点水平绝对加速度'),
('S01_VM_MPa','钢塔底节（S01）','等效应力','MPa','钢塔底节等效应力'),
('inner_sample_total_VM_MPa','法兰内区监测点','等效应力','MPa','法兰内区监测点等效应力'),
('outer_sample_total_VM_MPa','法兰外区监测点','等效应力','MPa','法兰外区监测点等效应力'),
('C31_tension_MPa','混凝土顶节（C31）','最大主应力','MPa','混凝土顶节最大主应力'),
('C31_compression_MPa','混凝土顶节（C31）','最小主应力','MPa','混凝土顶节最小主应力'),
('PT_max_MN','36 束预应力筋','轴向合力','MN','预应力筋轴向合力')]
def num(x,n):
    return ('{:.%df}'%n).format(x).replace('-','−')
table1=[['部位','指标','单位','极值','时刻 / s']]
table2=[['响应指标','S01 弹性模量','C31 弹性模量','筋束初应力']]
for k,place,indicator,unit,txt in spec:
    p=P['P100',k]
    y=float(p['value'])
    t=float(p['t_s'])
    assert 30<=t<=134.995
    table1.append([place,indicator,unit,num(y,3),num(t,2)])
    arr=[txt]
    for param in ['ES01','EC31','PT']:
        m=S[param,k]
        assert isclose(float(m['Y0']),y,abs_tol=1e-10)
        val=float(m['signed_center'])
        j1,j2=[v['inputs'][param][l] for l in ('99','101')]
        chk=(float(P[j2,k]['value'])-float(P[j1,k]['value']))/(.02*y)
        assert isclose(chk,val,abs_tol=1e-10), (k,param,chk,val)
        arr.append(num(val,4) if abs(val)>=.001 or val==0 else ('2.24×10⁻⁷' if abs(val)<.000001 else '6.37×10⁻⁵'))
        if '×' in arr[-1]: assert isclose(val,2.24e-7 if '⁷' in arr[-1] else 6.37e-5,rel_tol=.002)
    table2.append(arr)
for r in rows('contributions'):
    assert isclose(float(r['S_envelope']),float(S[r['variable'],r['metric']]['signed_center']),abs_tol=1e-10)
for r in rows('components'):
    assert isclose(float(r['envelope_MPa']),float(P[r['job'],r['metric']]['value']),abs_tol=1e-8)
D=Document()
sec=D.sections[0]
sec.page_width=Mm(210);sec.page_height=Mm(297);sec.left_margin=sec.right_margin=Mm(25)
sec.top_margin=Mm(24);sec.bottom_margin=Mm(23)
D.core_properties.title='钢混结合部响应极值及结构参数局部敏感系数'
D.core_properties.author='梁宇'
D.core_properties.comments=''
def node(n,**attrs):
    o=OxmlElement('w:'+n)
    for k,w in attrs.items():o.set(qn('w:'+k),str(w))
    return o
def face(r,size,bold=False):
    r.font.name='Times New Roman';r.font.size=Pt(size);r.font.bold=bold;r.font.italic=False
    r.font.color.rgb=RGBColor(0,0,0)
    fonts=r._element.get_or_add_rPr().rFonts
    for att in list(fonts.attrib):
        if 'theme' in att.lower(): del fonts.attrib[att]
    fonts.set(qn('w:eastAsia'),'宋体')
    return r
for name in ['Normal','Caption']:
    sty=D.styles[name];face(sty,12,name=='Caption')
    pf=sty.paragraph_format;pf.space_before=Pt(0);pf.space_after=Pt(0);pf.line_spacing=Pt(17)
def form(p,where,bef=0,aft=0,line=17):
    p.alignment=where
    f=p.paragraph_format;f.space_before=Pt(bef);f.space_after=Pt(aft);f.line_spacing=Pt(line)
    pp=p._p.get_or_add_pPr()
    for a in ('autoSpaceDE','autoSpaceDN','snapToGrid'):pp.append(node(a,val=0))
    return p
def cap(i,text):
    p=form(D.add_paragraph(style='Caption'),A.CENTER,0 if i==1 else 15,7,21)
    p.paragraph_format.keep_with_next=True
    def add(txt=''):return face(p.add_run(txt),12,True)
    add('表 ')
    add()._r.append(node('fldChar',fldCharType='begin'))
    instr=node('instrText');instr.set(qn('xml:space'),'preserve');instr.text=' SEQ Table \\* ARABIC '
    add()._r.append(instr);add()._r.append(node('fldChar',fldCharType='separate'));add(str(i));add()._r.append(node('fldChar',fldCharType='end'))
    add('　'+text)
def tb(body,widths,align):
    t=D.add_table(rows=len(body),cols=len(widths));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
    pr=t._tbl.tblPr
    b=node('tblBorders')
    for key in ('top','left','bottom','right','insideH','insideV'):
        b.append(node(key,val='single' if key in ('top','bottom') else 'nil',sz=12,color='000000'))
    pr.append(b)
    pad=node('tblCellMar')
    for key,sz in [('top',50),('bottom',50),('left',85),('right',85)]:pad.append(node(key,w=sz,type='dxa'))
    pr.append(pad)
    for c,w in zip(t.columns,widths):c.width=Mm(w)
    for i,row in enumerate(t.rows):
        prop=row._tr.get_or_add_trPr();prop.append(node('cantSplit'))
        if not i:prop.append(node('tblHeader'))
        for j,c in enumerate(row.cells):
            c.width=Mm(widths[j]);c.vertical_alignment=VA.CENTER
            if not i:
                cb=node('tcBorders');cb.append(node('bottom',val='single',sz=6,color='000000'))
                c._tc.get_or_add_tcPr().append(cb)
            p=form(c.paragraphs[0],align[j],line=18 if not i else 17)
            p.paragraph_format.keep_with_next=not i
            face(p.add_run(body[i][j]),11 if not i else 10.5,not i)
def note(txt,first=False):
    p=form(D.add_paragraph(),A.JUSTIFY,6 if first else 1,0,16)
    p.paragraph_format.left_indent=Pt(21)
    if first:p.paragraph_format.first_line_indent=Pt(-21)
    face(p.add_run(('注　' if first else '')+txt),10)
cap(1,'运行风与七度设防地震组合作用下原塔的响应极值')
tb(table1,[46,44,19,27,24],[A.LEFT,A.LEFT,A.CENTER,A.RIGHT,A.RIGHT])
note('A100 原塔法兰沿厚度划分为 6 层单元。工况 WE_114_D05 采用 11.4 m/s 正常湍流，风加载 30 s 后输入七度设防候选记录 D05 的两个水平分量。',True)
note('时刻自风加载起算，取值范围为 30.000～134.995 s。先将重力平衡末态应力张量与动力应力增量张量相加，再求等效应力和主应力。主应力以拉为正、压为负。各指标分别取极值。')
note('法兰内区取 4 个单元的 32 个积分点，外区取 2 个单元的 16 个积分点。监测点未覆盖法兰全周。')
cap(2,'同一组合工况下响应极值对结构参数的局部敏感系数')
tb(table2,[66,32,32,30],[A.LEFT,A.RIGHT,A.RIGHT,A.RIGHT])
note('S01 和 C31 的弹性模量分别取 206 GPa 和 36.5 GPa，筋束初应力取 1280 MPa。每次仅对一个参数作 ±1% 扰动，改变初应力时同时调整 36 束筋。',True)
note('采用中心差分，以高、低两档响应极值之差除以基准响应极值的 2%，得到无量纲敏感系数。最小主应力按负值计算，系数为正表示参数增大时压应力幅值增大。')
note('钢塔底节、混凝土顶节、塔顶环及筋束通常每 0.25 s 取样，法兰监测点和机组参考点分别每 0.05 s 和 0.005 s 取样。系数仅适用于该工况及基准参数邻域。')
D.save('tables.docx')
R=Document('tables.docx')
for tab,match in zip(R.tables,[table1,table2]):
    assert [[c.text for c in row.cells] for row in tab.rows]==match
print('PASS: independently recomputed 24 coefficients; verified 8 extrema and times; 15 contributions and 35 component envelopes matched.')
print(table2)

