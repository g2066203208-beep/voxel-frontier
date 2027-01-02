"""Build the focused chapter discussion text. Run from the record-validation folder.
Uses the same page, body, caption, table, field and equation code as the V34 source.
Arguments: optional V34 source root. Requires python-docx, lxml, Pillow and Pandoc.
"""
from pathlib import Path as P
import ast,sys,json,re,collections,unicodedata,zipfile,io,hashlib,os,math,csv
from datetime import datetime,timezone
from docx import Document
from docx.shared import Mm,Pt,RGBColor
from docx.oxml import OxmlElement as OX
from docx.oxml.ns import qn
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_TAB_ALIGNMENT as A
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from PIL import Image
from lxml import etree as X
from copy import deepcopy
v34=P(sys.argv[1]) if len(sys.argv)>1 else P('V34') if P('V34').is_dir() else P('../2027-01-01-hybrid-tower-v34')
base=v34/'paper/print'
def sha(f):return hashlib.sha256(P(f).read_bytes().replace(b'\r\n',b'\n')).hexdigest()
def sha_raw(f):return hashlib.sha256(P(f).read_bytes()).hexdigest()
for n,h in [('make_book.py','9a171aa252aa5a97c00357cd37d2cf0acc060d645a3612bd04eccc88aaf617dd'),('math_native.py','be04f8b08354de1e1987dffcee72241264f21eba54df5d68aa5ca53ad95ab2a4')]:
    assert h in {sha(base/n),sha_raw(base/n)},n
sys.path.insert(0,str(base.resolve()))
from math_native import convert,build,sized
# Only the V34 layout functions are needed, not its full-book command line and title pages.
FN='add font pr p field setup style begin end anchor attach nosplit write u table ref'.split()
nodes=[n for n in ast.parse((base/'make_book.py').read_text('utf8')).body if isinstance(n,ast.FunctionDef)and n.name in FN]
assert set(n.name for n in nodes)==set(FN)
RUN=12;CN='宋体';EN='Times New Roman';HEI='黑体'
exec(compile(ast.Module(body=nodes,type_ignores=[]),'V34-layout','exec'))
overrides={};marknum={};usedlinks=collections.Counter();anchors={'['+str(i)+']':'ref'+str(i)for i in range(1,6)}
tokens=re.compile(r'(\[\d+\]|图\d+|表\d+|式（\d+-\d+）)')
sdir=P('Sanya');release=sdir/'release';release.mkdir(parents=True,exist_ok=True)
name='Sanya_0103_chapters'
dest=release/(name+'.docx')
mode=P('section_modes_0101');contact=P('bearing_test_0101')
e=json.loads((sdir/'data/extension_final112.json').read_text('utf8'))
a=json.loads((sdir/'data/angle.json').read_text('utf8'))
for info in (e,a):
    for f,digest in info['source_sha256'].items():assert sha_raw(f)==digest,f
d=Document()
meta=d.core_properties
meta.author='梁羽';meta.last_modified_by='梁羽';meta.title='钢混塔筒过渡段的弯矩响应与预压传力'
meta.subject='风与地震荷载作用下钢—混凝土混合塔筒动力响应及结构性能研究'
meta.comments='';meta.keywords='混合塔筒，振型贡献，风震组合，钢混承托面，预压传力';meta.language='zh-CN'
meta.created=meta.modified=datetime(2027,1,2,tzinfo=timezone.utc)
style('Normal',12,CN);style('Title',18,HEI)
for s in ('Title','Heading 1','Heading 2'):
    for pp in d.styles[s].element.xpath('./w:pPr/w:pBdr'):pp.getparent().remove(pp)
for i,sz in enumerate((16,14),1):style('Heading '+str(i),sz,HEI)
for k,sz in [('图题',10.5),('表题',10.5),('英文图表题',10),('表注',10.5),('参考条目',10.5),('表体',10),('学位论文正文',12),('编号公式',12)]:style(k,sz,CN)
sec=d.sections[0];setup(sec,'decimal')
hdr=sec.header.paragraphs[0];hdr.runs[0].text='武汉理工大学硕士学位论文讨论稿'
add(d.settings.element,'w:doNotAutoCompressPictures')
add(d.settings.element,'w:autoHyphenation',val=0)
links={};images={};pending=[];tex=[];article=[];tabs=[];ids=[]
def fmt(x,j=3,sign=False):return (('%+.*f' if sign else '%.*f')%(j,float(x))).replace('-','−')
def pc(x):return fmt(x)+'%'
def readc(f):
    with P(f).open(encoding='utf-8-sig') as fp:return list(csv.DictReader(fp))
def heading(s,first=True):
    lev=1 if first else 2
    q=p(0,25 if first else 21,0 if first else 6,10 if first else 5,next=True,together=True,br=first,style='Heading '+str(lev))
    key='h'+str(len(ids)+1);ids.append(key);begin(q,key);write(q,s,16 if first else 14,HEI,auto=False);end(q,key)
    article.append(dict(kind='heading',level=lev,text=s))
def body(tx,ind=24,pre=0,post=0,keep=False):
    q=p(3,19.5,pre,post,ind,next=keep,style='学位论文正文')
    for j,t in enumerate(tx.split('$')):
        if j%2:
            r=q.add_run('');pending.append((r._r,t,11.5));tex.append(t)
        elif t:write(q,t)
    article.append(dict(kind='text',text=tx))
    return q
def note(tx):
    q=p(3,16,3,4,0,together=True,style='表注');write(q,tx,10.5)
    article.append(dict(kind='note',text=tx))
def eq(tx,id,sz=11.5):
    # A temporary anchor is replaced by editable Office Math after one Pandoc pass.
    q=p(0,0,0,0,next=True,style='编号公式')
    pending.append((q._p,tx,(id,sz)));tex.append(tx)
    article.append(dict(kind='equation',tex=tx,label=id))
def cap(tag,tx,en,isfig=False):
    s='图' if isfig else '表'
    key=('fig' if isfig else 'tab')+tag.replace('-','_');anchors[s+tag]=key
    q=p(1,15.5,3 if isfig else 5,0,next=True,together=True,style=s+'题')
    begin(q,key);write(q,s+tag+'　'+tx,10.5,auto=False);end(q,key)
    write(p(1,14,0,6 if isfig else 4,next=not isfig,together=True,style='英文图表题'),('Fig. ' if isfig else 'Table ')+tag+'  '+en,10,auto=False)
def tbl(tag,tx,en,width,rows):
    cap(tag,tx,en)
    k='t'+tag
    b={'id':'v34-'+k,'original_tag':'jan'+k,'rows':rows,'widths':width}
    assert all(len(y)==len(width)for y in rows)
    table(b,tag,False);tabs.append(rows)
    article.append(dict(kind='table',tag=tag,title=tx,en=en,rows=rows,widths=width))
def fig(tag,tx,en,pics,widths,labels=None):
    assert sum(widths)<=145 and len(pics)==len(widths)
    pp=p(1,0,4,1,next=True,together=True)
    for i,(path,w) in enumerate(zip(pics,widths)):
        ph=font(pp.add_run(),1).add_picture(str(path),width=Mm(w))
        alt=tx+'，'+labels[i] if labels else tx
        ph._inline.docPr.set('descr',alt);images[path.as_posix()]=sha_raw(path)
    if labels:
        qq=p(0,15,1,1,next=True,together=True,style='图题')
        for i,(s,w)in enumerate(zip(labels,widths)):
            qq.paragraph_format.tab_stops.add_tab_stop(Mm(72.8+sum(widths)*((i+.5)/len(widths)-.5)),A.CENTER)
            font(qq.add_run('\t'+s),10)
    cap(tag,tx,en,True)
    article.append(dict(kind='figure',tag=tag,title=tx,en=en,paths=[x.as_posix()for x in pics],labels=labels))
def url(q,t,a):
    attach(q,font(q.add_run(t),10.5),a,True);links[t]=a
def freeze():
    assert len(pending)==len(tex)
    for (el,spec,extra),q in zip(pending,convert(tex)):
        if isinstance(extra,tuple):
            id,sz=extra
            sub=build(d,q,id,sz,center=72,right=145.)
            sub.style='编号公式';sub.paragraph_format.keep_with_next=True
            sub.paragraph_format.space_before=Pt(3);sub.paragraph_format.space_after=Pt(5)
            begin(sub,'eq'+anchor(id));end(sub,'eq'+anchor(id))
            el.addnext(sub._p);el.getparent().remove(el)
        else:
            el.addnext(sized(q,extra));el.getparent().remove(el)
    assert not(usedlinks.keys()-marknum.keys())
    b=io.BytesIO();d.save(b)
    with zipfile.ZipFile(b)as inp,zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=8)as out:
        for nm in inp.namelist():
            if nm.startswith('docProps/thumbnail'):continue
            data=inp.read(nm)
            if nm=='_rels/.rels':
                q=X.fromstring(data)
                for n in list(q):
                    if 'thumbnail'in n.attrib.get('Target',''):q.remove(n)
                data=X.tostring(q,encoding='utf8',xml_declaration=True,standalone=True)
            out.writestr(zipfile.ZipInfo(nm,(2027,1,2,2,0,0)),data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=8)
    md=[dict(kind='title',text=meta.title),*article]
    payload=dict(blocks=md,linked_sources=links,images=images,display_equations=sum(isinstance(z[2],tuple)for z in pending),math_count=len(tex),tables=len(tabs))
    (sdir/'data/chapter_text.json').write_text(json.dumps(payload,ensure_ascii=False,indent=1)+'\n','utf8')
    print(len(d.paragraphs),'paragraphs',len(tabs),'tables',len(tex),'math objects',len(images),'images',dest.stat().st_size,'bytes')

# The headings follow the authorised six-chapter structure. Captions are local to this discussion text.
write(p(1,29,0,6,next=True,together=True,style='Title'),meta.title,18,HEI)
write(p(1,17,0,12,next=True),'梁羽　　土木工程　　2027 年 1 月 3 日',11)
body('10 MW 级混合塔筒高 158 m。31 节混凝土塔筒与 4 节钢塔筒通过法兰连接。本文研究风震作用下法兰中面的弯矩和张拉时钢混承托面的受力。')
heading('2.5.4　过渡段弯矩的振型选择与误差指标')
d.paragraphs[-1].paragraph_format.page_break_before=False
d.paragraphs[-1].paragraph_format.space_before=Pt(10)
body('预应力和自重平衡后，整机模型一阶频率为 0.149 Hz。OpenFAST 校准梁模型为 0.132 Hz。两模型的机组自由度和塔身离散方式不同，以下分析均采用整机模型。')
body('振型贡献随响应量而异[1]。已有研究分析了临时支承塔架的高阶响应[2]。本文取法兰中面（高程 112.05 m）的水平弯矩增量为考察量。沿两个水平方向同时施加基底加速度时，第 $i$ 阶振型的运动方程和弯矩增量为')
eq(r'\ddot q_i+2\zeta_i\omega_i\dot q_i+\omega_i^2 q_i=-\boldsymbol\Gamma_i^{\mathsf T}\boldsymbol a_g,\qquad \Delta\boldsymbol M_i=\boldsymbol m_i q_i','1')
body(r'式中，$q_i$ 为广义坐标，$\zeta_i$ 为阻尼比，$\omega_i$ 为圆频率，$\boldsymbol\Gamma_i$ 为两水平向的参与系数向量，$\boldsymbol m_i$ 为单位广义坐标产生的截面弯矩向量。取零频极限，单位基底加速度对应的弯矩映射及其范数为')
eq(r'\boldsymbol H_i=-\frac{\boldsymbol m_i\boldsymbol\Gamma_i^{\mathsf T}}{\omega_i^2},\qquad A_i=\|\boldsymbol H_i\|_F=\frac{\|\boldsymbol m_i\|_2\|\boldsymbol\Gamma_i\|_2}{\omega_i^2}','2')
body(r'振型缩放时，两向量按相反比例变化，$A_i$ 不变。相邻频率相对差不超过 $10^{-5}$ 时，先对映射矩阵求和，再取 Frobenius 范数并整组选入。风荷载及动力放大另由时程检验。')
body('对振型集合 $S$，定义合弯矩增量峰值及相对 90 阶解的两项误差。')
eq(r'P_S=\max_t\|\Delta\boldsymbol M_S(t)\|_2,\qquad e_P=\left|1-\frac{P_S}{P_{90}}\right|\times 100\%','3')
eq(r'e_M=\sqrt{\frac{\sum_t\|\Delta\boldsymbol M_S(t)-\Delta\boldsymbol M_{90}(t)\|_2^2}{\sum_t\|\Delta\boldsymbol M_{90}(t)\|_2^2}}\times100\%','4')
body('峰值差按各自最大值计算。时程差逐时比较两个水平弯矩分量。')

heading('4.5.3　塔顶位移与过渡段弯矩的截断误差')
body('50 m/s 停驻风作用 30 s 后施加八度设防第 5 对地震动。前 30 阶与 90 阶的塔顶位移峰值差为 0.017%，过渡段弯矩峰值差为 5.805%。')
body('前 30 阶的弯矩峰值为 79.771 MN·m（93.420 s），90 阶为 75.395 MN·m（93.395 s）。沿后者方向投影，第 37、38 阶合计贡献 −2.314 MN·m。补入这两阶后，峰值降至 77.384 MN·m，峰时与 90 阶一致。')
body('第 38 阶的水平有效质量比第 46 阶小，但静力弯矩贡献为其 6.64 倍。改补第 37、46 阶，同刻仅抵消 0.061 MN·m。')
fig('1','原塔过渡段弯矩的峰值相对差与保留振型数','Relative peak moment differences for alternative modal subsets',[mode/'modes.png'],[138])
body('取三段风样，分别为 11.4 m/s 正常湍流、25 m/s 极端湍流和 50 m/s 停驻极端风。在 30 s 或 300 s 起震。六、七、八度各分多遇、设防、罕遇，21 对双水平记录各按三档调幅，形成 63 个输入。每种构造共有 378 个风震时段。')
rules=('frequency','mass','section');names=['按频率','按水平有效质量','按过渡段弯矩贡献']
rows=[['选取依据','增加阶次','中位数','最大值','超过 1% 的时段']]
for i,key in enumerate(rules):
    v=e['abc'][key]['32']
    rows.append([names[i],['31、32','37、46','37、38'][i],pc(v['median_abs']),pc(v['max_abs']),str(int(v['outside_1']))])
tbl('1','保留 32 个振型时原塔弯矩峰值相对差','Peak moment differences for three sets of 32 modes',[37,23,23,24,39],rows)
body('相对连续取阶，按弯矩增选后有 357 段改善、21 段变差。先在事件内平均，再对 14 个地震事件等权平均，三者依次为 1.720%、1.047% 和 0.558%。',pre=5)

heading('地震方向对振型截断误差的影响')
body('在前 30 阶基础上按弯矩贡献增选。要求三条单风、21 对单震的峰值差均不超过 1%，继续增选仍满足此条件。原塔需增选第 37、38、57、60、80、59、76、43、40 阶，共保留 39 个振型。')
body(r'考虑地震动入射方向变化[3]。将原记录的两个水平分量整体旋转 $\theta$，固定风样、风向、幅值及起震时刻。保留起震以前的风致振动状态。在线性模态模型中，各时刻的合成弯矩向量满足')
eq(r'\Delta\boldsymbol M(t,\theta)=\boldsymbol w(t)+\boldsymbol a(t)\cos\theta+\boldsymbol b(t)\sin\theta','5')
body('式中，三项依次对应风致弯矩、原方向与旋转 90° 后的地震弯矩。任一时刻合弯矩的平方可写成二阶三角多项式。对各时刻曲线取上包络，即可在整个圆周内搜索两模型峰值之比的极值。')
fig('2','七度罕遇第 6 对地震动与 50 m/s 风下的峰值差及峰时变化','Directional variation in peak error and a change of controlling time',[mode/'direction/directions.png'],[138])
body('风开始 30 s 后起震。取连续前 39 阶时，0°、90°、180° 和 270° 的最大峰值相对差仅 0.778%，转至 304.708° 附近却达到 2.098%。该方向的 90 阶与前 39 阶弯矩峰值分别约为 48.160 和 47.149 MN·m。')
body('图2 中，简化解在 108.380 s 和 62.925 s 的弯矩于 304.708° 附近相等。角度由 304.50° 增至 304.75° 时，两次峰值都约为 47.152 MN·m。两峰交换大小次序，控制时刻提前 45.455 s。')
body('原塔连续取前 39 阶时，原方向有 68 段峰值差超过 1%。四向检查共检出 120 段，旋转一周可检出 154 段。')

heading('风致分量与地震分量对峰值差的贡献')
body(r'图2 中 304.708° 对应截断误差最大，未必对应整塔受力最大。即使风荷载保持不变，地震方向也可能改变峰值时刻风致分量的大小。为分清两者，取 90 阶解峰值时刻 $t_r$ 的合弯矩单位向量 $\boldsymbol n$，把简化解的弯矩投影至该方向。以 $d$ 表示遗漏的模态分量在此方向上的投影，有')
eq(r'd=\boldsymbol n^{\mathsf T}[\Delta\boldsymbol M_{90}(t_r)-\Delta\boldsymbol M_S(t_r)]=d_\mathrm{w}+d_\mathrm{e}','6')
eq(r'P_{90}-P_S=d-\delta_\mathrm{dir}-\delta_\mathrm{time}','7')
body(r'方向修正项为 $\delta_\mathrm{dir}=\|\Delta\boldsymbol M_S(t_r)\|_2-\boldsymbol n^{\mathsf T}\Delta\boldsymbol M_S(t_r)$，峰时修正项为 $\delta_\mathrm{time}=P_S-\|\Delta\boldsymbol M_S(t_r)\|_2$。两项均非负。')
body('在交点附近取 304.707184° 复核，90 阶解于 108.375 s 达峰。遗漏的风致与地震投影分别为 +1.0316 和 −0.0031 MN·m。方向与峰时修正分别约为 0.00001 和 0.01787 MN·m。两峰相差约 1.011 MN·m。该例中，地震方向改变了控制时刻，而该时刻的弯矩差主要来自被截去的风致分量。')
rr=[['选择依据','峰值差最大值','时程差最大值','两项均不超过 1%']]
for i,z in enumerate(a['summary']):
    rr.append([names[i],pc(z['peak_lo_max_pct']),pc(z['L2_lo_max_pct']),z['joint_pass']+' / 378'])
tbl('2','原塔保留 39 个振型的全周对照','Worst errors over all orientations for the original tower with 39 modes',[38,33,33,42],rr)
body('表2 中各项单独取最大值。按有效质量选阶，峰值最大相对差最小，但有 47 段在部分方向上的时程差超过 1%。按截面弯矩选阶，原塔及混顶、钢底、两侧同时加厚三种构造的最大峰值差依次约为 0.979%、0.977%、0.993% 和 0.994%，相应最大时程差均不超过 0.905%。',pre=5)
body('搜索时以每一角段两端的峰值平方连线作比较。对任一采样时刻的平方曲线，线性插值余项由角宽平方与二阶导数上界之积除以 8 估计。下界同时保留两端各自的控制时刻，从而允许峰时切换。逐段二分后，最大误差的上下界相差不超过 0.00004 个百分点。')
note('注　时程间隔为 0.005 s。先旋转输入再卷积的 24 次复核中，96 项峰时均相符。各自的 90 阶解作为数值参照，1% 用于本次方法比较。')


heading('双轴反应谱与过渡段弯矩的同向检验')
body('七度罕遇组在所有转角下均超出研究筛选线。现将同一情景的 7 对记录转动相同角度，保留双轴 10 个周期的组均谱与目标谱偏差均在 20% 以内的角度。')
body('取阻尼比 5% 的双向拟加速度时程。按峰时切换角分段求均谱与上下限的交点，在各轴、各周期允许角域的交集内搜索弯矩误差。')
sp=mode/'direction/spectrum'
paired=json.loads((sdir/'data/paired.json').read_text('utf8'))
for f,h in paired['source_sha256'].items():assert sha_raw(f)==h
scn=[['情景','时段数','四向检出','符合谱条件的方向检出','四向漏检']]
for label,row in zip(['六度多遇','七度多遇','八度多遇','七度设防','合计'],paired['counts']):scn.append([label]+list(map(str,row)))
tbl('3','原塔前 39 阶与 90 阶的弯矩峰值相对差超过 1% 的时段数','Counts of windows with peak moment discrepancies exceeding 1%',[25,18,25,54,24],scn)
body('四向漏检的 7 段来自 5 个地震事件。另有六度和八度设防共 84 段仅部分斜向满足谱条件，三类罕遇 126 段没有满足谱条件的方向，均未计入表3。',pre=4)
fig('3','八度多遇第 3 对地震动旋转 156° 后与 50 m/s 风组合的弯矩时程','Two local maxima for the same rotated ground motion and parked wind case',[sp/'peaks.png'],[132])
body('停驻风作用 30 s 后起震。四向最大峰值差 0.874%。转至 156°，组均谱最大偏差 19.804%。前 39 阶在 34.505 s 取峰，低估 1.412%。按弯矩选 39 个振型，差 0.056%，与 90 阶同在 108.380 s 达峰。')
note('注　对同一批 168 个时段，按有效质量选阶时，24 段时程差超过 1%。按弯矩选阶，最大峰值差、时程差分别约为 0.805%、0.886%。')

heading('5.4　钢塔与混凝土塔壁加厚后的应力重分布')
body('钢塔底节下缘由约 39 mm 加厚至 40 mm，混凝土顶节中部由 457 mm 加厚至 467 mm，两处共增重 1 235 kg。法兰、材料和张拉输入不变。')
body('各构造均在自身的张拉和重力平衡态上提取 90 阶振型。逐积分点将平衡态应力张量与动力增量相加，再求钢件等效应力或混凝土最大主应力。对每组输入，取加厚后的峰值减去原塔峰值，再统计组间中位数。')
rw=[['荷载','时段数','钢塔底节','法兰内区','法兰外区','混凝土顶节']]
for i,k in enumerate(('wind','all_E','WE')):
    rw.append([['单风','单震','风震组合'][i],['3','63','378'][i],*[fmt(z,3,True)for z in a['walls'][k]]])
tbl('4','两侧加厚前后各部位应力峰值配对差的中位数（MPa）','Median paired changes in peak stresses after wall thickening (MPa)',[21,15,26,26,26,32],rw)
body('原网格 378 个风震时段的钢塔底节和混凝土顶节峰值均降低。法兰外区有 288 段升高、90 段降低。若将变化幅度不超过 0.1 MPa 的 75 段单列，余下 303 段中有 275 段升高、28 段降低。',pre=5)
fig('4','两侧加厚后原峰值时刻的应力变化（MPa）','Local stress changes at the original peak times (MPa)',[P('solver_images/alterations')/a['maps'][k]['image']for k in ['S','Fo','Ct']],[40.3]*3,['钢塔底节　77.630 s','法兰外区　77.665 s','混凝土顶节　77.645 s'])
body('25 m/s 极端湍流风与七度设防第 7 对记录组合时，钢塔底节、混凝土顶节原控制点的应力分别降低 2.999 和 0.254 MPa。法兰外区第 13477 号单元第 3 积分点在 77.665 s 从 215.544 升至 217.086 MPa。改后峰值提前至 77.660 s，两个模型各自的外区峰值相差 1.543 MPa。')
body('另以八度单震 21 组检验仅加厚混凝土的影响。三套网格中混凝土主拉峰值均降低。原网格出现的 7 次法兰外区峰值升高，在两套细网格上均未复现。')
note('注　图4 由 Abaqus 广义位移和模态应力恢复。三图量程不同，均在原塔网格显示同点差值。表中采用原方向的线性时程，界面保持绑定。')

heading('5.6.2　筋端偏心与法兰承托面的开距')
body('将 112 m 法兰底面与混凝土顶面改为可分离接触，考虑法兰弹塑性和大变形，混凝土保持线弹性。仅计算 36 束筋张拉平衡，不施加重力和风震荷载。')
body(r'原塔筋端半径 $r_t$ 为 1.750 m，承托内半径 $R_i$ 为 1.985 m。按单束名义张拉力 $P_0=1.4336$ MN、法兰厚度 $t=100$ mm 和屈服参数 $f_y=315$ MPa，将偏心弯矩与板条初屈服弯矩比较。每束对应弧宽为 $b=2\pi R_i/36$，比值为')
eq(r'\chi=\frac{6P_0(R_i-r_t)}{bt^2 f_y}','8')
body('筋端向外、承托内缘向内同步各移 50 和 60 mm 时，比值依次为 1.092 和 0.935。以 10 mm 为步距，取比值首次低于 1 的 60 mm 做分项试算。板条估算未计环向传力及孔边集中力。')
fig('5','张拉末态的钢混承托面剖面与最大开距','Bearing interface after prestressing, shown at the actual deformation scale',[contact/'native'/z/'section_020.png'for z in ['REF','M4']],[65,65],['原塔　16.812 mm','筋端与承托各调 60 mm　6.159 mm'])
rt=[['构造','偏心距\n（mm）','最大开距\n（mm）','钢塔等效应力\n（MPa）','混凝土主拉应力\n（MPa）']]
for k,label in zip(['G0','GR','GB','GM'],['原塔','仅外移筋端','仅加宽承托','两处同时调整']):
    z=e['mesh'][k]
    rt.append([label,fmt(z['e_mm'],0),fmt(z['gmax_mm']),fmt(z['steel_peak_MPa']),fmt(z['concrete_max_MPa'])])
tbl('5','混凝土顶节网格加密后的预压响应','Preload response with a refined concrete mesh',[30,21,24,35,36],rt)
note('注　图5 采用原混凝土网格，按实际变形显示竖向位移，单位 m。表5 沿壁厚由 2 层加至 4 层，沿高度由 4 层加至 8 层。')
body('同为 175 mm 偏心距，外移筋端比加宽承托少张开 1.789 mm，混凝土主拉峰值却高 1.800 MPa。原网格的开距差为 1.785 mm。')

heading('承托面摩擦对法兰弯曲和混凝土环向受力的影响')
body('两种等偏心构造均采用法向硬接触。以无摩擦模型对照原模型。原摩擦系数 0.57 与文献[4]中干燥界面的建议值相同。')
body(r'以高程 112 m 的承托内缘为矩心，取法兰底面接触力和筋端等效力。以 $r_j$ 和 $y_j$ 表示第 $j$ 个力作用点变形后的径向和竖向坐标，单位为 m。$F_{rj}$ 向外为正，$F_{yj}$ 向上为正。沿周向累加各点局部力矩，再折算至每束筋。')
eq(r'M_{\mathrm{loc}}=\frac{1}{36}\sum_j\big[(r_j-R_i)F_{yj}-(y_j-112)F_{rj}\big]','9')
rc=[['每束力矩（kN·m）','仅移筋\n有摩擦','仅移筋\n无摩擦','加宽承托\n有摩擦','加宽承托\n无摩擦']]
for title,name in [('竖向力项','vertical_per_bundle_kNm'),('径向力项','radial_per_bundle_kNm'),('其中的摩擦项','tangential'),('两项合计','local_couple_per_bundle_kNm')]:
    vals=[a['tangential'][k] if name=='tangential' else e['mu'][k][name] for k in ('GR','ZR','GB','ZB')]
    rc.append([title]+[fmt(z)if z else '0'for z in vals])
tbl('6','预压末态法兰每束筋对应的局部弯矩','Local bending moments per tendon at the end of prestressing',[42,26,26,26,26],rc)
body('去掉摩擦后，约 20.62 kN·m 的反向力矩消失。竖向力矩变化均小于 0.23 kN·m，最大开距分别增加 31.40% 和 39.04%。',pre=5)
fig('6','筋端外移后，混凝土顶节同一剖面的环向正应力（MPa）','Hoop stress in the upper concrete segment with the tendon shifted outwards (MPa)',[contact/'interface'/k/'Hoop_MPa.png'for k in ('GR','ZR')],[53,53],['摩擦系数 0.57','无摩擦'])
body('图6 顶行左起第 2 个单元的径向位移由无摩擦时的 −0.518 mm 变为 +0.677 mm，环向应力由 −7.785 MPa 变为 +10.328 MPa。该层 192 个积分点均由环向受压转为受拉。')

heading('5.6.3　混凝土顶节受拉位置与峰值迁移')
body(r'各自跟踪原摩擦下主拉应力最大的第 548 号单元。以 $s_0$、$s_{0.57}$ 表示无摩擦、原摩擦时该点的环向应力。按两端点连线估算应力过零时的摩擦系数。')
eq(r'\widehat{\mu}_0=-\frac{0.57s_0}{s_{0.57}-s_0}','10')
body('两案估计值为 0.24499 和 0.26311。取中点并保留两位小数，在 0.25 另算两组。移筋与加宽承托的预测环向应力为 +0.159 和 −0.364 MPa，计算值为 +0.037 和 −0.482 MPa，移筋时已接近零。')
body('高程 111.825 m 的 192 个积分点环向应力均值分别为 −1.634 和 −2.205 MPa。移筋后第 2、4 圈共 96 点仍受拉，加宽承托后全部点受压。')
ry=[['构造','摩擦系数','开距峰值\n（mm）','主拉峰值\n（MPa）','峰值高程\n（m）','主拉方向']]
for i,k in enumerate(('ZR','IR','GR','ZB','IB','GB')):
    v=e['trial'][k]
    ry.append(['仅移筋'if i<3 else '加宽承托',['0','0.25','0.57'][i%3],fmt(v['max_COPEN_mm']),fmt(v['peak_s1_MPa']),fmt(v['peak_height_m']),'近竖向'if i%3==0 else '近环向'])
tbl('7','各构造法兰开距与混凝土顶节主拉峰值','Peak flange opening and maximum principal stress in the upper concrete segment',[24,22,25,25,25,25],ry)
fig('7','仅移筋时三种摩擦条件下的混凝土最大主应力（MPa）','Maximum principal stresses for the shifted tendon at three friction levels (MPa)',[contact/'interface'/k/'Smax_MPa.png'for k in ('ZR','IR','GR')],[40.3]*3,['无摩擦','摩擦系数 0.25','摩擦系数 0.57'])
body('移筋后，混凝土所受切向力沿各自半径向外的投影之和为 0、12.412 和 28.553 MN。开距逐步减小，主拉峰值先降后升，控制位置移回顶层。')

heading('6.2　主要创新点')
body('（1）根据截面弯矩贡献选取振型。沿合弯矩方向投影，识别了高阶振型对峰值的抵消作用。原塔连续取前 39 阶时，四向检查漏掉 34 个峰值差超过 1% 的时段。按弯矩贡献取同样数量，四种构造各 378 个风震时段的峰值差和时程差在各地震方向均小于 1%。',0)
body('（2）解释了法兰开距减小而混凝土主拉应力升高的条件。两种等偏心构造的界面切向力均抵消部分法兰弯矩，同时向外牵拉混凝土。对比固定点和全域峰值，发现受拉区沿高度迁移，顶层平均受压时局部仍可受拉。',0,pre=5)
heading('6.3　研究局限与展望',False)
body('90 阶解为数值基准。九类地震输入中，仅四类的两个固定水平向组均谱均满足本研究 20% 偏差限值。原方向单震按弯矩取 39 个振型时，原塔最大时程差仍达 1.917%。新场址须用独立风样和地震动复核。')
body('Dong 等[5]考察了过渡段与预埋锚板之间的抗滑性能。本文考察法兰直接支承于混凝土上的预压状态。界面压力及构造与文献[4]的试验不同。三个摩擦取值不能确定最优值。实际开裂须结合构造与材料试验判断。')
heading('参考文献',False)
for t in (
'[1] CHOPRA A K. Modal analysis of linear dynamic systems: physical interpretation[J]. Journal of Structural Engineering, 1996, 122(5): 517–527. DOI: 10.1061/(ASCE)0733-9445(1996)122:5(517).',
'[2] TORRIELLI A, GIUSTI A, BRUSCO S, et al. The contribution of higher order modes in the dynamic response of slender vertical structures with application to wind turbine towers[J]. Engineering Structures, 2024, 308: 117886. DOI: 10.1016/j.engstruct.2024.117886.',
'[3] ATHANATOPOULOU A M. Critical orientation of three correlated seismic components[J]. Engineering Structures, 2005, 27(2): 301–312. DOI: 10.1016/j.engstruct.2004.10.011.',
'[4] RABBAT B G, RUSSELL H G. Friction coefficient of steel on concrete or grout[J]. Journal of Structural Engineering, 1985, 111(3): 505–515. DOI: 10.1061/(ASCE)0733-9445(1985)111:3(505).',
'[5] DONG Y, HE M, ZENG K, et al. Structural analysis methods and key influencing factors on the performance of segmented steel–concrete hybrid wind turbine towers[J]. Buildings, 2025, 15(20): 3786. DOI: 10.3390/buildings15203786.'):
    ref({'text':t});d.paragraphs[-1].paragraph_format.line_spacing=Pt(14.3);article.append(dict(kind='reference',text=t))
z=p(1,16,6,0,together=True)
write(z,'计算资料',10.5,HEI)
for title,key in [('振型选择','section_modes_0101/direction/README.md'),('同向检验','section_modes_0101/direction/spectrum/README.md'),('塔壁改型','BOTH_WALLS.md'),('承托面接触','bearing_test_0101/TANGENT.md'),('预压预测复核','bearing_test_0101/INTERIOR.md')]:
    write(z,'　',10.5);url(z,title,'https://github.com/g2066203208-beep/voxel-frontier/blob/df62730a61c8a9e262cbae854ab74e021569733a/research/wind-tower/manuscript-history/2027-01-01-record-validation/'+key)
freeze()
