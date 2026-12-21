"""Build paper V15 with the parked load and five-period comparisons. Run python -B build.py."""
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
park=root.parents[1]/'boundary15/parked'
old=root.parent/'v14'
out=root/'print';out.mkdir(exist_ok=True)
source='manuscript-advisor-v31.json'
def sha(file):return hashlib.sha256(file.read_bytes()).hexdigest()
def read(src):
    with src.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
assert sha(old/source)=='eb7ecdbdb1657b7f8da24c9f7b057c333ebf681a57eab76629902b54554997c9'
assert sha(old/'print/Thesis.docx')=='7f9512bde6766ae3161e6fc5da6f2fc5c42ea4ce5e626cacbed593f8004b32cd'
m=json.loads((old/source).read_bytes())
m['online_revision']=dict(version='V31-R52-15',date='2026-12-21',base_commit='14b20b1ccc4a47c4c487df8f8f41d5c2635c18c1',
    base_sha256=sha(old/source),scope='第三章。运行控制复核、顺桨锁定下的外风荷载与地震动输入谱分析。')
m['publication_state']['label_zh']='匿名审阅稿 V31-R52-15，运行边界与停驻风荷载。'
doc=Document(old/'print/Thesis.docx')
pp=list(doc.paragraphs)
blocks=m['chapters'][3]['blocks']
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
    para=insert_before(p,pp[681])
    set_text(para,t)
    return para
def txt(key,t):return dict(B['v35-rotating-boundary'],id='v15-'+key,text=t)
def caption(p,t):
    para=insert_before(p,pp[680]);set_text(para,t);return para
replace('j21-windadd',B['j21-windadd']['text'].replace('瞬时风速越过名义切出值不足以判定停机。','在30 s起震算例的响应比较窗内，最长连续超值为231个采样点（采样间隔0.05 s）。本组控制器未启用停机程序（SD_Mode＝0），故仅考察持续发电状态。'))
replace('v36-shutdown-method',B['v36-shutdown-method']['text'].replace('表3-32','表3-32（a）'))
replace('v36-shutdown-cap','表3-32（a）　定时脱网及顺桨瞬态计算结果')
for key in ['r53-spectrum-fig','r53-spectrum-method']:
    replace(key,B[key]['text'].replace('图3-41','图3-42'))
for el in doc.element.body.iter(qn('wp:docPr')):
    if '图3-41'in el.get('descr',''):el.set('descr',el.get('descr').replace('图3-41','图3-42'))
at=pp[682]
pre=[
'为分离停驻时风速与偏航的影响，按IEC 61400-1:2019第6.3.3.2条[70]，假设Ⅰ类机组参考风速为50 m/s。稳态极端风速模型在轮毂高度的50年及1年参考值分别为70和56 m/s。另取25 m/s作比较，三档风剖面指数均取0.11。',
'采用OpenFAST[60]锁定叶轮，三叶片桨距角均为90°，关闭弹性自由度和尾流诱导。叶轮方位角θ取0°、30°、60°和90°。机舱偏航角γ按7.5°递增，56 m/s取±30°范围，另两档取±15°范围。各取值均为研究假设。',
'将轮毂气动力及力矩移至112 m轴线点，分段积分112～158 m塔身风阻及其力矩，空气密度取1.225 kg/m³，阻力系数取0.5。表3-32（b）分别列出零偏航和全部采样姿态中水平合弯矩最大的结果，弯矩单位为MN·m。']
extra=[]
for i,t in enumerate(pre):
    b=body(at,t)
    if '[' in t:
        ss=re.split(r'(\[\d+\])',t)
        b.runs[0].text=ss[0]
        for s in ss[1:]:
            rr=b.add_run(s)
            if s.startswith('['):rr.font.superscript=True
    extra.append(txt('method'+str(i),t))
cap='表3-32（b）　锁定顺桨时钢混交界以上风荷载对交界截面的弯矩'
caption(at,cap)
P=read(park/'azimuth.csv')
rows=[['风速/(m/s)','γ/(°)','θ/(°)','绕X轴','绕Z轴','水平合量']]
for u in ('25','56','70'):
    g=[z for z in P if z['Cd']=='0.5' and z['speed_mps']==u]
    for q in [next(z for z in g if z['yaw_deg']=='0'),max(g,key=lambda z:float(z['maximum_MNm']))]:
        rows.append([u,'0' if q['yaw_deg']=='0'else'+'+q['yaw_deg'],q['az_at_max']]+[f"{float(q[k]):.3f}" for k in ['Mx_at_max_MNm','Mz_at_max_MNm','maximum_MNm']])
assert rows[-1][-1]=='130.507'
assert len(read(park/'components.csv'))==156 and len(read(park.parent/'seismic/summary.csv'))==5
tmpl=doc.tables[45];tab=deepcopy(tmpl._tbl);at._p.addprevious(tab);tb=Table(tab,tmpl._parent)
assert len(tb.rows)==3 and len(tb.columns)==6
for i in range(len(rows)-3):tb.rows[-1]._tr.addprevious(deepcopy(tb.rows[1]._tr))
for i,row in enumerate(rows):
    for j,val in enumerate(row):
        c=tb.cell(i,j)
        fp=c.paragraphs[0]
        for run in fp.runs[1:]:fp._p.remove(run._r)
        fp.runs[0].text=val
        if i<len(rows)-1:fp.paragraph_format.keep_with_next=True
extra+=[dict(B['v36-shutdown-cap'],text=cap,id='v15-windcap'),dict(B['v36-shutdown-table'],rows=rows,id='v15-windtable')]
pic=insert_before(at,pp[700])
pic.paragraph_format.page_break_before=True
for run in list(pic.runs):pic._p.remove(run._r)
shape=pic.add_run().add_picture(str(park/'parked.png'),width=Cm(14.45))
fc='图3-41　停驻状态下偏航角及叶轮方位角对交界截面外力矩的影响'
shape._inline.docPr.set('descr',fc)
fpc=insert_before(at,pp[701]);set_text(fpc,fc)
extra.append(dict(B['r53-spectrum-fig'],id='v15-parked',text=fc,figure_caption_match=fc,figure_asset='boundary15/parked/parked.png',evidence_scope={'type':'OpenFAST locked rotor wind actions and separate tower drag, static','source_files':['boundary15/parked/'+f for f in ['records.json','geometry.csv','reduce.py','actions.csv','azimuth.csv','components.csv','plot.py']]}))
post=[
'图3-41（a）的阴影为各偏航角下四个方位角的水平合弯矩范围，实线连接上限。56 m/s、γ为+30°时的上限超过70 m/s零偏航时的上限。将γ固定为+15°、θ固定为30°，风速由56提高至70 m/s时，合弯矩由83.524增至130.507 MN·m。',
'图3-41（b）中，70 m/s、θ为30°时，γ由0°变至+15°，水平合弯矩由30.429增至130.507 MN·m。其中绕Z轴弯矩增加115.853 MN·m，横风向力移矩项贡献73.7%，其余增量主要来自轮毂气动力矩。塔身阻力系数改为0.7后，+15°时合弯矩为131.312 MN·m。以同姿态有风与无气动两组塔底反力之差反算，合弯矩最大绝对差小于0.000067 MN·m。以上定姿静态外荷载未计入机舱风阻及结构惯性，不能直接推断法兰应力。']
for i,t in enumerate(post):body(at,t);extra.append(txt('moment'+str(i),t))
ix=blocks.index(B['ml18-combination-head']);blocks[ix:ix]=extra
t='再对原七条记录逐条检验。取R4前四阶周期和场地特征周期，求使五点最大绝对相对偏差最小的正倍率。在6、7、8度设防及7度多遇、罕遇五种情景中，即使不限制倍率，单条最小偏差仍为38.62%～42.27%。以7度罕遇为例，EQ07由BF8首阶改按R4首阶定幅后，0.40 s处谱值由目标的40.38%降至34.99%。若将原七条记录分别放大至5倍，其等权均谱在R4首阶也仅达到目标的49.87%。故仅调整倍率不能同时弥补这批记录的长、短周期谱值偏差。'
body(pp[705],t)
blocks.insert(blocks.index(B['b0642']),txt('five-period',t))
replace('v8r5-summary-1',B['v8r5-summary-1']['text'].replace('第四章分别比较不同风速和湍流类型，以考察控制工况是否随响应指标改变。','24 m/s样本仍处于发电状态。锁定顺桨后，交界以上的风荷载弯矩受偏航及叶轮方位影响。'))
count=0
for field in doc.element.body.iter(qn('w:fldSimple')):
    for tx in field.iter(qn('w:t')):
        if tx.text and tx.text.isdigit() and int(tx.text)>=85:
            tx.text=str(int(tx.text)+1);count+=1
assert count>20,count
(out.parent/source).write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
doc.save(out/'Thesis.docx')
print('tables',len(doc.tables),'figures',len(doc.inline_shapes),'updated page fields',count)
