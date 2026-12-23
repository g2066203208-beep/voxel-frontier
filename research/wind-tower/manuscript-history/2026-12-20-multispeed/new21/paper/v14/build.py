"""Build the V14 review manuscript and Word file from the published V13.
python build.py. Export print/Thesis.docx with the same Writer profile or Word.
"""
from pathlib import Path
from copy import deepcopy
from docx import Document
from docx.shared import Cm
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.enum.text import WD_ALIGN_PARAGRAPH
import re,hashlib,json,csv,zipfile
root=Path(__file__).resolve().parent
hist=root/'history14'
old=root.parent/'v13'
out=root/'print';out.mkdir(exist_ok=True)
source='manuscript-advisor-v31.json'
def sha(file):return hashlib.sha256(file.read_bytes()).hexdigest()
def read(src):
    with src.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
assert sha(old/source)=='7ac93ed110590030b54755ae540e41a621534eed9b361696e51d9ede0f5b390c'
assert sha(old/'print/Thesis.docx')=='502c7af625a4046098ee84ad955e915262fbda847e08ebeb19326c9d8f8cfa5a'
m=json.loads((old/source).read_bytes())
m['online_revision']=dict(version='V31-R52-14',date='2026-12-21',base_commit='91d08ff10bee4f9b2717423969fd69dac76b4c1e',
    base_sha256=sha(old/source),scope='第五章选帧与原改评价、起震时刻敏感性及结论。沿用五档风、EQ07、两种构造的原生模态扰动结果。')
m['publication_state']['label_zh']='匿名审阅稿 V31-R52-14，钢混结合部选帧与起震时移。'
doc=Document(old/'print/Thesis.docx')
pp=list(doc.paragraphs)
blocks=m['chapters'][5]['blocks']
B={x['id']:x for c in m['chapters'] for x in c['blocks']}
def locate(t):
    matching=[a for a in pp if a.text==t]
    assert len(matching)==1,(t[:38],len(matching))
    return matching[0]
def set_text(p,t):
    assert len(p.runs)==1,(p.text[:40],len(p.runs))
    p.runs[0].text=t
def replace(key,t):
    old=B[key]['text']
    if '\n' not in old:
        set_text(locate(old),t)
    else:
        assert len(old.splitlines())==len(t.splitlines())
        for a,b in zip(old.splitlines(),t.splitlines()):
            if a!=b:set_text(locate(a),b)
    B[key]['text']=t
    if 'figure_caption_match' in B[key]:B[key]['figure_caption_match']=t
def insert_before(p,base):
    el=deepcopy(base._p)
    p._p.addprevious(el)
    return Paragraph(el,p._parent)
def body(p,t):
    para=insert_before(p,pp[1024])
    set_text(para,t)
    return para
def txt(key,t):return dict(B['joint10-limit'],id='v14-'+key,text=t)
def caption(p,t):
    para=insert_before(p,pp[1015]);set_text(para,t);return para
series=read(hist/'paired_fields.csv')
assert len(series)==105 and min(float(a['delta_ratio'])for a in series)>0
assert len(read(hist/'paired.csv'))==2005
sites=[z for z in read(hist/'fixed_site.csv') if z['wind_t_s']=='129' and z['site']=='5005/IP7' and z['mm']=='100']
assert [round(float(z['cross_MPa2']))for z in sites]==[-8827,15852]
assert round(float(sites[1]['quake_sq_MPa2'])-float(sites[0]['quake_sq_MPa2']))==391
obs={(x['case'],int(float(x['t_s']))):x for x in read(root/'transfer14/events.csv')}
rows=[['工况','时刻\ns','内厚\nmm','法兰全区','法兰外缘','钢塔底节','混凝土顶节']]
for case,t in [('W09',262),('E07',97),('E07',107),('C09',126),('C09',131),('C11',126)]:
    q=obs[case,t]
    for mm in ['100','120']:
        rows.append([case,str(t),mm]+[f"{float(q[k+'_'+mm]):.3f}"for k in ('plate_MPa','outer_MPa','s01_vm_MPa','c31_Smax_MPa')])
replace('r52-norm-cap','表5-13（a）　额定风与EQ07三类作用下的法兰峰值及名义应力比')
replace('joint10-limit','表5-13（b）列出9.344 m/s单风、EQ07单震、两者组合及额定组合的同刻结果。前三个应力列取各区最大等效应力，末列取最大主应力。时刻按各步计，内厚指内环厚度。原构造额定单风缺少相邻构件应力场，故未列入。')
at=pp[1025]
cap='表5-13（b）　法兰及相邻构件在不同控制时刻的应力（MPa）'
caption(at,cap)
tmpl=doc.tables[78];tab=deepcopy(tmpl._tbl);at._p.addprevious(tab);tb=Table(tab,tmpl._parent)
assert len(tb.rows)==4
for i in range(len(rows)-4):
    tb.rows[-1]._tr.addprevious(deepcopy(tb.rows[1]._tr))
for i,row in enumerate(rows):
    for j,val in enumerate(row):
        c=tb.cell(i,j)
        fp=c.paragraphs[0]
        for run in fp.runs[1:]:fp._p.remove(run._r)
        fp.runs[0].text=val
        if i<len(rows)-1:fp.paragraph_format.keep_with_next=True
after='单震中，外缘、钢塔底节和混凝土顶节的上述应力均比全法兰晚10 s达峰。若仅取107 s的弯矩峰值帧，原构造和IR120的全区峰值将分别低估2.685和2.124 MPa。C09的两组峰时相差5 s。加厚后，外缘需求上升，钢塔底节需求反而略降，可见外缘应力增幅不能直接用于估算相邻塔壁的应力变化。'
body(at,after)
ix=blocks.index(B['j21-h546'])
blocks[ix:ix]=[dict(B['r52-norm-cap'],text=cap,id='v14-neighbour-caption'),
               dict(B['r52-norm-tab'],rows=rows,id='v14-neighbour'),txt('neighbour-text',after)]
replace('j21-additional','15 m/s组合下，法兰全区与两侧合弯矩在126 s同时达峰。24 m/s组合下，两构造全区在130 s均由半径1.728 m的5029号单元第7积分点控制。至143 s，两侧弯矩与外缘应力达到峰值，原构造的全区控制点已移至半径2.121 m处。此时原构造与IR120的全区最大等效应力为344.942和322.529 MPa，名义应力比由1.0951降至1.0933。若按全区各自峰值351.294和329.599 MPa比较，应力比则由1.1152升至1.1173。仅按弯矩峰时选帧会改变对加厚效果的判断。两组峰时相差13 s，不能解释为传力滞后。')
for key in ('r53-anchor-peeq','r53-anchor-peeq-analysis','r53-joint-native','reset-joint-meaning'):
    oldt=B[key]['text'];newt=oldt.replace('图5-16','图5-17').replace('图5-15','图5-16')
    replace(key,newt)
for el in doc.element.body.iter(qn('wp:docPr')):
    v=el.get('descr','')
    if '图5-1' in v:el.set('descr',v.replace('图5-16','图5-17').replace('图5-15','图5-16'))
at=locate(B['reset-risk']['text'])
at.paragraph_format.page_break_before=True
pre=[
'为检验30 s起震的取值对构造评价的影响，保持各档风时程、双水平EQ07及其幅值不变，仅改变起震时刻。取30～50 s，跨度约为塔身一阶周期的3倍。利用平衡态附近线性系统的时移性质，在风时程中按起震时刻平移单震扰动，逐积分点合成初态、风致和地震引起的六个应力分量，再求等效应力。',
'全法兰55 296个积分点按1 s间隔取21个起震时刻，各取震后0～228 s的229帧。另在48个积分点上，将起震时刻与响应的取样间隔均缩短至0.05 s，比较震后0～228.95 s。按30 s起震回代，十组全场等效应力与原组合步逐点之差均小于0.000011 MPa。']
post=[
'图5-15（a）的竖线表示原构造全区峰值范围，圆点为30 s起震的结果。24 m/s时，起震时刻由30 s移至34 s，全区峰值由351.294增至367.193 MPa，增幅4.53%。统一改取风时程50～258 s，全区和外缘峰值均不变。',
'固定原构造5005号单元第7积分点和风时程129 s，两种起震时刻下的等效应力分别为331.299和367.193 MPa。将式（5-4）平方后展开，初态与风致合应力同地震扰动的偏应力交叉项由−8 827变为15 852 MPa²，地震项自身仅增加391 MPa²。该点应力上升主要源于交叉项由负转正。',
'五档风速共105对全场结果中，内环加厚后全区峰值降低6.02%～6.30%，外缘峰值升高4.65%～6.73%。图5-15（b）中，η为峰值与名义屈服强度之比。全场整秒结果的比值差均为正。48点细时程仅在24 m/s、46.10～46.20 s的三个起震时刻出现微小负差，其绝对值小于0.00043。',
'固定30 s起震，24 m/s原构造的48点整秒峰值为348.630 MPa，扩展至全区后增加2.664 MPa，保持48点而加密至0.05 s则增加7.872 MPa。两项差值不能相加。时移结果仅反映本组风样本与同一地震记录的相对时序影响，不能作为独立事件估计发生概率。']
extra=[]
for i,t in enumerate(pre):
    b=body(at,t)
    if not i:b.paragraph_format.page_break_before=True
    extra.append(txt('onset'+str(i),t))
pic=insert_before(at,pp[1030])
for run in list(pic.runs):pic._p.remove(run._r)
shape=pic.add_run().add_picture(str(hist/'timing.png'),width=Cm(14.45))
fc='图5-15　起震时刻对原构造法兰峰值及加厚前后名义应力比之差的影响'
shape._inline.docPr.set('descr',fc)
fpc=insert_before(at,pp[1031]);set_text(fpc,fc)
extra.append(dict(B['j21-lag'],id='v14-time-plot',text=fc,figure_caption_match=fc,figure_asset='paper/v14/history14/timing.png',
    evidence_scope={'type':'plot from time-shifted linear tensor reconstruction','source_files':['paper/v14/history14/'+a for a in ('paired_fields.csv','onset.csv','summarize.py')]}))
for i,t in enumerate(post):body(at,t);extra.append(txt('results'+str(i),t))
ix=blocks.index(B['reset-risk']);blocks[ix:ix]=extra
replace('v31-con-fat','（4）内环由100 mm加厚至120 mm后，在30 s起震的五档罕遇组合下，全法兰保存帧峰值降低6.18%～6.21%，外缘峰值增加5.34%～6.31%。将EQ07起震时刻按整秒移至30～50 s，105对全场结果均表现为全区峰值降低、外缘峰值上升。计及毛坯厚度分档后，名义峰值应力比均略升。24 m/s组合若仅取两侧弯矩峰值帧，可能得到相反的评价。故需分别追踪法兰内外各区及相邻构件的控制时刻。线性扰动结果不能确定实际屈服范围或接缝破坏。')
replace('b0139',B['b0139']['text'].replace('五档罕遇组合下法兰全区','30 s起震的五档罕遇组合下法兰全区').replace('因而需结合内侧承压带、外缘及邻近截面的响应评价内环加厚的效果。','在30～50 s内按整秒改变起震时刻，105对全区结果均呈现这一趋势。'))
replace('b0142',B['b0142']['text'].replace('Thickening the ring from 100 to 120 mm reduces recorded flange stress peaks by 6.18% to 6.21% across the five rare-earthquake combinations but raises rim peaks by 5.34% to 6.31%. The nominal peak stress ratios do not decrease after accounting for thickness-dependent yield strength.','For onset at 30 s, thickening the ring from 100 to 120 mm lowers flange peaks by 6.18% to 6.21% and raises rim peaks by 5.34% to 6.31%. Across all 105 pairs with onset at integer seconds from 30 to 50 s, peak stress ratios rise slightly after adjustment for plate thickness.'))
count=0
for field in doc.element.body.iter(qn('w:fldSimple')):
    for tx in field.iter(qn('w:t')):
        if tx.text and tx.text.isdigit() and int(tx.text)>=149:
            tx.text=str(int(tx.text)+1);count+=1
assert count==9,count
(out.parent/source).write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
doc.save(out/'Thesis.docx')
print('tables',len(doc.tables),'figures',len(doc.inline_shapes),'updated page fields',count)
