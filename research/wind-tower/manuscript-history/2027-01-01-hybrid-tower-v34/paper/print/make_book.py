"""Produce the anonymous academic review DOCX, using the studio text and the draft04 page specification.
python3 paper/print/make_book.py FILE.docx [page-cache.json] [--source PATH]
"""
from pathlib import Path as P
import io,sys,zipfile,json,re,os,hashlib,argparse,collections,unicodedata,math
from datetime import datetime, timezone
from lxml import etree as X
from docx import Document
from docx.shared import Pt, Mm, RGBColor
from docx.oxml import OxmlElement as OX
from docx.oxml.ns import qn
from docx.enum.text import WD_TAB_ALIGNMENT as A, WD_TAB_LEADER as L
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from math_native import convert,build
from PIL import Image
from copy import deepcopy

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('dest',type=P);parser.add_argument('pgmap',type=P,nargs='?')
parser.add_argument('--source',type=P,default=P(__file__).resolve().parents[2]/'source')
args=parser.parse_args()
basepath=args.source
m=json.loads((basepath/'manuscript.json').read_text('utf8'))
cs=m['chapters'];front=cs[0]['blocks'];B=[b for c in cs[1:] for b in c['blocks']]
dest=args.dest;dest.parent.mkdir(exist_ok=True,parents=True)
pgmap=json.loads(args.pgmap.read_text('utf8')) if args.pgmap else {}
d=Document()
meta=d.core_properties
meta.author='';meta.last_modified_by='';meta.title=m['title'];meta.subject='硕士专业学位论文（学术校阅稿）'
meta.comments='2027年1月校阅稿。供学术讨论，未签署、未提交。'
meta.keywords=next(b['text'] for b in front if b['kind']=='keywords')
meta.language='zh-CN'
meta.created=meta.modified=datetime(2027,1,1,tzinfo=timezone.utc)
CN='宋体';HEI='黑体';EN='Times New Roman'
RUN=12
def add(pa,tag,**kv):
    o=OX(tag)
    for k,v in kv.items():o.set(qn(('w:' if ':' not in k else '')+k),str(v))
    pa.append(o);return o

def font(r,sz=RUN,cn=CN,bold=False,sup=False,en=EN,italic=False):
    r.font.name=en;r.font.size=Pt(sz);r.font.bold=bold;r.font.italic=italic;r.font.color.rgb=RGBColor.from_string('000000')
    if sup:r.font.superscript=True
    pr=r._element.get_or_add_rPr();rf=pr.rFonts
    rf.set(qn('w:eastAsia'),cn);rf.set(qn('w:cs'),en)
    for t in ('asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme'):
        rf.attrib.pop(qn('w:'+t),None)
    lang=pr.find(qn('w:lang'))
    if lang is None:add(pr,'w:lang',val='en-US',eastAsia='zh-CN')
    return r

def pr(p,align=3,line=20,pre=0,post=0,ind=0,next=False,together=False,br=False):
    f=p.paragraph_format;f.alignment=align;f.space_before=Pt(pre);f.space_after=Pt(post)
    f.first_line_indent=Pt(ind);f.line_spacing=Pt(line) if line else 1.0
    f.keep_with_next=next;f.keep_together=together;f.page_break_before=br;f.widow_control=True
    pp=p._p.get_or_add_pPr()
    for t in ('autoSpaceDE','autoSpaceDN','snapToGrid','overflowPunct','wordWrap'):add(pp,'w:'+t,val=0)
    return p
def p(*args,style=None,**kw):return pr(d.add_paragraph(style=style),*args,**kw)

def field(pp,code,txt='1',sz=10.5):
    rr=font(pp.add_run(),sz);add(rr._r,'w:fldChar',fldCharType='begin')
    tag=add(rr._r,'w:instrText');tag.set(qn('xml:space'),'preserve');tag.text=' '+code+' '
    add(rr._r,'w:fldChar',fldCharType='separate');font(pp.add_run(str(txt)),sz)
    add(pp.add_run()._r,'w:fldChar',fldCharType='end')
def setup(sec,num=None):
    sec.page_width=Mm(210);sec.page_height=Mm(297)
    sec.top_margin=sec.bottom_margin=Mm(35);sec.left_margin=sec.right_margin=Mm(32)
    sec.header_distance=Mm(26);sec.footer_distance=Mm(24)
    for node in sec._sectPr.xpath('./w:docGrid|./w:pgNumType'):sec._sectPr.remove(node)
    if num:
        sec.header.is_linked_to_previous=False;sec.footer.is_linked_to_previous=False
        hd=pr(sec.header.paragraphs[0],1,14)
        font(hd.add_run('武汉理工大学硕士学位论文'),10.5)
        pp=hd._p.get_or_add_pPr()
        add(add(pp,'w:pBdr'),'w:bottom',val='single',sz=5,space=3,color='000000')
        ft=pr(sec.footer.paragraphs[0],1,14)
        field(ft,'PAGE'+(' \\* ROMAN' if num=='upperRoman' else ''),'I' if num=='upperRoman' else '1')
        q=add(sec._sectPr,'w:pgNumType',fmt=num,start=1)
        sec._sectPr.remove(q);sec._sectPr.insert_element_before(q,'w:cols','w:docGrid')
def newsec(num):
    s=d.add_section(WD_SECTION.NEW_PAGE)
    pr(d.paragraphs[-1],0,1);font(d.paragraphs[-1].add_run(''),1)
    setup(s,num)
def style(n,sz,face,bold=False):
    sty=d.styles[n] if n in d.styles else d.styles.add_style(n,WD_STYLE_TYPE.PARAGRAPH)
    font(sty,sz,face,bold)
    if n!='Normal':sty.base_style=d.styles['Normal']
    f=sty.paragraph_format;f.first_line_indent=Pt(0);f.space_before=Pt(0);f.space_after=Pt(0);f.line_spacing=Pt(20)
    return sty
style('Normal',RUN,CN)
hsize=[18,16,14]
for i,size in enumerate(hsize,1):style('Heading '+str(i),size,HEI)
for k,sz,fam in [('图题',10.5,CN),('表题',10.5,CN),('英文图表题',10,CN),('表注',10.5,CN),('参考条目',10.5,CN),('表体',10.0,CN),('学位论文正文',12,CN),('编号公式',12,CN)]:
    style(k,sz,fam)
for i in range(1,4):style('TOC '+str(i),11,CN)
settings=d.settings.element
for tag in ['trackRevisions','doNotHyphenateInCaps','updateFields']:
    for e in settings.xpath('./w:'+tag):settings.remove(e)
add(settings,'w:doNotAutoCompressPictures')
add(settings,'w:autoHyphenation',val=0)
# Markers and links remain local. Only cited DOI / article addresses are external.
def headtext(tx):
    if re.match(r'第[一二三四五六]章 ',tx):return str('一二三四五六'.index(tx[1])+1)+' '+tx[4:]
    return tx
heads=[(b['id'],int(b['kind'][1]),headtext(b['text'])) for b in B if b['kind'] in ('h1','h2','h3')]
number={key:i+1 for i,(key,_,_) in enumerate(heads)}
dest.with_suffix('.headings.json').write_text(json.dumps(heads,ensure_ascii=False,indent=1),'utf8')
marknum={};usedlinks=collections.Counter();anchors={}
def begin(q,name):
    assert name not in marknum,name
    marknum[name]=len(marknum)+1
    add(q._p,'w:bookmarkStart',id=marknum[name],name=name)
def end(q,name):add(q._p,'w:bookmarkEnd',id=marknum[name])
def anchor(s):return s.replace('-','_').replace('.','_').replace('图','fig').replace('表','tab')
for b in B:
    if b.get('equation_latex'):anchors['式（'+b['equation_label']+'）']='eq'+anchor(b['equation_label'])
    if b['kind'] in ('figure','caption'):
        t=b['text'].split('　')[0];anchors[t]=anchor(t)
    if b['kind']=='reference':
        k=b['text'].split(']')[0][1:];anchors['['+k+']']='ref'+k
    if b['kind'] in ('h2','h3'):
        anchors['第'+b['text'].split(' ')[0]+'节']='sec'+str(number[b['id']])
def attach(pp,r,name,is_url=False):
    if is_url:
        rel=d.part.relate_to(name,RT.HYPERLINK,is_external=True)
        link=add(pp._p,'w:hyperlink',**{'r:id':rel})
    else:
        link=add(pp._p,'w:hyperlink',anchor=name,history=1)
        usedlinks[name]+=1
    link.append(r._r)
def nosplit(txt):
    # Prevent detached signs and SI units, but keep ordinary spacing breakable.
    txt=re.sub(r'(?<=\d) (?=\d{3}(?:\D|$))','\u00a0',txt)
    txt=re.sub(r'(?<=\d) (?=(?:mm|MPa|kg|kN|MN|kW|MW|GW|Hz|s|m|N|GPa|Pa|m/s|km|rad|kJ|t)(?![a-zA-Z]))','\u00a0',txt)
    return txt.replace("万kW","万\u00a0kW")
tokens=re.compile(r'(\[\d+(?:[,\-–]\d+)*\]|(?:图|表)\d+-\d+|式（\d+-\d+）|第\d+(?:\.\d+)+节)')
def write(pp,txt,sz=RUN,cn=CN,bold=False,as_ref=False,auto=True,selftarget=None):
    vals=tokens.split(txt) if auto else [txt]
    for j,v in enumerate(vals):
        if not v:continue
        target=anchors.get(v)
        citation=v.startswith('[') and j%2
        sup=citation and not as_ref and not vals[j-1].endswith(('文献','参考文献','见','资料','式'))
        if citation:
            for part in re.split(r'(\d+)',v):
                if not part:continue
                r=font(pp.add_run(part),sz,cn,bold,sup)
                if part.isdigit() and '['+part+']' in anchors:attach(pp,r,'ref'+part)
        else:
            subscript='ᵢᵣᵤᵥᵦ₀₁₂₅ₓₕₖₗₘₙₚₜⱼ𝓏∥⊥ᴮ'
            if not j%2 and not as_ref and ('_' in v or any(u in v for u in subscript)):
                for k,x in enumerate(re.split(r'([adkgK]_[gABJ]|[A-Za-zα-ω][̃̄]?['+subscript+r']+)',v)):
                    if not x:continue
                    if k%2:
                        sp=2 if x[1] in '_̃̄' else 1
                        font(pp.add_run(x[:sp].rstrip('_')),sz,cn,bold,italic=True)
                        tail=unicodedata.normalize('NFKC',x[sp:]).replace('β','b').replace('∥','‖')
                        font(pp.add_run(tail),sz,cn,bold,italic=tail.isalpha() and tail!='B').font.subscript=True
                    else:font(pp.add_run(nosplit(x)),sz,cn,bold)
                continue
            r=font(pp.add_run(nosplit(v)),sz,cn,bold)
            if j%2 and target and target!=selftarget and not vals[j-1].endswith('原'):attach(pp,r,target)
    return pp

# Anonymous cover
setup(d.sections[0])
q=p(1,0,21,14)
im=q.add_run().add_picture(str(basepath/'school-name.png'),width=Mm(110))
im._inline.docPr.set('descr','武汉理工大学')
write(p(1,32,6,0),'硕 士 专 业 学 位 论 文',20,HEI)
write(p(1,23,9,0),'（学术校阅稿）',14)
title=m['title'].replace('下钢','下\n钢').replace('动力响应及','动力响应\n及')
assert title.replace('\n','')==m['title']
write(p(1,38,94),title,22,HEI)
title_en=m['title_en'].replace('a Steel','a\nSteel').replace('Tower under','Tower\nunder')
write(p(1,20,31),title_en,14,CN,True)
write(p(1,25,114),'二〇二七年一月',16)
newsec('upperRoman')
lang='cn';ih=0
for b in front[1:]:
    tx=b['text']
    if b['kind']=='h1':
        lang='en' if tx=='Abstract' else 'cn'
        write(p(1,26,1,13,next=True,br=ih>0),tx,18,HEI,lang=='en')
        ih+=1
    elif b['kind']=='keywords':
        sz=11.5 if lang=='en' else 12
        q=p(0,18.0 if lang=='en' else 20,6,together=True)
        write(q,'关键词：' if lang=='cn' else 'Keywords: ',sz,HEI,lang=='en')
        write(q,tx,sz)
    elif lang=='cn':write(p(3,20,0,0,24),tx)
    else:write(p(3,17.5,0,0,23),tx,11.5)

# PAGEREF fields have readable cached results even before Word recalculates.
for j,(k,lev,tx) in enumerate(heads):
    pp=p(0,18.35,3 if lev==1 else 0,0,next=lev==1,together=True,br=j in {31,64,94},style='TOC '+str(lev))
    pp.paragraph_format.left_indent=Mm([0,6,12][lev-1])
    pp.paragraph_format.tab_stops.add_tab_stop(Mm(145.2),A.RIGHT,L.DOTS)
    key='sec'+str(number[k])
    attach(pp,font(pp.add_run(tx),[12,11,10.5][lev-1],HEI if lev==1 else CN),key)
    font(pp.add_run('\t'),10.5)
    field(pp,'PAGEREF '+key+' \\h',str(pgmap.get(k,1)))
newsec('decimal')
def heading(x):
    n=int(x['kind'][-1]);tx=headtext(x['text']);key=x['id']
    pp=p(1 if n==1 else 0,[27,23,21][n-1],[5,8,5][n-1],[23,12,7][n-1],next=True,together=True,
         br=(n==1 and key!=heads[0][0]) or tx.startswith('4.7 '),style='Heading '+str(n))
    tag='sec'+str(number[key]);begin(pp,tag)
    write(pp,tx,hsize[n-1],HEI,auto=False)
    end(pp,tag)
def cap(b,fig=False):
    tx=b['text'];tag=re.match(r'[表图]\s*(\d+-\d+)',tx)[1]
    name=anchor(tx.split('　')[0])
    q=p(1,15.5,2 if fig else 5,0,next=True,together=True,style='图题' if fig else '表题')
    begin(q,name);write(q,tx,10.5,selftarget=name);end(q,name)
    txt=('Fig. ' if fig else 'Table ')+tag+'  '+b['en'].strip()
    write(p(1,13.5,0,6 if fig else 4,next=not fig,together=True,style='英文图表题'),txt,10)
    return tag
def fig(b):
    target=basepath/b['figure_asset']
    with Image.open(target) as src:w,h=src.size
    ident=b.get('original_tag',b['text'].split('　')[0][1:]);width=145.2;maxh=156
    if 'mode-' in str(target):maxh=84
    maxh={'2-1':163,'3-4':126,'5-4':85,'5-5':85,'5-6':85,'5-12':151}.get(ident,maxh)
    width={'1-3':114,'2-8':131,'5-9':137}.get(ident,width)
    wd=min(width,maxh*w/h)
    pp=p(1,0,4,0,next=True,together=True)
    inline=pp.add_run().add_picture(str(target),width=Mm(wd))
    inline._inline.docPr.set('descr',b['text'])
    cap(b,True)

# Three-rule tables. Widths belong to the current numbering.
def u(v):
    return sum((1 if ord(x)>255 else (.5 if x.isdigit() else .29 if x in ' il.()' else .56)) for x in v)
def is_note(b):return b.get('role')=='note' or b.get('text','').startswith(('注　','注：','注 '))
overrides={
    '1-1':[42,54,50],'1-2':[15,32,66,33],'2-10':[31,35,43,37],'3-11':[42,42,62],
    '2-1':[28,66,52],'2-2':[15,26,22,23,30,30],'2-4':[19,13,23,14,25,52],
    '3-5':[24,16,23,40,43],'3-7':[12,20,43,17,18,18,18],
    '4-1':[27,45,74],'4-3':[23,21,24,24,27,27],'4-5':[56,23,23,22,22],
    '4-7':[13,12,28,21,23,24,25],'4-8':[14,21,35,35,41],'4-9':[42,17,17,17,27,26],
    '4-11':[13,22,20,29,31,31],'4-12':[44,18,18,19,22,25],'4-13':[36,21,24,22,18,25],
    '4-14':[43,18,18,25,42],'4-15':[22,12,13,17,20,21,22,19],'4-19':[12,34,34,18,24,24],
    '5-2':[30,17,17,17,20,20,25],'5-3':[29,10,26,26,29,26],'5-9':[25,22,22,22,29,26],
    '5-14':[78,34,34],'5-13':[12,15,24,24,24,26,21]}
def table(b,tag,has_note):
    actual_tag=tag
    tag=b.get('original_tag','new' if b['id'].startswith('v34-') else actual_tag)
    a=b['rows'];n=len(a[0]);tf=d.add_table(len(a),n)
    tf.alignment=WD_TABLE_ALIGNMENT.CENTER;tf.autofit=False
    sz=10.5 if n<6 else 10
    if tag in ['3-7','3-4','3-5','4-11','5-2','4-8','5-9','5-13','4-3','4-9','4-12','4-14','4-15'] or n>=7:sz=9.5
    if tag=='2-2':sz=10
    if tag in ('1-1','4-1'):sz=9.5
    if tag=='3-7':sz=9
    hsum=[max(u(text) for text in col) for col in zip(*a)]
    w=overrides.get(tag,b.get('widths',[max(3.7,g+.95) for g in hsum]))
    w=[v/sum(w)*145.5 for v in w]
    assert len(w)==n,(tag,n)
    prp=tf._tbl.tblPr
    borders=add(prp,'w:tblBorders')
    for z in ('top','left','bottom','right','insideH','insideV'):
        add(borders,'w:'+z,val='single' if z in ('top','bottom') else 'nil',sz=10 if z in ('top','bottom') else 0,color='000000')
    mar=add(prp,'w:tblCellMar')
    for z in ('top','bottom','left','right'):add(mar,'w:'+z,w=0 if z in ('top','bottom') else (26 if tag=='3-7'else 37),type='dxa')
    add(prp,'w:tblCaption',val='表'+actual_tag)
    for ix,ww in enumerate(w):tf.columns[ix].width=Mm(ww)
    for i,row in enumerate(tf.rows):
        tr=row._tr.get_or_add_trPr();add(tr,'w:cantSplit')
        if i==0:add(tr,'w:tblHeader')
        for j,cell in enumerate(row.cells):
            cell.width=Mm(w[j]);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            x=a[i][j]
            if tag=='1-1' and (i>=12 or i==7) and j==0:x=x.replace('、','、\n')
            # Balance long labels at phrase boundaries without changing cell contents.
            x={
                '塔高158 m，混凝土段112 m，法兰0.10 m，钢筒45.90 m':'塔高158 m，混凝土段112 m，\n法兰0.10 m，钢筒45.90 m',
                '160 m级混塔的分项加载与同时加载':'160 m级混塔的分项加载\n与同时加载',
                '划分复现模型及整机模型，比较静力、振型及离散变化':'划分复现模型及整机模型，\n比较静力、振型及离散变化',
                '限定机组状态、地震水准与时标，核对作用点和目标谱':'限定机组状态、地震水准与时标，\n核对作用点和目标谱',
                '固定构造，改变荷载，按全时程极值核对最少时段和漏峰界':'固定构造，改变荷载，按全时程\n极值核对最少时段和漏峰界',
                '固定输入，分别改变法兰与邻段，按初态和扰动比较，检查跨荷载误差':'固定输入，分别改变法兰与邻段，按\n初态和扰动比较，检查跨荷载误差',
                '等效梁、重算振型，停转自由衰减':'等效梁、重算振型，\n停转自由衰减',
                '同一原塔加密模态阶数':'同一原塔加密\n模态阶数',
                '同一模型内的静力与模态对照':'同一模型内的静力\n与模态对照',
                '沿高响应、截面内力、同构造风震增量':'沿高响应、截面内力、\n同构造风震增量',
                '动力新增塑性与接缝开口':'动力新增塑性\n与接缝开口',
                '法兰13 824个实体，每条截线12个积分点':'法兰13 824个实体，\n每条截线12个积分点',
                '不同网格同一单元号的应力差':'不同网格同一\n单元号的应力差',
                '指定界面可分离，分组设置材料和摩擦':'指定界面可分离，\n分组设置材料和摩擦',
                '同一接触副的同位开距及压力':'同一接触副的\n同位开距及压力',
                'IEC 61400-1:2019第11.6节[82]':'IEC 61400-1:2019\n第11.6节[82]',
                'GB 55002—2021第4.2.1、4.3.2条[93]':'GB 55002—2021\n第4.2.1、4.3.2条[93]',
                '每对按3个幅值、4个转角和3个时刻重建，共7 308项':'每对按3个幅值、4个转角和3个时刻\n重建，共7 308项',
                '3 档风速、2 类湍流、每档每类 6 个种子':'3 档风速、2 类湍流、\n每档每类 6 个种子',
                '40、50 m/s各3、12条，另补40 m/s正偏航1条':'40、50 m/s各3、12条，\n另补40 m/s正偏航1条',
                '3 档正常湍流风与 7 条七度设防候选记录':'3 档正常湍流风与 7 条\n七度设防候选记录',
                '15 条风时程、7 条八度罕遇候选记录':'15 条风时程、7 条\n八度罕遇候选记录',
                '运行风13条，停驻风16条，各取7条相应水准的地震记录':'运行风13条，停驻风16条，\n各取7条相应水准的地震记录',
                '哪些响应可在模型间比较':'哪些响应可在\n模型间比较',
                '两类输入如何同步':'两类输入\n如何同步',
                '哪些时段代表局部峰值':'哪些时段代表\n局部峰值',
                '改进何处，代价在哪里':'改进何处，\n代价在哪里',
                '频率、有效质量、反力':'频率、有效质量、\n反力',
                '力矩残差、方向谱偏差':'力矩残差、\n方向谱偏差',
                '沿高响应、分项漏峰率':'沿高响应、\n分项漏峰率',
                '厚向应力、筋力、开距、估计误差':'厚向应力、筋力、\n开距、估计误差',
                '全窗误差中位数':'全窗误差\n中位数',
                '全窗误差最大值':'全窗误差\n最大值',
                '峰值幅值误差最大值':'峰值幅值误差\n最大值',
                '瞬时误差最大值':'瞬时误差\n最大值',
                'GB/T 50011—2010（2024年版）第5.4.1条[92]':'GB/T 50011—2010\n（2024年版）\n第5.4.1条[92]',
                'NB/T 11600—2024[95]和NB/T 10907—2021[68]':'NB/T 11600—2024[95]\n和NB/T 10907—2021[68]',
                '上部集中质量与文献一致':'上部集中质量\n与文献一致',
                '三类作用下的截断敏感性':'三类作用下的\n截断敏感性',
                '同网格的构造和材料对照':'同网格的构造\n和材料对照',
                '扩展组合与因素比较':'扩展组合与\n因素比较',
                '运行风与D05组合':'运行风与\nD05组合',
                '组合1.00 s选帧':'组合1.00 s\n选帧',
            }.get(x,x)
            if tag=='5-2' and i==0 and j in (1,2,3):x=x[:2]+'\n'+x[2:]
            if tag=='5-2' and i==0 and j in (4,5):x=x[:2]+'\n'+x[2:]
            if tag=='5-3' and i and x=='八度罕遇研究输入':x='八度罕遇\n研究输入'
            align=0 if i and u(x)>11 and re.search('[一-龥]',x) else 1
            if i and tag in ['1-1','4-1']:align=0 if j or tag=='1-1' else 1
            if i==0:add(add(cell._tc.get_or_add_tcPr(),'w:tcBorders'),'w:bottom',val='single',sz=5,color='000000')
            before=1.17 if len(a)>16 else 2.15
            pp=pr(cell.paragraphs[0],align,sz+3.55,before,before,next=i+1<len(a) or has_note,together=True)
            pp.style=d.styles['表体'];pp.paragraph_format.widow_control=False
            write(pp,x,sz,HEI if i==0 else CN,False,True)
def ref(b):
    y=b['text'].split('] ',1);k=y[0][1:]
    pp=p(0,16.8,0,1.5,-26,together=True,style='参考条目')
    pp.paragraph_format.left_indent=Pt(26);pp.paragraph_format.tab_stops.add_tab_stop(Pt(26),A.LEFT)
    name='ref'+k
    begin(pp,name);font(pp.add_run(y[0]+']\t'),10.5);end(pp,name)
    last=0;t=y[1]
    for u in re.finditer(r'https?://[^\s]+|(?<=DOI: )10\.\d{4,9}/[^\s]+',t):
        v=u.group(0).rstrip('.。');target=v if v.startswith('http') else 'https://doi.org/'+v
        write(pp,t[last:u.start()],10.5,auto=False)
        attach(pp,font(pp.add_run(v),10.5),target,True)
        last=u.start()+len(v)
    write(pp,t[last:],10.5,auto=False)

eqs=[x['equation_latex'] for x in B if x.get('equation_latex')]
M=iter(convert(eqs));vtable=None
for i,b in enumerate(B):
    kind=b['kind'];tx=b.get('text','')
    prev=B[i-1] if i else {}
    nxt=B[i+1] if i+1<len(B) else {}
    if kind in ('h1','h2','h3'):heading(b)
    elif b.get('equation_latex'):
        label=b['equation_label'];q=next(M)
        n=len(''.join(q.itertext()))
        size=9.5 if n>65 else 10.5 if n>45 else 11.5
        para=build(d,q,label,size,center=72,right=145.0)
        para.style=d.styles['编号公式']
        name='eq'+anchor(label);begin(para,name);end(para,name)
        if nxt.get('text','').startswith(('式中','其中')):para.paragraph_format.keep_with_next=True
    elif kind=='figure':fig(b)
    elif kind=='caption':vtable=cap(b)
    elif kind=='table':
        assert vtable is not None;table(b,vtable,is_note(nxt));vtable=None
    elif kind=='reference':ref(b)
    else:
        assert kind=='text' and tx.strip(),b
        if is_note(b):
            pp=p(3,16,3,4,0,together=True,style='表注');write(pp,tx,10.5)
        else:
            pp=p(3,20,4 if i and prev.get('kind')=='table' else 0,0,24,style='学位论文正文')
            write(pp,tx)
            if nxt.get('equation_latex') and len(tx)<150 or b['id']=='adv31-ch1-route-text':
                pp.paragraph_format.keep_with_next=True

# Twentieths of a point, for broken units, references or dropped line-end punctuation in Writer.
# Track whole paragraphs. No forced line breaks, glyph substitutions or invisible spacers.
tracking=json.loads(P(__file__).with_name('wrap_adjustments.json').read_text('utf8'))
for para in d.paragraphs:
    if para.style.name not in ('学位论文正文','表注'):continue
    key=re.sub(r'\s+','',unicodedata.normalize('NFKC',para.text)).replace('‖','∥')[:32]
    if key in tracking:
        for node in para._p.xpath('.//w:rPr'):
            sp=add(node,'w:spacing',val=tracking[key])
            node.remove(sp);node.insert_element_before(sp,'w:sz','w:szCs','w:vertAlign','w:lang')
assert not (usedlinks.keys()-marknum.keys()),(usedlinks.keys()-marknum.keys())
counts=json.loads((basepath/'evidence/layout_counts.json').read_text(encoding='utf-8'))
assert len(d.tables)==counts['table'] and len(d.inline_shapes)==counts['figure']+1 and len(eqs)==counts['equations']
buf=io.BytesIO();d.save(buf)
# Remove built-in Office thumbnails, timestamps and template properties.
with zipfile.ZipFile(buf) as src,zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=8) as out:
    for path in src.namelist():
        data=src.read(path)
        if path.startswith('docProps/thumbnail'):continue
        if path=='_rels/.rels':
            obj=X.fromstring(data)
            for x in list(obj):
                if 'thumbnail' in x.attrib.get('Target',''):obj.remove(x)
            data=X.tostring(obj,encoding='UTF-8',xml_declaration=True,standalone=True)
        out.writestr(zipfile.ZipInfo(path,(2027,1,1,2,0,0)),data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=8)
print('DOCX',dest,'tables',len(d.tables),'paragraphs',len(d.paragraphs),'equations',len(eqs),'headings',len(heads),'images',len(d.inline_shapes),'anchors',len(marknum),'links',sum(usedlinks.values()),'bytes',dest.stat().st_size)
