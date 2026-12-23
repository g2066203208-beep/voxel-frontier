"""Evidence-based revisions for V13. Import revise and pass it the in-memory V12 manuscript."""
import csv, hashlib, json
from pathlib import Path


def _modal_values(base):
    """Read only the archived full-machine modal outputs. Heights are measured from the base."""
    summary = json.loads((base / 'v08/modes/MAC4.json').read_bytes())
    files = ('modes/mode_points.csv', 'v08/modes/R4_obs.csv')
    def phi(h):
        # He [9], equation (3.24). The normalized coordinate h = y / 158.
        return 0.17888*h**2 + 3.08299*h**3 - 4.57971*h**4 + 3.31473*h**5 - 0.99689*h**6
    reference = phi(112/158)/phi(1.)
    result = {}
    for model, file, ordinate, prefix in zip(('R57', 'R4'), files, ('y_m', 'y'), ('U', 'u')):
        p = base / file
        assert hashlib.sha256(p.read_bytes()).hexdigest() == summary['source_sha256'][p.name]
        with p.open(encoding='utf-8-sig', newline='') as handle:
            rows = list(csv.DictReader(handle))
        values = []
        for mode, axis in (('1', 'x'), ('2', 'z')):
            nodes = [r for r in rows if r['mode'] == mode and r['point'].startswith(('CSEG_', 'SSEG_'))]
            assert len(nodes) == 35
            nodes.sort(key=lambda r: float(r[ordinate]))
            assert nodes[30]['point'] == 'CSEG_31-1' and float(nodes[30][ordinate]) == 112
            assert nodes[34]['point'] == 'SSEG_04-1' and float(nodes[34][ordinate]) == 158
            u = [float(r[prefix+axis]) for r in nodes]
            v = [phi(float(r[ordinate])/158)/phi(1.) for r in nodes]
            normalized = [x/u[-1] for x in u]
            mac = sum(x*y for x, y in zip(normalized, v))**2 / (sum(x*x for x in normalized)*sum(y*y for y in v))
            maxdiff = max(abs(x-y) for x,y in zip(normalized, v))
            values.append((normalized[30], mac, maxdiff))
        result[model] = values
    return reference, result, summary

def revise(m):
    """Update text and references in a loaded V12 manuscript. No file writes or solver calls."""
    ch = m['chapters']
    B = {block['id']: block for chapter in ch for block in chapter['blocks']}
    def after(chapter, anchor, key, text, urls=()):
        assert key not in B
        rows = ch[chapter]['blocks']
        b = dict(id=key, kind='text', style='Normal', text=text, has_math=False, has_media=False)
        if urls:
            b['source_urls'] = list(urls)
        rows.insert(rows.index(B[anchor])+1, b)
        B[key] = b

    base = Path(__file__).resolve().parents[3] / '2026-12-19-advisor-scope'
    ref, result, summary = _modal_values(base)
    (x, z), (xr, zr) = result['R57'], result['R4']
    assert abs(ref - summary['shape_112'][0]) < 1.e-12
    for k, record in enumerate((x, z)):
        assert abs(record[1] - summary['shape_MAC_col1_He_col2_Xu'][k][0]) < 1.e-10
    he, he_sim = 0.1361, 0.13718
    r57, r4 = summary['R57_Hz'], summary['R4_Hz']
    differences = [100*(f/he-1) for f in (he_sim, r57[0], r4[0])]
    assert [f"{v:.4f}" for v in r57] == [row[1] for row in B['ml18-table']['rows'][1:]]
    assert all(abs(1/f-float(row[1])) < 0.000051 for f, row in zip(r57, B['s2-mode-spect-tab']['rows'][1:]))

    # The cited free-decay simulation is a tower-only benchmark, not site identification.
    B['b0233']['text'] = (
        '在重力与预应力作用下建立静力平衡后，采用Lanczos法提取前30阶无阻尼模态。'
        '原型复现模型的一阶水平弯曲频率为0.1372 Hz，较何泽瑜[9]的Abaqus模拟值高0.79%。'
        '表2-8列出模型质量及模态参数，图2-6比较一阶频率。')
    B['b0235']['rows'][3] = ['第一阶水平弯曲频率', '文献[9]表3-4，Abaqus模拟值0.1361 Hz',
                               '0.1372 Hz', '相对偏差+0.79%']
    B['b0241']['text'] = B['b0241']['text'].replace('图2-7给出X、Z', '图2-7给出原型复现模型在X、Z')
    B['b0243']['text'] = B['b0243']['text'].replace('对应振型的MAC', '对应振型的模态置信准则（MAC）[42]')
    B['v32b-native-modal']['text'] = (
        '低预压详细整机模型R57保留柔性叶片，原构造模型R4的预压水平和接缝约束与其不同。'
        '两者均按整机特征值从小到大排列阶次。表2-9列出两模型的前四阶频率，表2-10给出R57的振型特征。'
        '模型参数见第2.5.4节。')
    B['adv31-modal-p1']['text'] = (
        '何泽瑜[9]在塔顶设置集中质量表示上部组件，由数值自由衰减响应的频谱识别塔身首弯频率。'
        '该文第25页表3-4中，8自由度、OpenFAST、Abaqus及非线性混合模型的对应值依次为0.139、0.1289、0.1361和0.1349 Hz。'
        '第36页表4-1另列线性混合模型的首弯频率0.1512 Hz。两表各列对应不同模型，均未提供与本文整机构型相同的第二至第四阶结果。')
    B['adv31-modal-cap']['text'] = '表2-9　整机前四阶频率及文献塔身首弯频率对照'
    B['adv31-modal-tab']['rows'] = [
        ['全局阶次', 'R57 / Hz', 'R4 / Hz', '文献[9]模拟值 / Hz', 'R57相对差 / %', 'R4相对差 / %'],
        *[[str(k+1), f'{fa:.4f}', f'{fb:.4f}', '0.1361' if k == 0 else '—',
           f'{differences[1]:.2f}' if k == 0 else '—', f'{differences[2]:.2f}' if k == 0 else '—']
          for k, (fa, fb) in enumerate(zip(r57, r4))]
    ]
    B['adv31-modal-p2']['text'] = (
        '表2-9以文献[9]的Abaqus塔身首弯模拟值为参照，横线表示缺少可比结果。'
        f'原型复现、R57及R4首阶频率的相对偏差依次为{differences[0]:.2f}%、{differences[1]:.2f}%和{differences[2]:.2f}%。'
        '本文频率以Hz为单位保留四位小数，以区分近频模态。相对偏差、周期和交会转速均按舍入前的数值计算，显示位数不表示实测精度。')
    B['ml18-table-cap']['text'] = '表2-10　R57前四阶振型的塔身主方向与RNA平动分布'
    B['ml18-first-pair']['text'] = (
        'R57第一阶塔筒水平位移平方和的99.82%来自X向，第二阶的99.81%来自Z向。'
        '两阶构成一对近频水平弯曲振型。何泽瑜[9]式（3.24）在两水平方向采用同一首弯形状函数。'
        '在35个塔段顶环的相同高度处，分别取各阶主方向的环平均位移与该函数比较。'
        f'第一、第二阶的MAC分别为{x[1]:.6f}和{z[1]:.6f}，按塔顶位移归一化后的沿高最大绝对差分别为{x[2]:.5f}和{z[2]:.5f}，见图2-8。'
        '该函数只提供一种首弯形状，不能据此确定另一方向的频率。')
    B['ml18-fig9']['text'] = '图2-8　R57第一对水平弯曲振型与文献[9]首弯形状函数对比'
    B['s2-measured']['text'] = (
        'Xing等[15]对另一台5.27 MW机组进行现场运行模态识别。其塔筒高154.16 m，混凝土段和钢段分别为110.40 m与43.76 m。'
        '该文第13页Overall统计组中，三组塔身弯曲频率均值依次为0.2495、0.8069和2.4153 Hz。'
        '第14至15页成对列出的六阶振型来自上部组件采用偏心质量和转动惯量的有限元模型。'
        '该机组的塔身二弯、三弯与本文叶片位移主导的整机第三、第四阶具有不同的振型特征，因而不作逐阶误差比较。')
    B['native18-0']['text'] = (
        '上述离散误差与模型简化造成的差异应分别评价。'
        '原型复现模型与文献[9]首弯频率接近，只能支持该模型在相应方向上的低阶动力特性。'
        '详细整机的首弯振型还需结合沿高位移和上部组件运动进行比较。')
    after(2, 'rev08-mac', 'v13-modal-interface',
        '进一步考察钢混交界处的平移。取第一阶X向和第二阶Z向的带符号环平均位移，分别以112 m处混凝土顶环的位移除以同阶同向158 m处塔顶环的位移。'
        '振型整体反号或缩放不改变该比值。'
        f'按文献[9]式（3.24），相对高度112/158处的归一化振幅为{ref:.4f}。'
        f'R57两向相应比值为{x[0]:.4f}、{z[0]:.4f}，R4为{xr[0]:.4f}、{zr[0]:.4f}。'
        f'以同样的35个高度对照文献首弯曲线，R4两向的MAC为{xr[1]:.6f}和{zr[1]:.6f}，归一化振幅的沿高最大绝对差为{xr[2]:.5f}和{zr[2]:.5f}。'
        '两模型交界处的平移形态均接近文献曲线。该比值无法表征法兰的局部弯曲、界面压力或承载力。')
    B['b0310']['text'] = (
        '本章建立了158 m混合塔筒有限元模型，比较初始平衡、静力柔度及模态特性。'
        '以文献[9]的塔身首弯模拟值0.1361 Hz为参照，原型复现模型、低预压详细整机R57及原构造R4的一阶频率分别高0.79%、13.18%和9.60%。'
        '两整机模型的前两阶均以塔筒水平弯曲为主，在112 m钢混交界处的归一化平移与文献首弯曲线的最大绝对差约为0.008。'
        '第三、第四阶以叶片运动为主，须结合塔身与RNA测点辨识。同构型的高阶外部对照资料仍不足。')

    # Keep the statistical returns, turbine transitions and prescribed input histories distinct.
    B['adv31-ch3-comb5']['text'] = (
        'DTU参考风力机的切入、额定和切出风速分别为4、11.4和25 m/s[10]。'
        '按表3-9的六种子统计，9.344、11.4和19.202 m/s三档中，额定风速下塔底合弯矩峰值的组均值最大，单次最大值则出现在额定以下。'
        '据此，本文分别比较额定以下、额定附近及额定以上的运行工况。'
        'GB/T 18451.1—2022及IEC 61400-1区分发电与停机状态[23,69]。'
        '采用极端湍流模型的运行样本不能替代停机状态下的极端风速工况。')
    B['j21-windadd']['text'] = (
        '为考察额定以上的变桨运行，本文在11.4与19.202 m/s之间取15 m/s，另在低于名义切出风速1 m/s处取24 m/s。'
        '两档取值均为运行状态对照，未赋予重现期。两组正常湍流沿用9.344和19.202 m/s配对样本的网格、湍流参数和随机种子20261124，'
        '各自生成风场，同一风况的风轮与塔身采用相同来流。统计区间为100.00～699.95 s，共12 000个时刻，单种子结果与表3-9分开统计。\n'
        '15和24 m/s两档的轮毂顺风向风速均值分别为15.111和24.141 m/s，叶片1桨距角均值分别为11.14°和21.85°，'
        '发电功率均值分别为10.005和10.022 MW。24 m/s的计算中，5 167个采样点的瞬时风速超过25 m/s，最低发电功率仍为7.446 MW。'
        '瞬时风速越过名义切出值不足以判定停机。')
    rated = json.loads((Path(__file__).resolve().parent.parent/'rated/input/rated.json').read_bytes())
    assert rated['channels'] == 150 and rated['samples'] == 12000 and rated['max_normalized_diff'] < 4.23e-13
    after(3, 'j21-windadd', 'v13-rated-compatibility',
        '为使额定点与上述风况的输入条件一致，选取随机种子同为20261124的11.4 m/s正常湍流样本。'
        '各档TurbSim输入仅参考风速不同，OpenFAST主输入、气动模型和控制器相同。'
        '额定风采用已有风轮六分量和塔身144条端点力时程。将各通道12 000个取值与原EQ04组合中的风荷载逐点核对，'
        '各通道最大绝对差除以该通道绝对峰值，所得比值的最大值为4.22×10⁻¹³。'
        '该检验针对传入结构模型的荷载，未对额定风原始全场风速网格重新解码。')
    B['s2-modal-spectrum']['text'] = B['s2-modal-spectrum']['text'].replace(
        '表3-22取TD=6.56 s', '表3-22采用R57的前四阶周期，取TD=6.56 s')
    B['s2-mode-spect-cap']['text'] = '表3-22　R57前四阶周期对应的平均谱加速度'
    B['s2-prob-example']['text'] = B['s2-prob-example']['text'].replace(
        '参照GB 55002', '其中5年、10年返回水平的GEV估计值为15.77和16.39 m/s，统计对象为100 m高度的逐时风速年最大值。'
        '这些概率描述考察期内的风速超越事件，不能用作地震发生时的条件风速概率或时程调幅系数。\n参照GB 55002')
    B['r52-06-load-weights']['text'] = B['r52-06-load-weights']['text'].replace(
        '第3.6.5节的六种风况', '第3.6.5节中BF8模型的六种风况').replace('20 m/s以上无样本', '轮毂高度逐时外推序列中未出现20 m/s以上的样本')
    B['ml18-combination-method']['text'] = (
        '为检验仅取额定风速能否覆盖三档风速的组合响应，采用BF8降阶模型将第3.4.3节的六组风荷载分别与七组双水平地震动配对。'
        '其中，额定风速下为14项基准组合，9.344和19.202 m/s下各有14项组合。'
        '共42项组合使用同一组地震记录，风速和湍流类别分别改变。各风况按式（3-42）换算参考点力矩，保留起震前的风振状态，不按出现概率折减荷载幅值。'
        '22 m/s单风及脱网顺桨工况用于比较运行状态。主要工况见表3-33。\n'
        'Ishihara等[32]分别采用耦合和非耦合方法分析风力机支撑结构的组合荷载。'
        '本文预先计算风轮及塔身荷载，在结构动力步中按时间施加，不随地震引起的结构运动更新气动力。'
        '不同风况的组合响应受输入幅值、方向及相位共同影响，不能仅归因于气动阻尼变化。')
    B['ml18-improvement-window']['text'] = (
        '原构造与改进构造各自建立预应力及重力平衡态。对于11.4 m/s与EQ04的构造对照，'
        '单风与组合的法兰应力取0～110 s，单震取0～79.995 s。比较震时段整体响应时，从单风与组合中截取30～109.995 s，与单震按地震起点对齐。'
        '第4.6.9节另取EQ07，以0～248.995 s的地震历时和30～278.995 s的风荷载时段对齐，分别比较不同风速的结构响应。')
    B['r52-record']['text'] = (
        '先去除既有调幅系数，保留原滤波和基线校正。以BF8一阶周期处的目标谱值与各记录的RotD50谱值之比确定倍率。'
        '在本文采用的0.5～5倍范围内，七条记录中只有EQ07满足7度罕遇情景的等位移延拓首阶目标。'
        '按等位移和等速度延拓分别取4.41755和4.58472倍时，特征周期处的谱值仅为目标的40.38%和41.90%。'
        '下文采用等位移延拓，固定EQ07波形、方向和起震时刻。先固定设防地震水准，比较6、7、8度，再固定7度，比较多遇、设防、罕遇水准。'
        '各情景的两水平分量同比缩放。BF8组合分析保留11.4 m/s极端湍流风振历程，在30～278.995 s内统计响应。'
        '结构阻尼比取1%，7度罕遇情景另考察2%。')
    B['j21-spectrum']['text'] = (
        '整塔对照沿用BF8定幅的双水平地震动，对不同构造采用同一输入。7度罕遇情景下，EQ07东向和南向地面加速度绝对峰值分别为0.97981和0.91488 m/s²。'
        '原构造R4前四阶频率为0.1492、0.1497、0.5257和0.5745 Hz，周期由未舍入频率换算。'
        '在相应四个周期处，5%阻尼的RotD50谱值分别为目标值的115.39%、114.70%、119.07%和119.53%。'
        '在R4首阶周期的0.2倍至1.0倍范围内，38个离散周期点的相对偏差均方根为15.21%。'
        '首阶定幅未消除周期变化带来的谱值偏差，尤其在0.40 s处仍明显低于目标，故该输入仅用于给定地震动下的参数对照。')
    B['j21-multiple']['text'] = (
        '固定19.202 m/s正常湍流样本，在相同的80 s时段内比较七条地震记录的BF8降阶响应。'
        'EQ03对应的水平位移峰值最大，为1.3073 m。EQ01对应的绝对加速度峰值最大，为0.9579 m/s²。'
        'EQ07的两项峰值分别为1.2667 m和0.7629 m/s²。可见，控制记录随响应指标而异。'
        '此处各记录保留各自的调幅系数，下节则固定EQ07和起震时刻比较不同风况。两组结果的模型、调幅依据和统计时段均不同。')

    # Distinguish local elastic demand from failure criteria. Preserve first-citation order.
    B['j21-additional']['text'] = B['j21-additional']['text'].replace(
        '两档新风的组合结果进一步说明，法兰不同区域的峰值应分别查找。', '组合工况中，法兰内侧和外缘的峰值可出现在不同时刻。').replace(
        '内环加厚后，外缘峰值由150.958升至160.478 MPa。',
        '内环加厚后，全法兰峰值由351.294降至329.599 MPa，外缘峰值由150.958升至160.478 MPa。'
        '考虑毛坯厚度对应的名义屈服强度后，全法兰峰值应力比由1.1152升至1.1173。')
    after(5, 'j21-bseismic', 'v13-record-scope',
        'Ma等[77]在风洞与振动台联合试验中改变地震输入方向和机组运行状态，观测到机舱运动与塔身弯矩对输入方向的敏感性。'
        '其另一项试验[78]比较了近场和远场各一条记录在不同峰值地面加速度下的响应。'
        '本文第4.6.8节中，位移与加速度由不同记录控制。表5-15固定波形后，法兰峰值应力随调幅系数的变化仍受风振相位影响。'
        '因此，同一记录的调幅结果只说明该波形下的条件响应，不能代替改变地震方向和记录组成后的多记录比较。')
    after(5, 'v13-record-scope', 'v13-joint-limit',
        'Dong等[5]在钢过渡段与预埋锚板之间设置接触，采用界面相对位移评价摩擦、预应力损失及接触面积对抗滑性能的影响。'
        'Lin等[79]则据损伤演化和破坏荷载比较两种混凝土过渡段。'
        '本文混凝土顶节与钢法兰之间采用绑定约束，内环加厚后局部等效应力减小与外缘需求上升同时出现。'
        '该结果反映板内应力重分布，无法据此量化界面抗滑能力或极限承载力的变化。')
    works = (
        ('MA B, ZHOU A, LIN K. Influence of seismic direction on dynamic responses of wind turbine in operation: an experimental study by combining wind tunnel and shaking table tests[J]. Earthquake Engineering & Structural Dynamics, 2025, 54(5): 1417-1432.', '10.1002/eqe.4319'),
        ('MA B, ZHOU A, LIN K. Dynamic response of operating wind turbines under near-field and far-field earthquakes: experimental study through combined wind tunnel and shaking table tests[J]. Thin-Walled Structures, 2026, 218(Part A): 113943.', '10.1016/j.tws.2025.113943'),
        ('LIN L, ZHANG X, ZHANG D, et al. Damage evolution and failure analysis of the advanced transition segment behavior of wind turbine tower[J]. Engineering Failure Analysis, 2023, 152: 107527.', '10.1016/j.engfailanal.2023.107527')
    )
    anchor = 'ir17-ref69'
    for num, (entry, doi) in enumerate(works, 77):
        key = f'v13-ref{num}'
        after(6, anchor, key, f'[{num}] {entry} DOI:{doi}.', ['https://doi.org/'+doi])
        anchor = key

    # Use precise load names in running text, matched captions and table cells.
    B['r52-spectrum']['text'] = '图4-13　代表场地目标谱、EQ07首阶定幅及风与地震荷载组合响应'
    B['r52-spectrum']['figure_caption_match'] = B['r52-spectrum']['text']
    B['r52-levels-cap']['text'] = '表4-12　设防地震水准下单独地震作用及风与地震荷载组合的降阶响应'
    B['pairwind-caption']['text'] = '表4-16　不同风速和湍流条件下风与地震荷载组合的同窗峰值及控制记录'
    B['j21-four']['text'] = B['j21-four']['text'].replace('单风与风震组合', '单风及风与地震荷载组合')
    B['r54-height-gradient']['text'] = B['r54-height-gradient']['text'].replace(
        '可见即使固定时刻，风震弯矩在不同高度也可分别表现为部分抵消和相互增强。',
        '可见在同一时刻，风与地震各自产生的弯矩可沿塔高出现部分抵消或相互增强。')
    B['ret17-case-definition']['text'] = (
        '20 s单风试算采用直接非线性动力分析，3 481个输出帧中有11帧保存应力，用于考察材料状态。'
        '单独地震作用和600 s风与地震荷载组合均在相同重力平衡态上进行模态动力分析，分别保存81和601个应力帧。'
        '后两者用于评价线性化需求。表5-5列出三类计算的应力输出与控制点，三者不能直接用于同一线性体系的增量对照。')
    B['ret17-global-result']['text'] = B['ret17-global-result']['text'].replace('风震组合峰值','组合作用下的峰值')
    B['ir17-para-13']['text'] = B['ir17-para-13']['text'].replace(
        '原结构纯震28 s和风震组合57 s控制路径的径向膜应力', '原构造单震28 s与组合工况57 s时，控制路径的径向膜应力')
    B['native18-4']['text'] = B['native18-4']['text'].replace('单风和风震组合', '单风和组合工况')
    B['r52-qscope']['text'] = B['r52-qscope']['text'].replace('风震动力响应','风与地震荷载组合作用下的动力响应')
    for key in ('ret17-case-table','ret17-section-table'):
        rows = B[key]['rows']
        rows[0][0] = '工况'
        for row in rows[1:]:
            row[0] = row[0].replace('600 s风震组合','组合600 s').replace('纯地震EQ04','单震EQ04')
    for row in B['ch1-integrated-20261206-037']['rows']:
        row[1] = row[1].replace('混塔风震数值分析','混塔在风与地震荷载下的数值分析')
    terms = {
        'acad31-gap-b': ('同一时刻风、震弯矩方向不同', '同一时刻风荷载和地震作用引起的弯矩方向不同'),
        'ml18-load-statistics': ('风、震独立峰值不直接相加', '单风与单震响应的独立峰值不直接相加'),
        'pairwind-method': ('风与震引起的有符号响应', '风荷载与地震作用分别引起的有符号响应'),
        'reset-levels-time': ('风、震位移夹角余弦', '风荷载与地震作用分别引起的位移矢量之间的夹角余弦'),
        'r54-height-phase': ('风、震响应各自的最大模长', '单风与单震响应各自的最大模长'),
        'rev08-peak-detail': ('风、震加速度峰值', '单风与单震的加速度峰值'),
        'b0797': ('风、震弯矩夹角余弦', '风致弯矩与地震弯矩的夹角余弦')
    }
    for key, (original, replacement) in terms.items():
        B[key]['text'] = B[key]['text'].replace(original, replacement)
    assert all('风震' not in str(b.get(k, '')) for b in B.values() for k in ('text', 'rows', 'figure_caption_match'))
    return m
