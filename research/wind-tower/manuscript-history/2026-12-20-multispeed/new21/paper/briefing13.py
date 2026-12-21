"""Keep the discussion deck's master, update the comparison slides, add actual joint results."""
from pathlib import Path as P
from lxml import etree as X
from copy import deepcopy
from zipfile import ZipFile,ZIP_DEFLATED
import csv,json
from PIL import Image
home=P(__file__).resolve().parent
root=home.parent
out=home/'v13/meeting'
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
    texts=b.findall('.//{*}t')
    if four:
        # Use the original native table. Keep rows, outer extent and cells consistent.
        t=b.find('.//{*}tbl')
        assert len(texts)==23 and len(words)%4==3
        total=(len(words)-7)//4
        assert total in (5,6,9)
        while len(t.findall('{*}tr'))<total:
            t.append(deepcopy(t.findall('{*}tr')[-1]))
        rowheight={5:563880,6:539750,9:429260}[total]
        frame=t.getparent().getparent().getparent()
        off,ext=list(frame.find('./{*}xfrm'))
        off.set('y',str(3450000-total*rowheight//2))
        ext.set('cy',str(total*rowheight))
        for row in t.findall('{*}tr'):
            row.set('h',str(rowheight))
            for prop in row.findall('.//{*}tcPr'):
                prop.set('marT','22860')
                prop.set('marB','22860')
        widths=[1333500,1620000,1620000,1532025] if new!=20 else [1873250,1432250,1432250,1367775]
        for col,width in zip(t.findall('.//{*}gridCol'),widths):col.set('w',str(width))
        assert sum(widths)==int(ext.get('cx'))
        if new in (20,21):
            for r in t.findall('.//{*}rPr'):r.set('sz','1400')
    assert len(b.findall('.//{*}t'))==len(words)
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
aux=root/'height13/data'
ind=json.loads((aux/'independent.json').read_bytes())
win=json.loads((aux/'window.json').read_bytes())
src=json.loads((aux/'profile_check.json').read_bytes())
assert src['verified'] and ind['verified'] and src['model']=='IR120' and src['input_sha256']==ind['input_sha256']
assert all(ind[t]['n']==49800 and ind[t]['max_error_frame_peak_MPa']<3.31e-6 for t in ('W11','D11'))
assert round(ind['W11']['max_MPa'],3)==330.713
assert win['start']==76.385 and win['end']==137.975 and win['paired_frames']==61 and win['positive']==31
profile=table(aux/'profile_peaks.csv')
assert len(profile)==105 and src['fields_per_case']==250
windows=table(aux/'window.csv')
wdata={(q['window'],int(q['segment'][5:7])):q for q in windows}
assert len(wdata)==62
increases=[float(wdata['central',j]['pct'])for j in range(1,32)]
assert [round(min(increases),2),round(max(increases),2)]==[6.22,10.78]
assert all(abs(float(wdata['all',j]['pct']))<.001 for j in (1,31))
edit(names(1)[0],{6:'研究稿   V31-R52-13'})
edit(names(1)[1],{1:'各位老师好。研究对象为158 m钢混混合塔筒。风与地震荷载组合作用下，哪些风速控制整体响应？加厚法兰内环后，钢混结合部的各项需求是否同步降低？'})
edit(names(2)[0],{0:'法兰内环加厚后，结合部各项需求会同步降低吗？',2:'比较单风、单震及风与地震荷载组合下的塔身响应、交界处截面内力和法兰应力。'})
edit(names(2)[0],{4:'整塔共 24 个动力分析步。原有 22 步，另补加厚方案的额定单风和 7 度设防组合。'})
edit(names(2)[1],{1:'保留首批研究成果，整塔多风速分析原有22步，每种构造4个单风、1个单震、6个组合。再为内环加厚方案补2步，分别为无附加重力的11.4 m/s单风及同一风与EQ07的7度设防目标组合，合计24步。分量反算不另计分析步。',3:'rated/results/extraction.csv、height13/data/independent.json。'})
edit(names(4)[1],{1:'何泽瑜的0.1361 Hz来自集中质量模型的自由衰减仿真。原型复现误差为0.79%，不能套用到首频偏高13.18%的详细模型。按塔顶归一，文献式（3.24）在112 m处的首弯振幅为0.4985。本文低预压模型前两阶的相应主向振幅为0.4923和0.4935。该项只比较一处形状，不能用于验证整机全部四阶。',3:'论文第二章表2-9、表2-10。何泽瑜学位论文式（3.24）、表3-4、表4-1及 modal_review/README.md。'})
edit(names(5)[1],{3:'论文第二章原生振型，K05.odb 的 MODAL_30 第1至4帧，modes/viewer.py。'})
edit(names(7)[0],{0:'20 年内至少一次超越的概率与情景选样',1:'5 年一遇风速为 15.77 m/s',2:'10 年一遇风速为 16.39 m/s',3:'按各年独立估算，20 年内至少一次超越这两档风速的概率分别为 98.85% 和 87.84%。'})
edit(names(8)[0],{1:'7 度罕遇目标下的组合加速度',3:'固定设防水准，6、7、8 度的位移',4:'依次为 1.8267、1.8565、2.0483\u00a0m。',9:'BF8 首阶定幅的 EQ07 与 11.4 m/s 极端湍流组合'})
edit(names(9)[1],{3:'论文表4-16、图4-17，results/pairs.csv及qa/controls.csv。'})
wind=table(root/'wind_moment_B/results.csv')
v=[next(q for q in wind if q['case']==k and float(q['start_s'])==30.)for k in ['V15','V24']]
def change(k):return 100*(float(v[1][k])/float(v[0][k])-1)
rows=[['指标','15 m/s','24 m/s','变化']]
for key,title,z in [('avg_rotor_alongwind_MN','风轮力',1),('avg_tower_alongwind_MN','风阻',1000),('Mhorizontal_peak_MNm','合弯矩',1)]:
    rows.append([title]+['%.3f'%(float(d[key])*z) for d in v]+['%+.1f%%'%change(key)])
clone(13,16,10,['风速升高时，塔身风阻与风轮推力的变化方向相反','15 与 24 m/s 正常湍流','每档独立生成全场入流','结构步 30～278.995\u00a0s 内，叶片 1 的平均桨距角为 11.31° 和 22.07°。两项力取顺风向均值，风阻仅计 112\u00a0m 以上部分。',None,'外风弯矩峰值下降，标准差却上升 32.21%。','风轮力、风阻、合弯矩峰值单位依次为 MN、kN、MN·m']+flatten(rows),
'两档风使用同一随机种子分别生成，每档风轮与塔身共用同一入流。24 m/s为运行样本。右表以112 m截面中心取矩，尚未计入结构惯性和地震作用。','第3章、第4.6.9节，wind_moment_B/results.csv。')
def summary():
    folder=root/'rated/results'
    audit=json.loads((folder/'checks.json').read_bytes())
    assert set(audit)=={'100','120'} and all(all(a['checks'].values()) for a in audit.values())
    five={(r['mm'],r['case']):r for r in table(folder/'five_speed.csv')}
    rated={(r['mm'],r['case']):r for r in table(folder/'peaks.csv')}
    assert len(five)==20 and len(rated)==8
    def val(mm,k,name):return float(five[mm,'C'+k][name])
    rows=[['风速','位移','加速度','合弯矩']]
    plate=[['风速','100 mm','120 mm','降幅']]
    codes=[('09','9.344'),('11','11.4'),('15','15'),('19','19.202'),('24','24')]
    for k,s in codes:
        rows.append([s]+['%.3f'%val('100',k,name)for name in ['U_m','Aa_m_s2','CT_M_max_MNm']])
        x,y=[val(mm,k,'plate_MPa')for mm in ('100','120')]
        plate.append([s,'%.3f'%x,'%.3f'%y,'%.2f%%'%(100*(1-y/x))])
    def high(col):
        k=['U_m','Aa_m_s2','CT_M_max_MNm'][col-1]
        return max(codes,key=lambda pair:val('100',pair[0],k))[1]
    clone(13,17,15,['五档正常湍流与同一双向地震动的组合响应','位移峰值最大的一档为 '+high(1)+' m/s','加速度峰值最大的一档为 '+high(2)+' m/s','原构造先施风 30\u00a0s，随后持续施风并加入按 7 度罕遇目标定幅的 EQ07。位移与绝对加速度取 160\u00a0m 参考点水平合量。',None,'混凝土侧合弯矩取 250 帧中的最大值。','各列单位依次为 m/s、m、m/s²、MN·m']+flatten(rows),
    '同一随机种子下逐档比较起震后248.995 s。11.4 m/s沿用原正常湍流记录，新计算该风与EQ07的组合。EQ07按降阶模型首阶、7度罕遇目标定幅，未匹配完整场地谱。不能由五个样本推得风速包络。','论文第四章，rated/results/five_speed.csv、rated/input/README.md。',True)
    # Common operating point with a fixed waveform, no conflation with historical EQ04.
    moments={(r['thickness_mm'],r['case']):r for r in table(folder/'transfer.csv')}
    vals=[['原构造','多遇目标','罕遇目标','增减率']]
    for label,name in [('位移','U_m'),('绝对加速度','Aa_m_s2'),('合弯矩','CT_M_max_MNm'),('法兰应力','plate_MPa')]:
        source=moments if name=='CT_M_max_MNm' else rated
        x,y=[float(source['100',case][name])for case in ['F11','C11']]
        assert x>0
        vals.append([label,'%.3f'%x,'%.3f'%y,'%+.1f%%'%(100*(y/x-1))])
    dy=lambda key:100*(float(rated['100','C11'][key])/float(rated['100','F11'][key])-1)
    clone(13,20,15,['固定额定风与地震波形，比较两种地震水准','11.4 m/s 正常湍流','原构造，7 度多遇与罕遇目标','原构造全法兰峰值变化 %+.2f%%，外缘峰值变化 %+.2f%%。'%(dy('plate_MPa'),dy('outer_MPa')),None,'加厚方案另补了 7 度设防组合。','各行单位依次为 m、m/s²、MN·m、MPa']+flatten(vals),
    '两种水准均按BF8首阶谱值调幅，保留两水平分量。参考点位移及绝对加速度每0.005 s采样。混凝土侧合弯矩和法兰全域应力为250个保存帧的峰值，各项独立取峰。原构造多遇步从中断作业的完整分析步读取，罕遇步单独补算。后者与加厚方案均按各自预压和重力平衡态取值。','论文第四章、第五章，rated/results/peaks.csv、transfer.csv、checks.json。',True)
    heights=table(folder/'height.csv')
    rings={}
    for case in ['W11','E07','C11']:
        rings[case]={float(r['height_m']):float(r['Aa_m_s2']) for r in heights if r['mm']=='100' and r['case']==case and int(r['nodes'])>1}
    hh=sorted(rings['C11'])
    assert len(hh)==8 and abs(hh[-1]-158)<.001
    def elevation(y):return ('%.3f'%y).rstrip('0').rstrip('.')
    hmax=max(hh,key=lambda y:rings['C11'][y])
    hj=min(hh,key=lambda y:abs(y-112))
    assert abs(hj-112)<.01
    tab=[['高度','单风','单震','组合']]+[[elevation(y)]+['%.3f'%rings[case][y]for case in ['W11','E07','C11']]for y in hh]
    clone(13,21,15,['额定风与罕遇目标地震作用下的沿高绝对加速度','八个塔环的组合响应中','最大值位于 '+elevation(hmax)+' m 处','交界环峰值为 %.3f\u00a0m/s²。对原构造各环逐时平均水平分量，加回地面加速度后再取合量。'%rings['C11'][hj],None,'单风与单震环响应由两组合同步分离。','高度以 m 计，水平合量峰值以 m/s² 计']+flatten(tab),
    '原构造共312个节点，各环先算水平两向的有符号均值，按分量补入地面加速度后再取模、取峰。两组合保留同一风时程，地震分量成比例。在线性扰动范围内分离单风和单震，与独立单震核对参考点和法兰分量。旧单风含附加重力，未作等荷载验证。这里的组合和单震均为7度罕遇目标，环输出间隔0.025 s并含末点。八个塔环的极值不代表全塔所有局部节点的最大值。','论文第四章图4-19为额定风两级组合的八环结果。rated/results/height.csv、checks.json。',True)
    comparison=[['高度','单风','组合','增幅']]
    for j in [1,16,25,31]:
        line=wdata['central',j]
        comparison.append([line['cut_m'],format(float(line['W']),'.3f'),format(float(line['D']),'.3f'),format(float(line['pct']),'.2f')+'%'])
    clone(13,18,15,['地震动主要时段内，31 处弯矩增量峰值均升高','IR120，额定风与 7 度设防目标','起震后 76.385～137.975\u00a0s','该时段对应双向地面加速度平方和累积积分的 5%～95%。比较 61 个整秒场，混凝土截面组合峰值比单风高 6.22%～10.78%。',None,'全窗内，近底与顶节变化率均近于零。','截面高度以 m 计，合弯矩增量峰值以 MN·m 计']+flatten(comparison),
        '图4-16在额定风下比较35段顶环位移与各段轴向应力增量、31个混凝土截面的合弯矩增量。仅积分混凝土，不含筋束。全窗用249个整秒场和末帧，0.455和109.55 m两处的组合峰值分别出现在起震后30和27 s。双向地面加速度平方和累积积分的5%到95%落在起震后76.385至137.975 s。此段内上面两处的组合峰时分别为124和96 s。不同时间窗的控制时刻不同。独立单风和设防组合均在IR120上求解，设防单震由两者的有符号分量之差获得。','第四章图4-16。height13/data/profile_peaks.csv、window.csv、window.json。',True)
    n=sum(val('120',k,'plate_ratio')<val('100',k,'plate_ratio')for k,s in codes)
    clone(13,19,15,['加厚后还需检查外缘应力与板厚对应的名义强度','五档风与 EQ07，7 度罕遇目标','名义应力比降低的有 %d 档'%n if n else '五档名义应力比均未降低','内环厚度由 100 mm 增至 120 mm，名义屈服强度由 315 降至 295 MPa。应力降幅超过 6.35% 后，名义应力比才会降低。',None,'9.344 m/s 组合下，外缘峰值升高 5.34%。','各列依次为风速（m/s）、法兰峰值（MPa）及降幅']+flatten(plate),
    '按7度罕遇目标比较两种厚度。24 m/s时，内环加厚后全法兰峰值从351.294降至329.599 MPa，外缘却从150.958升至160.478 MPa。按板厚分档，名义应力比从1.1152升至1.1173。此项线性筛查不能判定动力屈服及极限承载力。','论文第五章，rated/results/five_speed.csv、GB/T 1591—2018表7。',True)
summary()
# Remove all four historical response graphics from the package. Replace slides
# 6 and 14 with native table shapes, and 11 and 12 with the paired raw ODB exports.
def corrected():
    folder=root/'rated/results'
    audit=json.loads((folder/'checks.json').read_bytes())
    assert all(not r['legacy_equivalence']['same_loading'] and not r['legacy_equivalence']['included_in_new_wind_series'] for r in audit.values())
    def records(name,key='mm'):
        return {(q[key],q['case']):q for q in table(folder/(name+'.csv'))}
    five=records('five_speed')
    v=records('peaks')
    m=records('transfer','thickness_mm')
    a={q['case']:q for q in table(folder/'change_pct.csv')}
    for mm in ('100','120'):
        assert [v[mm,code]['source'] for code in ('W11','E07','F11','C11')]==['signed_combination','A_native','F11_step','C11_step']
        assert all(int(v[mm,code]['plate_fields'])==250 for code in ('W11','E07','F11','C11'))
    def replace(i,terms,note,source):
        p,nt,_,_=names(i)
        assert len(xml(p).findall('.//{*}t'))==len(terms)
        edit(p,{index:txt or '' for index,txt in enumerate(terms)})
        edit(nt,{k:(note if k==1 else source if k==3 else '') for k in range(1,len(xml(nt).findall('.//{*}t'))) if k!=2})
    def table_page(idx,template,words,rows,note,source):
        path,_,rs,_=names(idx)
        r=xml(rs)
        link=next(x for x in r if x.get('Type').endswith('/image'))
        del data[link.get('Target').lstrip('/')]
        r.remove(link);write(rs,r)
        write(path,xml(names(template)[0]))
        replace(idx,words+flatten(rows),note,source)
    wind=[['风速','位移','加速度','合弯矩']]
    for code,s in [('09','9.344'),('11','11.4'),('15','15'),('19','19.202'),('24','24')]:
        row=five['100','W'+code]
        assert row['source']==('signed_combination' if code=='11' else 'native_step')
        wind.append([s]+[format(float(row[k]),'.3f') for k in ('U_m','Aa_m_s2','CT_M_max_MNm')])
    table_page(6,17,['单风作用下，位移与加速度由不同风速控制','原构造的五档正常湍流','11.4 m/s 为额定风速','额定点位移最大，24 m/s 时绝对加速度最大。两者均取 160 m 参考点，合弯矩取结合部混凝土侧。',None,'原构造额定点由两级组合逐分量反算。','各列单位依次为 m/s、m、m/s²、MN·m'],wind,
      '同窗比较风时程30～278.995 s。先从预压和自重平衡态提取振型。两组合的地震输入仅有倍率变化，线性扰动中逐时刻按有符号分量分离额定风。旧单风及旧EQ04组合在平衡后另有竖向重力增量，原改构造均存在这一差别。本表不采用这些旧峰值，也未用22 m/s历史记录推断风速效应。',
      '第四章。rated/results/five_speed.csv、rated/legacy/README.md、rated/legacy/C.md。')
    targets=['W11','E07','C11']
    labels=['单风','单震','组合']
    rows=[['响应峰值']+labels]
    for title,key,src in [('位移 / m','U_m',v),('加速度 / (m/s²)','Aa_m_s2',v),('弯矩 / (MN·m)','CT_M_max_MNm',m)]:
        rows.append([title]+['%.4f'%float(src['100',code][key]) for code in targets])
    total=sum(float(v['100',k]['Aa_m_s2']) for k in targets[:2])
    comb=float(v['100','C11']['Aa_m_s2'])
    replace(10,['为什么不能把单风与单震的峰值直接相加？','11.4 m/s 正常湍流与 EQ07','原构造，7 度罕遇目标','两个加速度峰值之和为','%.4f m/s²，比同步组合峰值'%total,'%.4f m/s² 高 %.2f%%。'%(comb,100*(total/comb-1)),'峰值出现的时刻和方向不同。',None,'单风由两组合分离，单震和组合','分别取独立模态动力分析步。','参考点水平合量与混凝土侧合弯矩，取起震后 248.995 s']+flatten(rows),
      '在同一时刻保留两个水平方向的分量，并对相对加速度加回地面加速度后取水平合量。单震从0 s起算，组合从30 s起震。原构造参考点每项读取49,800点，截面取250个同窗保存时刻。单震来自独立EQ07。组合为额定风及EQ07共同输入，单风按同一初态下的两级组合逐分量反演。峰值之和只是说明合成方法的差别。',
      '第四、五章。rated/results/peaks.csv、transfer.csv、checks.json。')
    for i,mm in [(11,'100'),(12,'120')]:
        pt,_,rs,_=names(i)
        b=xml(pt);pic=b.find('.//{*}pic')
        for sr in pic.findall('.//{*}srcRect'):sr.clear()
        main_result=v[mm,'C11']
        item=next(x for x in json.loads((root/'viewerR/plates_C11.json').read_bytes()) if x['file']=='R'+mm+'_C11.png')
        assert item['site']==main_result['plate_site']=='4974/IP8' and item['t_s']==float(main_result['plate_t_s'])==126.
        assert abs(item['max_IP_MPa']-float(main_result['plate_MPa']))<1.e-4
        file=root/'viewerR'/item['file']
        with Image.open(file) as im:cx=round(4400000*im.width/im.height)
        assert cx<=6440000
        off,ext=list(pic.find('.//{*}xfrm'))
        off.set('x',str(8515350-cx//2));off.set('y','1240000')
        ext.set('cx',str(cx));ext.set('cy','4400000')
        pic.find('.//{*}cNvPr').set('descr','额定风与 EQ07 组合下，内环厚 '+mm+' mm 的法兰总等效应力，126 s')
        write(pt,b)
        old_image=next(x.get('Target') for x in xml(rs) if x.get('Type').endswith('/image'))
        data[old_image.lstrip('/')]=file.read_bytes()
    replace(11,['额定风与 7 度罕遇目标组合下，法兰内侧应力集中','原构造，内环厚 100 mm','全区保存帧峰值 360.774 MPa','混凝土侧合弯矩为 89.046\u00a0MN·m，','外缘应力峰值为 162.833\u00a0MPa。',None,'全区峰值位于第 4974 号单元','第 8 积分点，半径约 1.73 m。','原构造法兰总等效应力，126 s，图例单位为 Pa'],
      '先把同一积分点的初态应力与扰动六分量相加，再计算等效应力。全区用55,296个积分点逐帧搜索。右图来自Abaqus Viewer，显示原构造额定正常湍流与7度罕遇目标组合。定量值从积分点读取，图例只用于定位。',
      '第五章。viewerR/R100_C11.png、plates_C11.json、rated/results/peaks.csv、transfer.csv。')
    replace(12,['内环加厚后，全区峰值降低，外缘峰值上升','加厚方案，内环厚 120 mm','全区保存帧峰值 338.463 MPa','同在 126\u00a0s，控制积分点不变。混凝土侧合弯矩为 89.453\u00a0MN·m，外缘峰值为 172.420\u00a0MPa。',None,'全区峰值降 6.18%，外缘峰值升 5.89%。','加厚方案法兰总等效应力，126 s，图例单位为 Pa'],
      '两构造分别由自身预压、自重平衡状态进入分析。两幅原生图色标上限相同。内环加厚改变了局部需求。相邻截面的合弯矩未同步减小，不能把法兰局部应力降低解释为整个结合部减载。',
      '第五章。viewerR/R120_C11.png、plates_C11.json、rated/results/change_pct.csv、transfer.csv。')
    rows=[['荷载','100 mm','120 mm','降幅']]
    ratio=[['荷载','100 mm','120 mm','外缘增幅']]
    for case,label in zip(targets,labels):
        rows.append([label]+['%.3f'%float(v[mm,case]['plate_MPa'])for mm in ['100','120']]+['%.2f%%'%(-float(a[case]['plate_MPa']))])
        ratio.append([label]+['%.4f'%float(v[mm,case]['plate_ratio'])for mm in ['100','120']]+['%.2f%%'%float(a[case]['outer_MPa'])])
    replace(13,['三类荷载下，全法兰保存帧峰值均降低','每种作用对齐 250 个时刻','两构造分别搜索全区峰值','额定单风与组合的全区峰值分别在 57 s 和 126 s 出现。单震峰值在起震后 97 s 出现。',None,'加厚方案另有独立单风步核对反算值。','全法兰等效应力峰值，单位为 MPa']+flatten(rows),
      '表中额定单风由两级组合逐分量反算，原构造没有同输入的独立单风步。加厚方案另用独立单风步核验，250帧全区峰值最大绝对差为3.31×10⁻⁶ MPa。单震为独立EQ07，组合为同一风场与同一地震动。地震按BF8首阶7度罕遇目标定幅。每种工况和每个厚度均在本身峰值位置与时刻读数。额定组合峰值高于两个单项。',
      '第五章。rated/results/peaks.csv、change_pct.csv 及 height13/data/independent.json。')
    table_page(14,13,['按板厚选取名义强度后，三类峰值应力比均略升','名义屈服强度由 315 MPa','降至 295 MPa','加厚使组合峰值应力比从 1.1453 升至 1.1473。全区应力降幅为 6.18%，低于抵消强度变化所需的 6.35%。',None,'三类作用下，外缘应力峰值都升高。','中间两列为全区峰值应力比，末列为外缘应力峰值增幅'],ratio,
      '将两种厚度的峰值分别除以相应名义屈服强度。抵消强度分档变化所需的应力降幅为1−295/315。比较的是每个工况在相同时窗内的全区峰值。名义比超过1是复核信号，不能据此确定实际动力屈服。',
      '第五章。GB/T 1591—2018表7，rated/results/peaks.csv、change_pct.csv。')
    edit(names(15)[0],{0:'整体响应和结合部局部需求应分别评价',1:'额定风与 7 度罕遇目标组合下',2:'八环中 112\u00a0m 交界环加速度最大',3:'加厚降低三类荷载下的全法兰峰值。外缘峰值和按板厚折算的名义应力比均升高。'})
    edit(names(15)[1],{1:'同一地震动下，参考点位移和绝对加速度分别由9.344和24 m/s样本控制。额定风罕遇目标组合中，八环中交界环平均加速度峰值最高。法兰加厚后局部需求改变。局部模型的预压损伤与后续选帧增量应分开，不能直接认定发生了地震破坏。',3:'第五、六章。rated/results/height.csv、change_pct.csv，局部模型J03与J05。'})
corrected()
assert len(slides)==21
for i in range(1,22):
    for part in names(i)[:2]:
        content=''.join(node.text or '' for node in xml(part).findall('.//{*}t'))
        assert all(token not in content for token in ['风震','R52-12','R52-09','343.466','320.318','303 对','5.67%','0.417%','1.9757','1.9510','1.0775','1.5343'])
write(main,pr);write(rel,rels);write(typ,types)
app=xml('docProps/app.xml')
for t in ['Slides','Notes']:app.find('.//{*}'+t).text=str(len(slides))
write('docProps/app.xml',app)
with ZipFile(out/'Advisor.pptx','w',ZIP_DEFLATED) as z:
    for path,content in data.items():z.writestr(path,content)
print('slides',len(slides))
