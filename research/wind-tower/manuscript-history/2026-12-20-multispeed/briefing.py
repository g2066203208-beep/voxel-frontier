"""Update the archived school discussion documents and check them against BF8 controls."""
from pathlib import Path
from lxml import etree as E
import csv,zipfile
base=Path(__file__).resolve().parent
v=base.parent/'2026-12-19-advisor-scope/v08'
target=base/'v09/deliver'
template=(v/'meeting/reply-20261220/build.py').read_text(encoding='utf8')
with (base/'results/pairs.csv').open(encoding='utf8') as f:rows=[r for r in csv.DictReader(f) if r['window']=='common']
assert len(rows)==42
u=max(rows,key=lambda r:float(r['U_m']))
a=max(rows,key=lambda r:float(r['A_ms2']))
assert (u['speed_mps'],u['turbulence'],u['eq'])==('11.4','1ETM','EQ05')
assert (a['speed_mps'],a['turbulence'],a['eq'])==('19.20214','1ETM','EQ01')
gap=100*(1-float(u['A_ms2'])/float(a['A_ms2']))
assert round(gap,2)==14.81
def outcomes(r,key):
    return [format(float(r['wind_'+key]),'.4f'),format(float(r[key]),'.4f'),format(float(r[key+'_change_pct']),'.2f')+'%']
slide={0:'位移与加速度由不同风况和地震记录控制',1:'仅验算位移最大的一项',2:'加速度包络会低估 14.81%',
       3:'比较三档风速、两类湍流和七组地震动。位移由 11.4 m/s 与 EQ05 控制，加速度由 19.202 m/s 与 EQ01 控制。',5:'两项均为极端湍流，单风与组合取相同时段。',
       6:'BF8 降阶模型，1% 阻尼，取起震后前 80 s'}
for i,value in enumerate(outcomes(u,'U_m')):slide[12+i]=value
for i,value in enumerate(outcomes(a,'A_ms2')):slide[16+i]=value
changes={'ppt/slides/slide1.xml':{6:'研究稿   V31-R52-09'},'ppt/slides/slide9.xml':slide,
'ppt/notesSlides/notesSlide9.xml':{1:'30 s起震，在同一80 s时段逐分量组合，再取水平合量峰值。继承14项额定组合，补入28项非额定组合。若只保留位移控制组合，加速度为0.9488 m/s²，较42项中的最大值低14.81%。换一个比较基准，三档风速的加速度包络比仅用额定风速高6.60%。若取各记录全长，加速度控制记录变为EQ07。BF8未输出法兰积分点应力。',3:'论文表4-16、图4-17，PDF第124～125页。原始数据见results/pairs.csv及qa/controls.csv。'}}
with zipfile.ZipFile(v/'deliver/Advisor.pptx') as old,zipfile.ZipFile(target/'Advisor.pptx','w',zipfile.ZIP_DEFLATED) as out:
    for f in old.namelist():
        b=old.read(f)
        if f in changes:
            xml=E.fromstring(b)
            entries=xml.findall('.//{*}t')
            for id,txt in changes[f].items():entries[id].text=txt
            b=E.tostring(xml,xml_declaration=True,encoding='UTF-8',standalone=True)
        out.writestr(f,b)
with zipfile.ZipFile(target/'Advisor.pptx') as z:assert z.testzip() is None
# Keep V08's checks on historical claims. Build the reply as a separate local file.
s=template.replace('root=Path(__file__).resolve().parent\nv=root.parents[1]',"root=target")
s=s.replace("site='https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/downloads/V31-R52-08/'",
            "site='https://raw.githubusercontent.com/g2066203208-beep/voxel-frontier/b10883731c3c8479029165d53b5839624b917ede/research/wind-tower/manuscript-history/2026-12-20-multispeed/v09/deliver/'")
s=s.replace('审阅稿 V31-R52-08','审阅稿 V31-R52-09').replace('153 页','157 页').replace('整理了 9 页逐项回复和 15 页汇报稿','本次同步修订了 15 页汇报稿')
for a1,b1 in [('表 3-9、表 4-13\\x27,(62,116)',"表 3-9、表 4-16\\x27,(63,124)"),('(47,83,119)','(47,84,121)'),('(95,115,120)','(96,117,122)'),('(137,139)','(142,143)'),('(139,142,143)','(143,146,147)')]:
    a1=a1.replace('\\x27',"'");b1=b1.replace('\\x27',"'")
    assert a1 in s,a1
    s=s.replace(a1,b1)
swap={'我另取原构造的':'为比较相同荷载传递条件下的响应，我补算了四组非额定风轮气动力和同场塔身荷载。三档风速、两类湍流与七组地震动组成 42 项对照，其中 14 项沿用，28 项为新增降阶组合。每种风况仅取一条风时程。',
      '我另用 30 阶':'在起震后前 80 s，11.4 m/s 与 EQ05 的组合控制位移，19.202 m/s 与 EQ01 的组合控制加速度，均为极端湍流。仅看额定风速会漏掉高风控制的加速度峰值。全组加速度包络比额定组高 6.60%。'}
for start,val in swap.items():
    old,=[l for l in s.splitlines() if l.startswith("body('"+start)]
    s=s.replace(old,"body("+repr(val)+")")
s=s.replace('本轮利用已保存结果补做振型配对、峰值和分区应力对比，没有重复求解。','本次沿用上述结果，没有重复求解已完成的 Abaqus 工况。')
s=s.replace("h('五、地震强度扩大后，哪里需要重点检查','表 4-1、表 4-12、图 4-16',(96,117,122))","h('五、地震强度扩大后，哪里需要重点检查','表 4-12、图 4-16、表 4-16',(117,122,124))")
exec(compile(s,'archived_reply.py','exec'),{'target':target,'v':v,'__file__':__file__})
print('Advisor 15 slides and updated reply',target)
