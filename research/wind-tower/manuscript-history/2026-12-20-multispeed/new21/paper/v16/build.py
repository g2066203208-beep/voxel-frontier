"""Rebuild the V16 source manuscript and Word document from the unchanged V15 review files."""
from pathlib import Path
from docx import Document
from docx.text.paragraph import Paragraph
from docx.shared import Cm
from docx.oxml.ns import qn
from copy import deepcopy
import json,csv,hashlib
v=Path(__file__).resolve().parent
old=v.parent/'v15';n=v.parents[1];out=v/'print';out.mkdir(exist_ok=True)
source='manuscript-advisor-v31.json'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
assert sha(old/source)=='9bf693f7cb784795502e5a261228d5235a9fafc22fc210462e9b29be23e06a21'
assert sha(old/'print/Thesis.docx')=='9ab8817e290b4f43fc0e78ba733d986cbe71d01388120b8515bee51043e2e21d'
m=json.loads((old/source).read_bytes())
m['online_revision']=dict(version='V31-R52-16',date='2026-12-21',base_commit='ffc28dd6862794c770369b70bbcee39de29c5756',base_sha256=sha(old/source),
    scope='钢混结合部。补充额定单风对照、混凝土顶节局部受拉及弯矩分解。')
m['publication_state']['label_zh']='匿名审阅稿 V31-R52-16，钢混结合部传力及混凝土顶节受拉。'
doc=Document(old/'print/Thesis.docx')
pp=list(doc.paragraphs)
CH=m['chapters'][5]['blocks']
B={b['id']:b for c in m['chapters'] for b in c['blocks']}
def one(t):
    matches=[p for p in pp if p.text==t]
    assert len(matches)==1,t[:48]
    return matches[0]
def change(p,t):
    assert len(p.runs)==1,p.text[:28]
    p.runs[0].text=t
def replace(key,t):
    b=B[key];original=b['text']
    assert len(original.splitlines())==len(t.splitlines())
    for aa,bb in zip(original.splitlines(),t.splitlines()):
        if aa!=bb:change(one(aa),bb)
    b['text']=t
    if b.get('figure_caption_match'):b['figure_caption_match']=t
for key in ['native18-7','r53-flange-history']:replace(key,B[key]['text'].replace('图5-11','图5-11（a）'))
replace('joint10-phase','按第5.1.2节移矩至同一轴心。C11在126 s，内环加厚后混凝土侧合弯矩由89.046增至89.453 MN·m，钢侧由88.538增至88.944 MN·m。两侧均增约0.46%，而全法兰最大等效应力由360.774降至338.463 MPa。')
replace('joint10-demand','同一时刻，原构造额定单风下的混凝土侧合弯矩为55.210 MN·m，全法兰最大等效应力为340.368 MPa。叠加地震扰动后，两者分别增加61.29%和6.00%。法兰局部应力增幅与截面弯矩增幅差异明显。')
replace('joint10-limit','表5-13（b）中，钢材取各区最大等效应力，混凝土取最大主应力。内厚指内环厚度。除W11外，各工况均取独立模态动力步。')
tb=doc.tables[80]
block=B['v14-neighbour']
def rows():return [[c.text for c in rw.cells] for rw in tb.rows]
assert rows()==block['rows']
add=[]
for mm in ('100','120'):
    new=next(a for a in read(v/'crown/wind11.csv') if a['mm']==mm and float(a['t_s'])==57)
    prev=next(a for a in read(n/f'rated/results/{mm}_wind_check.csv') if float(a['t_s'])==57)
    add.append(['W11','57',mm]+[f'{float(x):.3f}' for x in (prev['wind_MPa'],prev['wind_outer_MPa'],new['s01_vm_MPa'],new['c31_Smax_MPa'])])
for i,vals in enumerate(add,3):
    node=deepcopy(tb.rows[1]._tr)
    tb.rows[i]._tr.addprevious(node)
    for cell,t in zip(tb.rows[i].cells,vals):
        texts=list(cell._tc.iter(qn('w:t')))
        assert len(texts)==1
        texts[0].text=t
block['rows'][3:3]=add
assert rows()==block['rows']
replace('v14-neighbour-text','W11的钢塔等效应力与混凝土第一主应力均在57 s达峰，筋束轴向应力正增量则在237 s达到54.042和54.063 MPa。两级组合分离的单震分量与独立E07相比，三类构件250帧内的最大绝对差小于0.000011 MPa。单震中，外缘、钢塔和混凝土均比全法兰晚10 s达峰。仅取107 s会分别低估全法兰峰值2.685和2.124 MPa。')
at=one(B['j21-h546']['text'])
extra=[]
def insert(base):
    clone=deepcopy(base._p);at._p.addprevious(clone)
    return Paragraph(clone,at._parent)
def para(key,t):
    q=insert(pp[1033]);change(q,t)
    extra.append(dict(B['joint10-limit'],id='v16-'+key,text=t))
    return q
p=para('outer','逐帧比较混凝土顶节384个积分点。五档单风、EQ07单震、五档罕遇组合及额定风多遇组合共12对工况，最大主拉应力均出现在高程111.65 m、半径约2.388 m的外层。每对工况中，两种构造的峰时及控制点均相同。主拉方向与塔轴的夹角不超过6.29°。')
p.paragraph_format.keep_with_next=True
pic=insert(pp[1041])
for run in list(pic.runs):pic._p.remove(run._r)
shape=pic.add_run().add_picture(str(v/'crown/c09.png'),width=Cm(14.45))
fc='图5-11（b）　原构造C09工况下混凝土顶节轴向应力的沿高与环向分布'
shape._inline.docPr.set('descr',fc)
pic.paragraph_format.keep_with_next=True
cap=insert(pp[1042]);change(cap,fc)
extra.append(dict(B['j21-lag'],id='v16-profile',text=fc,figure_caption_match=fc,figure_asset='paper/v16/crown/c09.png',
    evidence_scope={'kind':'total axial stress and gravity stress by elevation and azimuth','source_files':['paper/v16/crown/'+k for k in ('plot.py','profile.csv','circumference.csv')]}))
para('stress','图5-11（b）自全局X轴正向向Z轴正向计角。C09的主拉应力峰值出现在−48.75°方位。该方位顶层内、外两点的轴向应力在预压及重力平衡后分别为−25.451和6.073 MPa，至131 s分别为−26.216和29.394 MPa。两点在250帧内均呈内压外拉。此时109.55 m处两点均受拉，沿壁厚的应力差在靠近法兰处明显增大。')
para('split','加厚后，C09该外层点的轴向拉应力下降0.6933 MPa，初态与动力增量分别减少0.5166和0.1767 MPa。12对工况中，初态差占各控制点轴向拉应力降幅的74.51%～90.03%。故应重点复核顶节外层在动力加载前的受拉状态。壁厚方向仅取两点且顶面绑定，无法判定裂缝深度或界面张开。')
para('moment','将混凝土与36束预应力筋的弯矩投影至同帧合弯矩方向。24 m/s罕遇组合下，原构造从法兰峰时130 s至截面峰时143 s，合弯矩由75.145增至79.447 MN·m，筋束投影由1.706降至0.842 MN·m，占比由2.270%降至1.060%。分别比较两类峰时，12对工况加厚前后的占比差均小于0.010个百分点。此占比不能衡量筋束的预压和抗裂作用。')
CH[CH.index(B['j21-h546']):CH.index(B['j21-h546'])]=extra
at.paragraph_format.page_break_before=True
replace('adv31-ch5-5a',B['adv31-ch5-5a']['text'].replace('仅以相邻截面的弯矩峰值选取控制时刻可能低估局部需求。','混凝土顶节的最大主拉应力出现在外层。法兰应力与截面弯矩未必同时达峰，筋束弯矩的投影占比也随选帧改变。'))
replace('ir17-conclusion','（5）内伸板受弯及局部压剪均可能引起塑性发展。原构造20 s直接动力试算中，选定材料点出现塑性增长。混凝土顶节外层的受拉需求在动力加载前已经存在。12对工况中，内环加厚前后控制点轴向拉应力降幅的74.51%～90.03%来自初态差异。局部模型的预压损伤受端面条件和网格影响，尚无法判定实际地震开裂过程。')
count=0
for fld in doc.element.body.iter(qn('w:fldSimple')):
    for tx in fld.iter(qn('w:t')):
        if tx.text and tx.text.isdigit() and int(tx.text)>=145:
            tx.text=str(int(tx.text)+1);count+=1
print('cached page changes',count)
(v/source).write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
doc.save(out/'Thesis.docx')
