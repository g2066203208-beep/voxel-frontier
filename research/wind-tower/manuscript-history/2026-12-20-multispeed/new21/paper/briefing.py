"""Keep the discussion deck's master, update the comparison slides, add actual joint results."""
from pathlib import Path as P
from lxml import etree as X
from copy import deepcopy
from zipfile import ZipFile,ZIP_DEFLATED
import csv,hashlib,sys
from PIL import Image
home=P(__file__).resolve().parent
root=home.parent
out=home/'v12/meeting'
out.mkdir(parents=True,exist_ok=True)
with ZipFile(root.parent/'v09/deliver/Advisor.pptx')as z:
    data={f:z.read(f) for f in z.namelist()}
def xml(path):return X.fromstring(data[path])
def write(path,node):data[path]=X.tostring(node,encoding='utf-8',xml_declaration=True)
def names(i):return (f'ppt/slides/slide{i}.xml',f'ppt/notesSlides/notesSlide{i}.xml',f'ppt/slides/_rels/slide{i}.xml.rels',f'ppt/notesSlides/_rels/notesSlide{i}.xml.rels')
main='ppt/presentation.xml'
rel='ppt/_rels/presentation.xml.rels'
typ='[Content_Types].xml'
pr=xml(main);rels=xml(rel);types=xml(typ)
slides=pr.find('.//{*}sldIdLst')
old=list(slides)
def edit(p,repl):
    b=xml(p);text=b.findall('.//{*}t')
    for idx,value in repl.items():text[idx].text=value
    write(p,b)
def clone(template,new,pos,words,note,source,four=False,fig=None):
    pt,nt,rs,rn=names(new)
    for x,y in zip(names(template),names(new)):
        data[y]=data[x]
        if y in (rs,rn):
            data[y]=data[y].replace(('slide%d.xml'%template).encode(),('slide%d.xml'%new).encode()).replace(('notesSlide%d.xml'%template).encode(),('notesSlide%d.xml'%new).encode())
        else:
            tag=deepcopy(next(q for q in types if q.get('PartName')=='/'+x));tag.set('PartName','/'+y);types.append(tag)
    b=xml(pt)
    assert len(b.findall('.//{*}t'))+(4 if four else 0)==len(words)
    if four:
        table=b.find('.//{*}tbl')
        table.append(deepcopy(table.findall('{*}tr')[-1]))
        for row in table.findall('{*}tr'):row.set('h','548640')
        for col,width in zip(table.findall('.//{*}gridCol'),[1333500,1620000,1620000,1536525]):col.set('w',str(width))
    if fig:
        img=b.find('.//{*}pic')
        for sr in img.findall('.//{*}srcRect'):sr.clear()
        o,e=list(img.find('.//{*}xfrm'));cy=4300000
        with Image.open(fig) as im:cx=round(cy*im.width/im.height)
        o.set('x',str(8515350-cx//2));o.set('y','1250000');e.set('cx',str(cx));e.set('cy',str(cy))
        img.find('.//{*}cNvPr').set('descr','混凝土侧合弯矩、剪力与法兰等效应力时程')
        data[rs]=data[rs].replace(b'image10.png',b'case09.png');data['ppt/media/case09.png']=fig.read_bytes()
    write(pt,b);edit(pt,{i:t for i,t in enumerate(words)if t is not None})
    notes=xml(nt).findall('.//{*}t')
    edit(nt,{i:(note if i==1 else source if i==3 else '')for i in range(1,len(notes))if i!=2})
    r=deepcopy(next(r for r in rels if r.get('Type').endswith('/slide')))
    rid='Rcomparison'+str(new);r.set('Target','/'+pt);r.set('Id',rid);rels.append(r)
    q=deepcopy(old[-1]);q.set('id',str(270+new));q.set(next(k for k in q.attrib if k.endswith('}id')),rid)
    slides.insert(slides.index(old[pos-1]),q)
def table(f):return list(csv.DictReader(f.open(encoding='utf-8')))
def flatten(rows):return [x for r in rows for x in r]
def load(tag):return table(root/('results'+tag)/'peaks.csv')
edit(names(1)[0],{6:'研究稿   V31-R52-12'})
edit(names(8)[0],{1:'7 度罕遇目标下的组合加速度',9:'BF8 首阶定幅的 EQ07 与 11.4 m/s 极端湍流组合'})
edit(names(9)[1],{3:'论文表4-16、图4-17，results/pairs.csv及qa/controls.csv。'})
edit(names(10)[0],{1:'额定风与 EQ04 的 IR120 对照'})
edit(names(13)[0],{0:'额定风与 EQ04 对照中，法兰峰值降幅约为 7%'})
edit(names(14)[0],{1:'额定风与 EQ04 组合',2:'峰值应力比仅降低 0.417%'})
wind=table(root/'wind_moment_B/results.csv')
v=[next(q for q in wind if q['case']==k and float(q['start_s'])==30.)for k in ['V15','V24']]
def change(k):return 100*(float(v[1][k])/float(v[0][k])-1)
rows=[['指标','15 m/s','24 m/s','变化']]
for key,title,z in [('avg_rotor_alongwind_MN','风轮力',1),('avg_tower_alongwind_MN','风阻',1000),('Mhorizontal_peak_MNm','合弯矩',1)]:
    rows.append([title]+['%.3f'%(float(d[key])*z) for d in v]+['%+.1f%%'%change(key)])
clone(13,16,10,['风速升高时，塔身风阻和风轮推力的变化方向相反','15 与 24 m/s 正常湍流','均采用新生成的全场入流','两档平均桨距角为 11.31° 和 22.07°。风轮力与塔身风阻取顺风向均值，塔身仅计 112 m 以上部分。',None,'外风弯矩峰值下降，标准差却上升 32.21%。','风轮力、风阻、合弯矩峰值单位依次为 MN、kN、MN·m']+flatten(rows),
'两档风使用同一随机种子分别生成，每档风轮与塔身共用同一入流。24 m/s为运行样本。右表以112 m截面中心取矩，尚未计入结构惯性和地震作用。','第3章、第4.6.9节，wind_moment_B/results.csv。')
def summary():
    rec=load('A')+[r for r in load('B')if r['case']!='E07']
    assert len(rec)==18
    def val(mm,k,name):return float(next(r[name]for r in rec if r['mm']==mm and r['case']=='C'+k))
    rows=[['风速','位移','加速度','合弯矩']]
    plate=[['风速','100 mm','120 mm','降幅']]
    codes=[('09','9.344'),('15','15.000'),('19','19.202'),('24','24.000')]
    secs=table(root/'sections/A_transfer.csv')+table(root/'sections/B_transfer.csv')
    for k,s in codes:
        moment=next(float(r['CT_M_max_MNm'])for r in secs if r['case']=='C'+k and r['thickness_mm']=='100')
        rows.append([s,'%.3f'%val('100',k,'U_m'),'%.3f'%val('100',k,'Aa_m_s2'),'%.3f'%moment])
        x,y=[val(mm,k,'plate_MPa')for mm in ('100','120')]
        plate.append([s,'%.3f'%x,'%.3f'%y,'%.2f%%'%(100*(1-y/x))])
    def high(col):return max(rows[1:],key=lambda row:float(row[col]))[0]
    clone(13,17,15,['四档正常湍流与同一双向地震动的组合响应','位移峰值最大的一档为 '+high(1)+' m/s','加速度峰值最大的一档为 '+high(2)+' m/s','对原构造施加 30 s 风荷载后，继续施风并输入 EQ07。位移与绝对加速度取 160 m 参考点的水平合量。',None,'混凝土侧合弯矩取 250 个保存帧的峰值。','从左至右的单位为 m/s、m、m/s²、MN·m']+flatten(rows),
    '每档仅一个固定种子。按BF8一阶目标给EQ07定幅，未达到完整场地谱匹配。不能从本表推算超越概率或全风速包络。','第4章表4-17，resultsA、resultsB、sections。',True)
    clone(14,18,15,['只查看弯矩最大时刻会漏掉法兰的高应力','法兰应力在 126 s 达峰','混凝土侧合弯矩在 131 s 达峰','5 s 内合弯矩从 93.66 升至 96.19 MN·m，','合剪力从 2.05 降至 1.80 MN，法兰应力','从 364.09 降至 362.02 MPa。',None,'顶节第一主应力也在 131 s 达峰。','线弹性结果无法判定开裂范围。','9.344 m/s 与 EQ07 组合，原构造整秒帧'] ,
    '图示均为按整秒读取的真实截面和法兰场。48个选点另按0.05 s读取，其中最大值为368.132 MPa，在153.25 s出现。两种输出的空间与时间分辨率不同。','第5章图5-12，sections/A_frames.csv、resultsA/crown.csv。',fig=home/'fig/joint_time.png')
    n=sum(val('120',k,'plate_ratio')<val('100',k,'plate_ratio')for k,s in codes)
    clone(13,19,15,['加厚后还需检查外缘应力与板厚对应的名义强度','四档风与 EQ07 组合','名义应力比降低的有 %d 档'%n if n else '四档名义峰值应力比均未降低','内环厚度由 100 mm 增至 120 mm，名义屈服强度由 315 降至 295 MPa。应力降幅须超过 6.35%，名义应力比才会降低。',None,'9.344 m/s 组合下，外缘应力峰值增加 5.34%。','风速以 m/s 计，两构造的法兰保存帧峰值以 MPa 计']+flatten(plate),
    '内环局部应力峰值下降并不等于整体强度裕量提高。这里按板厚分档的名义强度作筛查，不能直接判定动力屈服。','第5章表5-14，resultsA/peaks.csv、resultsB/peaks.csv。',True)
summary()
write(main,pr);write(rel,rels);write(typ,types)
app=xml('docProps/app.xml')
for t in ['Slides','Notes']:app.find('.//{*}'+t).text=str(len(slides))
write('docProps/app.xml',app)
with ZipFile(out/'Advisor.pptx','w',ZIP_DEFLATED) as z:
    for path,content in data.items():z.writestr(path,content)
print('slides',len(slides))
