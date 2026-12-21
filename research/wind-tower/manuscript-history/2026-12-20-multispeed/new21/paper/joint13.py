"""V13, Chapter 5 only. Apply after sources13.revise(m). All calculations here
read exported integration-point records and never invoke the finite-element solver.
The EQ04 thickness series and direct 20 s trial are retained for mechanism checks.
The old W100/W/C100/C values are not used for wind / earthquake comparisons.
"""
from pathlib import Path as P
import csv
import json
from math import sqrt

here = P(__file__).resolve().parent
new = here.parent
rated = new/'rated/results'

def read(p):
    with p.open(encoding='utf-8-sig',newline='') as fp:
        return list(csv.DictReader(fp))

def revise(m):
    blocks=m['chapters'][5]['blocks']
    B={b['id']:b for b in blocks}
    assert 'v13-joint-limit' in B
    titles=[b['text'] for b in blocks if b['kind'] in ('h1','h2','h3')]
    def put(key,t):
        b=B[key]
        b['text']=t
        if 'figure_caption_match' in b:
            b['figure_caption_match']=t
    def rows(key,rr):
        assert len({len(r) for r in rr})==1
        B[key]['rows']=rr
    def fig(key,path,caption,source):
        assert (new/path).is_file()
        b=B[key]
        b.pop('online_only',None)
        b['figure_asset']=path
        b['evidence_scope']={'source_files':source,'type':'Abaqus Viewer' if path.startswith('viewerR') else 'integration point data plot'}
        put(key,caption)
    def graph(key,stem,caption,source):
        fig(key,'paper/fig/j13_'+stem+'.png',caption,['paper/jointfig13.py',*source])
    def one(records,**match):
        out,=[r for r in records if all(r[k]==v for k,v in match.items())]
        return out
    def fmt(r,k,d=3):
        return f'{float(r[k]):.{d}f}'
    def argmax(records,k):
        return max(records,key=lambda r:float(r[k]))
    def site(r):
        return r['element']+'/IP'+r['ip']
    def num(r,key):
        return float(r[key])

    clean=['W09','E07','C09']
    chamber=['W11','E07','C11']
    action=['单风','单震','组合']
    sources=['resultsA/100_'+c+'_fields.csv' for c in clean]
    fields=read(here/'fig/j13_fields.csv')
    d={key:read(new/f)[0 if key=='E07' else 30:] for key,f in zip(clean,sources)}
    for j in range(250):
        w,e,c=(d[k][j] for k in clean)
        assert abs(float(w['t_s'])-float(e['t_s'])-30)<1.e-4
        assert abs(float(c['t_s'])-float(w['t_s']))<1.e-5
        p,q,s=[num(r,'disturbance_vm_MPa') for r in (w,e,c)]
        assert abs(p-q)-1.e-5<=s<=p+q+1.e-5
    control=[one(fields,case=key,mm='100') for key in clean]
    for k,v in zip(clean,control):
        r=argmax(d[k],'plate_MPa')
        assert abs(num(r,'plate_MPa')-num(v,'total_vm'))<1.e-6 and site(v)==r['plate_site']

    # Sections 5.1-5.2. The primary comparison uses the three independent W09/E07/C09 steps.
    put('s3-transition-link',
        '第4.6.9节表明，钢混交界处的运动受上部风荷载和塔身惯性作用共同影响。'
        '截面合弯矩反映整个截面的传力需求，局部应力还取决于预压、壁板连接和集中力的传递位置。'
        '以下先在相同结构上比较三类荷载，再考察内环加厚引起的应力重分布。')
    put('pairwind-link-local',
        '降阶模型给出的塔顶运动及筋束拉应力增量不足以确定法兰的控制位置。'
        '选取表4-17中组合位移较大的9.344 m/s正常湍流样本，分别研究单风（W09）、单震（E07）和风与地震荷载组合（C09）。'
        '单震与组合均采用第3.6.5节按7度罕遇研究情景定幅的EQ07双水平地震动。'
        '三个模态动力步分别从原构造的预压及重力平衡态出发，动力步均未再次施加竖向重力。')
    put('adv31-ch5-21a',
        '以起震为时间原点，记相对时间为τ。单震取0～248.995 s，单风和组合取30～278.995 s。'
        '单风中τ仅用于与组合对时。取τ为0～248 s的整秒场及末帧，每组共250个时刻。'
        '以下区分动力扰动张量的等效应力与计入初态的总等效应力。各区域在每一保存时刻独立搜索全部积分点，峰值为这些时刻的最大值。')
    put('adv31-ch5-cap','表5-1　9.344 m/s代表工况下原构造法兰及钢塔底节的应力峰值')
    rr=[['区域及评价量','单风W09','单震E07','组合C09']]
    for field,label in [('disturbance_vm_MPa','法兰扰动等效应力'),('plate_MPa','法兰总等效应力'),('s01_vm_MPa','钢塔底节总等效应力')]:
        peaks=[argmax(d[k],field) for k in clean]
        rr.append([label+' / MPa',*[fmt(v,field) for v in peaks]])
        rr.append(['相应时刻τ / s',*[f"{num(v,'t_s')-(0 if k=='E07' else 30):g}" for k,v in zip(clean,peaks)]])
    rows('adv31-ch5-tab',rr)
    put('adv31-ch5-22a',
        '表5-1和图5-1中，F、S分别表示过渡法兰和钢塔底节。组合工况下，法兰扰动等效应力在起震后95 s达到154.610 MPa，'
        '计入平衡态后，法兰总等效应力在起震后96 s达到364.089 MPa。钢塔底节的总等效应力则在起震后101 s达到150.607 MPa。'
        '若按钢塔底节的峰值时刻抽取法兰应力，所得值为362.016 MPa，低于法兰自身的峰值。')
    graph('reuse17-flange-fig1','pair','图5-1　原构造法兰与钢塔底节各保存帧的最大总等效应力',sources)
    graph('reuse17-flange-fig2','radius','图5-2　三类荷载下法兰总等效应力最大积分点的半径',sources)
    counts=[sum(1.70<=num(item,'plate_r_m')<=1.80 for item in d[key]) for key in clean]
    assert counts==[246,21,247]
    put('reuse17-flange-mechanism',
        '图5-1的空心圆标出各组峰值。图5-2以阴影标出半径1.70～1.80 m的锚固带，虚线表示混凝土顶节名义承压内缘。'
        '单风、单震及组合工况中，最大值位于锚固带内的保存帧分别有246、21和247帧。'
        '单震工况仅在部分时刻由锚固带控制，但其全程峰值仍在该带内出现。帧数取决于输出间隔，不能解释为事件概率。')
    put('adv31-ch5-23a',
        '取组合工况法兰总等效应力达到峰值的风时程126 s，与单风126 s和单震96 s对齐。'
        '三个工况中，单风、单震及组合的法兰总等效应力场最大值分别为343.537、335.814和364.089 MPa。'
        '仅取动力扰动时，相应数值为100.093、80.557和151.610 MPa。'
        '图5-3给出起震后78～122 s的扰动场最大值及式（5-5）确定的上下界，空心圆对应起震后96 s。')
    graph('reuse17-flange-fig3','bound','图5-3　同相位法兰扰动等效应力场最大值及其上下界',sources)

    # Section 5.3. Use the measured location and the same physical point for each tensor.
    put('total17-existing-result',
        '表5-2给出原构造法兰材料及几何参数。静力平衡阶段采用理想弹塑性钢材，'
        '模态动力分析在平衡态附近线性化，按式（5-3）重建张量。另对20 s直接非线性动力试算读取实际存储的总应力及塑性变量。'
        '两类分析的材料状态更新方式不同。')
    put('s2-stress-bound-result',
        '第5.2.3节所列起震后96 s的动力扰动场，按式（5-5）计算的界限为19.536～180.650 MPa，组合值151.610 MPa处于两者之间。'
        '其余249个时刻的场最大值也满足该式。该检验不能给出场最大值的位置，亦不能代替同一积分点的六分量叠加。')
    put('adv31-ch5-32a',
        '按照原构造各工况的全法兰总等效应力峰值，提取相应单元及积分点在未变形构形下的坐标。'
        '以塔轴为中心，从正X轴转向正Z轴为方位角正向。表5-3中的时刻为各动力步自身的时间。')
    put('total17-positions-cap','表5-3　三类荷载下原构造法兰总等效应力峰值的位置')
    rows('total17-positions', [['工况','时刻 / s','单元 / IP','X / m','Z / m','半径 / m','方位角 / (°)'],
          *[[k,v['location'],site(v),fmt(v,'x_m',4),fmt(v,'z_m',4),fmt(v,'r_m',4),fmt(v,'azimuth_deg',2)] for k,v in zip(clean,control)]])
    put('total17-spatial-result',
        '三个控制点均靠近法兰上表面，半径约1.728 m。由单风变为组合时，控制点由4992号单元第8积分点转至4974号单元第8积分点，'
        '方位角改变30°。两个区域的半径接近，但对应不同的周向位置和不同时刻。')
    put('total17-hotspot-distinction',
        '在组合工况下，半径不小于2.35 m的法兰外缘区域于风时程131 s达到171.882 MPa，控制点位于6564号单元第8积分点。'
        '该时刻与钢塔底节总等效应力峰值时刻一致，比法兰全区峰值晚5 s。')
    put('total17-mechanism',
        '为区分锚固处的集中传力、承压带附近的板弯曲和钢塔壁附近的局部传力，'
        '下文分别在锚固带、承压带及外缘选取贯穿板厚的路径。')
    put('sec17-location',
        '依据C3D8I单元的节点连接关系和高斯积分点编号[75]，沿板厚追踪同一平面位置。'
        '其中，4974与6564号单元分别对应C09全区与外缘的总等效应力峰值。6082号单元取自第5.4.3节的EQ04历史对照，作为承压带观察位置。')
    put('sec17-table-cap','表5-4　原构造法兰代表路径的积分点与单元列')
    paths=[('锚固带','4974'),('承压带','6082'),('外缘','6564')]
    columns=[['区域','半径 / m','方位角 / (°)','层内积分点','单元列（自下而上）']]
    quantities=[['上层单元','径向膜应力','径向弯曲分量','竖向平均应力','径向剪应力均值']]
    for domain,key in paths:
        nodes=[x for x in fields if x['case']=='Gravity' and x['location']==key]
        assert len(nodes)==6 and [float(v['y_m'])for v in nodes]==sorted(float(v['y_m'])for v in nodes)
        columns.append([domain,fmt(nodes[-1],'r_m',4),fmt(nodes[-1],'azimuth_deg',2),
                        nodes[0]['ip']+'、'+nodes[1]['ip'],'—'.join(z['element'] for z in nodes[::2])])
        # Three equal layers, two Gauss points per layer. b+ = 6 integral(sigma*zeta)/t^2.
        zeta=[(i+(1+j/sqrt(3.))/2)/3.-.5 for i in range(3)for j in (-1,1)]
        assert max(abs((num(a,'y_m')-112.05)/.1-x)for a,x in zip(nodes,zeta))<.0001
        def avg(k):
            return sum(num(v,k) for v in nodes)/6.
        bend=sum(num(v,'radial_MPa')*x for x,v in zip(zeta,nodes))
        quantities.append([key,*[f'{v:.2f}'.replace('-','−') for v in (avg('radial_MPa'),bend,avg('axial_MPa'),avg('radial_shear_MPa'))]])
    rows('sec17-table',columns)
    put('sec17-paths',
        '表5-4所列三条路径各穿过三层等厚单元，每层取两个高斯点。'
        '将六个应力分量由全局坐标转至径向、环向和竖向基底，分别比较厚度方向的分布。'
        '同一路径内各点的平面位置相同，各路径之间的方位角不同，不能将其差值解释为同一径向截面内的梯度。')
    put('sec17-implementation',
        '采用各层两点高斯求积计算膜分量和弯曲分量。按式（5-7）同时保留偏离线性分布的剩余项。'
        '弯曲分量给出单位宽度内力矩对应的表面线性应力，与积分点处实际存储的应力分别评价。')
    put('ret17-case-definition',
        '对表5-3所列的每一控制点，分别由平衡态张量、动力扰动张量和两者之和计算等效应力。'
        '同时提取总应力张量中的竖向正应力及水平截面上的剪应力合量。剪应力合量为S12和S23两分量平方和的平方根。')
    put('ret17-case-cap','表5-5　原构造法兰全区峰值处的同点应力对照（MPa）')
    rows('ret17-case-table',[['工况','单元 / IP','初态等效','扰动等效','总等效','竖向正应力','剪应力合量'],
          *[[k,site(v),*[fmt(v,u).replace('-','−') for u in ('gravity_vm','delta_vm','total_vm','axial_MPa','vertical_shear_resultant_MPa')]] for k,v in zip(clean,control)]])
    put('ret17-global-result',
        '组合工况下，4974号单元第8积分点的初态等效应力为304.705 MPa，扰动等效应力为63.242 MPa。'
        '按同点张量重建，总等效应力为364.089 MPa。该点的扰动等效应力明显低于同帧全法兰扰动场最大值151.610 MPa，'
        '表明初态应力的空间分布影响局部控制位置。')
    put('ret17-section-cap','表5-6　预压及重力平衡末态三条路径的板厚应力分量（MPa）')
    rows('ret17-section-table',quantities)
    put('ret17-section-result',
        '表5-6中，6082号单元所在承压带路径的径向膜应力为37.43 MPa，上表面线性弯曲分量为312.80 MPa。'
        '该路径最下方与最上方高斯点的径向正应力分别为−225.93和305.87 MPa，沿板厚变号。'
        '在4974号单元所在锚固带路径上，竖向平均压应力的绝对值达107.39 MPa，径向正应力沿厚度多次变号。'
        '两处在施加风与地震荷载前已形成不同的受力状态。')
    graph('ret17-profile-fig','paths','图5-4　原构造重力平衡末态三条代表路径的应力分布',['paper/fig/j13_fields.csv'])
    put('ret17-linear-meaning',
        '图5-4以路径的上层单元编号标识位置，横轴依次绘出径向正应力、竖向正应力与径向竖向剪应力，三个子图各用独立刻度。'
        '6564号单元所在外缘路径的径向弯曲分量为52.07 MPa，低于承压带的相应分量。'
        '不同位置的初始弯曲和压剪作用使法兰各区对后续荷载具有不同的应力储备。')
    put('ret17-plastic-cap','表5-7　20 s直接非线性动力试算选定单元的等效塑性应变变化')
    put('ret17-plastic-result',
        '表5-7和图5-5另列20 s直接非线性动力试算。在3 481个输出帧中，有11帧保存应力。对四个已选单元各取首末帧等效塑性应变（PEEQ）增量最大的积分点。'
        '其中6734号单元第7积分点由0.000550增至0.028309，增量为0.027759。'
        '该结果仅反映本次试算中所选32个积分点的材料状态，不用于推定模态动力步中的塑性累积。')
    put('ret17-plastic-fig','图5-5　20 s直接非线性动力试算中四个选定积分点的等效塑性应变')

    # Isolate the old EQ04 series. It contributes no wind data to the three-action test.
    put('ir17-para-1',
        '在9.344 m/s与EQ07作用下，三类工况的总等效应力峰值均落在锚固带。'
        '表5-6又显示，初态下承压带路径已有较大的径向弯曲分量。因此将锚固带和邻近承压带共同纳入内环调整范围，并考察外缘的受力变化。')
    put('ir17-para-2',
        '原构造的36束预应力筋通过108条位移方程连接于法兰，锚固半径1.750 m与混凝土顶节名义内半径1.985 m相差235 mm。'
        '内伸法兰将集中力传至承压带，钢塔壁则在外缘向下传力。表5-8给出各区域的控制位置及观察位置。')
    rows('ir17-table-4',[['位置','参考半径 / m','几何与受力特征'],
        ['预应力筋上端','1.750','每束利用四个节点传力'],
        ['混凝土顶截面内缘','1.985','至锚固线的径向距离为235 mm'],
        ['C09全区峰值点','1.728','4974号单元第8积分点，位于锚固带'],
        ['承压带观察点','2.121','6082号单元第6积分点，径向弯曲明显'],
        ['C09外缘峰值点','2.414','6564号单元第8积分点，靠近钢塔底壁']])
    put('ir17-para-13',
        '采用已有EQ04厚度系列比较100、120和140 mm三种内环，目的在于考察承压带原控制路径受弯及控制位置变化。'
        '原构造在该历史算例28 s时，6082号单元所在路径的径向膜应力为38.09 MPa，上表面线性弯曲分量为318.21 MPa。'
        '其中312.80 MPa来自初态，5.41 MPa来自动力扰动。该比较与第5.4.5节EQ07三类工况分别评价。')
    put('ir17-para-14',
        '三种构造采用相同的弹性混凝土和小变形假定，施加相同的双水平EQ04输入。筋束初应力均为1 280 MPa，'
        '各自完成预应力及重力平衡后，36束筋的张力之和依次为48.901、49.008和49.055 MN。'
        '在平衡态提取前30阶振型，以0.005 s步长计算79.995 s。按式（5-3）和式（5-4）重建总等效应力。每200个增量保存一次场输出，含首末帧共81帧。')
    put('ir17-caption-15','表5-10　EQ04厚度对照中28 s时原控制路径及观察点应力（MPa）')
    put('ir17-fig7','图5-7　EQ04厚度对照中28 s时原控制路径的径向应力')
    put('ir17-caption-18','表5-11　EQ04厚度对照的法兰峰值及28 s时相邻构件应力')
    put('ir17-fig8','图5-8　EQ04厚度对照中各保存帧的法兰最大总等效应力')
    put('ir17-peak-result',
        '在该EQ04厚度系列中，IR120和IR140的法兰峰值分别降低7.72%和7.64%。'
        '按各自的屈服参数归一化，三种构造的峰值应力比分别为1.0110、0.9962、0.9971。'
        '结果仅用于该系列的方案筛选，不能推及其他地震记录。')
    put('ir17-para-21',B['ir17-para-21']['text'].replace('与纯震记录','与EQ04记录'))
    put('ir17-para-24',B['ir17-para-24']['text'].replace('单风直接积分试算','直接非线性动力试算').replace('判断风荷载下','判断动力加载下'))
    put('ir17-para-25',B['ir17-para-25']['text'].replace('纯震全法兰峰值','EQ04算例的全法兰峰值'))

    rated_peaks=read(rated/'peaks.csv')
    peak={(v['mm'],v['case']):v for v in rated_peaks}
    def compare(ca):
        return peak['100',ca],peak['120',ca]
    def percent(a,b,field):
        return 100.*(num(b,field)/num(a,field)-1.)
    put('native18-4',
        '采用11.4 m/s正常湍流和7度罕遇研究情景下的EQ07输入。原构造与IR120分别以自身预压及重力平衡态为基准。'
        '单震E07和组合C11采用独立模态动力步。额定单风W11由两组风荷载完全相同、地震幅值不同的组合步分离。'
        '设多遇与罕遇输入的幅值比为k，约为0.154836，则以多遇组合扰动减去罕遇组合扰动的k倍，再除以1−k。'
        '计算对同点同刻的有符号应力分量逐一进行，最后仅加一次初态应力。该单风结果属于线性重建。')
    put('native18-5',
        '历史额定风算例W100、W和相应的EQ04组合算例C100、C在重力平衡后，动力扰动步还施加了沿负Y方向的9.81 m/s²重力增量。'
        '该项改变各点的应力历程，不能从等效应力峰值中扣除常数。下文不采用这四组结果评价单风与风、地震组合作用。'
        '图5-9和图5-10给出C11在风时程126 s的法兰总等效应力，采用同一色标和观察方向。云图为节点外推及平均显示，峰值按积分点计算。')
    records=json.loads((new/'viewerR/plates_C11.json').read_bytes())
    for key,mm,title in [('native18-6','100','图5-9　原构造'),('r52-anchor','120','图5-10　IR120')]:
        item=one(records,file=f'R{mm}_C11.png')
        assert item['site']=='4974/IP8' and item['t_s']==126
        assert abs(item['max_IP_MPa']-num(peak[mm,'C11'],'plate_MPa'))<1.e-4
        fig(key,'viewerR/'+item['file'],title+'在额定风与EQ07罕遇情景组合126 s时的法兰总等效应力（Pa）',['viewerR/plates_C11.json'])
    blocks.remove(B['r52-anchor'])
    blocks.insert(blocks.index(B['native18-6'])+1,B['r52-anchor'])
    put('r52-norm',
        '三类作用均取相同的250个相对时刻。单风与组合对应风时程30～278.995 s，单震对应0～248.995 s。'
        '外缘指半径不小于2.35 m的区域。全区和外缘分别取峰值，两者不要求同刻。'
        '以全区峰值除以毛坯对应的名义屈服强度得到峰值应力比，原构造和IR120的分母分别为315和295 MPa。')
    put('r52-norm-cap','表5-13　额定风与EQ07三类作用下原构造及IR120的法兰峰值和名义应力比')
    data=[['工况','原全区\nMPa','IR120全区\nMPa','原外缘\nMPa','IR120外缘\nMPa','原构造\n应力比','IR120\n应力比']]
    for name,ca in zip(action,chamber):
        data.append([name,*[fmt(p,k,4 if k=='plate_ratio' else 3)for k in ('plate_MPa','outer_MPa','plate_ratio')for p in compare(ca)]])
    rows('r52-norm-tab',data)
    put('r52-risk',
        '单风、单震及组合工况的全区峰值分别降低6.20%、6.31%和6.18%，外缘峰值分别增加6.16%、9.19%和5.89%。'
        '原构造和IR120的单风峰值均位于风时程57 s的4992号单元第8积分点，单震峰值均位于地震记录97 s的4938号单元第8积分点，'
        '组合峰值均位于风时程126 s的4974号单元第8积分点。'
        '改变荷载时控制位置沿锚固带转移，同一荷载下加厚前后的控制单元及积分点编号保持一致。')
    put('r52-anchor-p',
        '对C11峰值时刻的4974号单元第8积分点，原构造与IR120的初态等效应力分别为304.705和285.424 MPa，'
        '扰动等效应力为59.790和58.174 MPa。重建总应力后，剪应力合量由98.65降至97.37 MPa，'
        '竖向正应力由−157.71变为−158.89 MPa。等效应力减小的同时，竖向压应力绝对值略有增大。'
        '两者按对应单元和积分点编号比较，厚度改变后积分点的实际高程不同。')
    put('native18-7',
        '图5-11按与表5-13相同的时间坐标绘出法兰全区（F）和外缘（O）的逐帧峰值，空心圆标识各条曲线的最大值。'
        '单风、单震及组合分别有250对保存帧。各对帧中，IR120全区最大等效应力均低于原构造，外缘最大等效应力均高于原构造。')
    graph('r53-flange-history','history','图5-11　额定风、EQ07及二者组合下法兰全区与外缘的逐帧峰值',['rated/results/frames.csv'])
    frame=read(rated/'frames.csv')
    lower=[]
    for ca in chamber:
        a,b=([r for r in frame if r['mm']==mm and r['case']==ca]for mm in ('100','120'))
        assert len(a)==len(b)==250
        assert all(abs(num(v,'phase_s')-num(w,'phase_s'))<1.e-4 and num(v,'plate_MPa')>num(w,'plate_MPa') and
                   num(v,'outer_MPa')<num(w,'outer_MPa') for v,w in zip(a,b))
        lower.append(sum(num(v,'plate_MPa')/315>num(w,'plate_MPa')/295 for v,w in zip(a,b)))
    assert lower==[18,231,46]
    put('r53-flange-history-analysis',
        '内环加厚使单位宽度弹性弯曲刚度提高72.8%，毛坯名义屈服强度却由315降至295 MPa。'
        '要使名义应力比降低，等效应力的降幅须大于1−295/315，即约6.35%。'
        '表5-13三组全区峰值的降幅均低于这一界限，故峰值应力比均略有升高。'
        '逐帧比较时，单风、单震和组合下应力比降低的分别为18、231和46对。'
        '单震多数时刻的应力比有所下降，其峰值却由1.0742升至1.0746。逐帧变化与峰值变化反映不同的受力特征。'
        '该比值未计入设计强度和分项系数，不能用于判定极限承载力。')
    put('joint10-phase',
        '进一步在C11全区峰值时刻，按第5.1.2节对法兰两侧截面取同一矩心积分。'
        '在风时程126 s，原构造和IR120的混凝土侧合弯矩分别为89.046和89.453 MN·m，钢侧为88.538和88.944 MN·m。'
        '两侧增幅均约0.46%，同时全法兰最大等效应力由360.774降至338.463 MPa。')
    put('joint10-demand',
        '在原构造的同一时刻，额定单风下混凝土侧合弯矩为55.210 MN·m，法兰最大等效应力为340.368 MPa。'
        '加入对应地震动后，合弯矩增加61.29%，法兰最大等效应力增加6.00%。'
        '截面合弯矩由各项内力的有符号分量合成，法兰最大等效应力还受初态应力和局部传力影响，二者增幅差别明显。')
    put('joint10-limit',
        '由此可见，局部加厚主要改变板内应力分配，对相邻截面合弯矩的影响较小。'
        '外缘应力随之升高，不能用内区降幅估算法兰各区域的改善程度。下节比较该现象在不同风速及地震输入下的变化。')

    # Same EQ07 input, five speeds. Only the two rated levels and four rare
    # combinations are counted as direct combination steps for each geometry.
    put('j21-sampling',
        '表5-14汇总五档正常湍流下两种构造的结果。单震及各档组合均采用EQ07的7度罕遇研究情景，'
        '按表5-13的250个时刻，在6 912个法兰单元共55 296个积分点上重建总等效应力。'
        '11.4 m/s单风按第5.4.5节分离，其余各档单风均取独立计算步。每一降幅或增幅均按两构造各自的峰值计算。')
    fives=read(rated/'five_speed.csv')
    orig=B['j21-plate']['rows']
    arr=orig[:2]
    for key in ('W','C'):
        for num2 in ('09','11','15','19','24'):
            case=key+num2
            a,b=(one(fives,case=case,mm=mm)for mm in ('100','120'))
            arr.append(['单风' if key=='W'else '组合',fmt(a,'speed_mps'),fmt(a,'plate_MPa'),fmt(b,'plate_MPa'),
                        f"{-percent(a,b,'plate_MPa'):.2f}",f"{percent(a,b,'outer_MPa'):.2f}",fmt(a,'plate_ratio',4),fmt(b,'plate_ratio',4)])
    assert [row for row in arr if row[1]!='11.400']==orig
    rows('j21-plate',arr)
    put('j21-offset',
        '五档中，单风下原构造的全区峰值在11.4 m/s时最高，组合下则在9.344 m/s时最高。'
        '组合工况下IR120的全区峰值均降低，而外缘峰值及名义应力比均增加。'
        '额定风组合下的全区峰值为360.774 MPa，较同窗额定单风峰值高2.33%。'
        '该增幅比较各自的峰值，区别于第5.4.5节风时程126 s的同刻增幅。\n'+B['j21-offset']['text'])
    intensity=read(rated/'100_intensity11.csv')
    scenarios=['I6D','I7D','I8D','I7F','I7R']
    ivals=[]
    for scen in scenarios:
        series=[v for v in intensity if v['scenario']==scen]
        assert len(series)==250
        assert all(v['source']==('actual_combination'if scen in ('I7F','I7R')else 'linear_reconstruction') for v in series)
        ivals.append(argmax(series,'plate_MPa'))
    levels=B['j21-levels']['rows']
    assert len(levels)==6 and len(levels[0])==7
    levels[0].insert(4,'11.400 m/s组合 / MPa')
    for row,v in zip(levels[1:],ivals):
        row.insert(4,fmt(v,'plate_MPa'))
    put('j21-sensitivity',
        '固定EQ07波形和起震时刻，以各情景调幅系数与7度罕遇调幅系数之比缩放单震扰动张量，'
        '再与风致扰动及初始应力逐点逐时叠加。表5-15中，7度罕遇一行取独立计算步，11.4 m/s与7度多遇的组合亦取独立计算步。'
        '其余单震和组合值为线性分量重建结果。额定风两级组合的重建与独立计算步逐帧对照，全区最大等效应力之差的绝对值均小于0.00001 MPa。'
        '该检验针对线性分量的叠加，不能验证材料进入塑性后的响应。')
    put('j21-phase',B['j21-phase']['text']+
        '\n额定风下，7度多遇与设防时原构造全区峰值分别约352.559和352.558 MPa，两者之差小于0.001 MPa，'
        '均由风时程57 s的4992号单元第8积分点控制。罕遇时峰值增至360.774 MPa，控制点转为126 s的4974号单元第8积分点。'
        '固定设防水准，6、7、8度的相应值为352.559、352.558和357.491 MPa。前两档差别极小，不足以据此给出烈度排序。')
    put('reset-risks',
        '钢塔底壁、混凝土承压内缘和筋束上端对应不同的传力位置。钢塔底壁将剪力、轴力和弯矩传至法兰外缘。'
        '锚固线与承压内缘间的235 mm径向距离使内伸板受弯。EQ04厚度系列中，内环加厚使原承压带控制点的需求下降，'
        '峰值位置转至锚固带。EQ07的额定三类对照中，原构造与IR120均由锚固带控制，未出现同样的位置迁移。')
    put('r52-material',
        '按GB/T 1591—2018[76]表7脚注c，热轧Q420、Q460所列强度限于型钢与棒材。钢板候选选用表9规定的正火或正火轧制Q420N，另列热轧Q390作为对照。'
        '将表5-13中额定风与EQ07罕遇情景的组合峰值作为固定需求，只替换比较用的名义强度。'
        '表5-16的比值属于材料参数对照，未改变原动力计算中的刚度、初态或屈服面。')
    put('r52-material-cap','表5-16　额定风与EQ07罕遇情景下固定应力需求的材料分档对照')
    mat=[['几何方案','毛坯厚度\nmm','需求\nMPa','Q390强度\nMPa','Q390\n应力比','Q420N强度\nMPa','Q420N\n应力比']]
    for name,stock,mm,fy1,fy2 in [('原构造','100','100',340,360),('原构造','＞100且≤150','100',320,340),('IR120','120','120',320,340)]:
        p=num(peak[mm,'C11'],'plate_MPa')
        mat.append([name,stock,f'{p:.3f}',str(fy1),f'{p/fy1:.4f}',str(fy2),f'{p/fy2:.4f}'])
    rows('r52-material-tab',mat)
    put('r52-stock',
        '按原构造100 mm毛坯的360 MPa名义强度计算，Q420N应力比为1.0021。若由大于100 mm且不超过150 mm的毛坯加工，'
        '按340 MPa计算则为1.0611。IR120的相应比值为0.9955，接近1。'
        '该比较采用原钢级的应力场，不能据此判定换材后有足够承载余量或消除预压阶段形成的塑性。')
    put('r52-qinterpret',B['r52-qinterpret']['text'].replace('在IR120原钢级组合控制位置4992号单元第8积分点','在表5-13额定单风的控制位置4992号单元第8积分点'))
    put('adv31-ch5-5a',
        '原构造在预压和自重作用下已形成承压带的径向弯曲及锚固带的局部压剪需求。'
        '9.344 m/s与EQ07组合时，法兰扰动等效应力、法兰总等效应力和钢塔底节总等效应力分别在起震后95、96和101 s达到峰值。'
        '法兰总应力须在同一积分点按张量重建。仅以相邻截面的弯矩峰值选取控制时刻可能低估局部需求。\n'
        '额定风、EQ07单震及组合下，内环由100加厚至120 mm后，法兰全区保存帧峰值分别降低6.20%、6.31%和6.18%，'
        '外缘峰值分别增加6.16%、9.19%和5.89%。三类全区峰值均位于锚固带。'
        '计入板厚分档后，组合峰值应力比由1.1453升至1.1473。五档正常湍流与EQ07的组合中，全区峰值降幅为6.18%～6.21%，'
        '外缘峰值增幅为5.34%～6.31%，名义峰值应力比均未降低。内环加厚可减小局部等效应力，尚不能认定全区承载能力提高。\n'
        '直接非线性动力试算的选定外缘材料点出现塑性增长。两节混凝土局部模型在施加地震选帧位移前已有拉伸损伤，且受端面约束和网格影响。'
        'Q420N方案在预压末态仍存在锚固带塑性。上述状态与线性模态动力计算中的应力需求分别评价，不能据此确定地震破坏过程。')

    assert titles==[b['text'] for b in blocks if b['kind'] in ('h1','h2','h3')]
    for kind,prefix,count in [('figure','图',16),('caption','表',18)]:
        assert [b['text'].split('　')[0] for b in blocks if b['kind']==kind]==[f'{prefix}5-{i}'for i in range(1,count+1)]
    visible=''.join(b.get('text','')+str(b.get('rows',''))for b in blocks)
    for old in ('343.466','320.318','342.044','318.613','303对','0.417%','6.74%','6.85%','风震','四档正常湍流'):
        assert old not in visible,old
    return m
