"""Apply selected, documented changes to a copy of an editor document in memory."""
from copy import deepcopy

def apply(document):
    copy=deepcopy(document)
    b={x['id']:x for c in copy['chapters'] for x in c['blocks']}
    def sub(key,old,new):
        assert b[key]['text'].count(old)==1, key
        b[key]['text']=b[key]['text'].replace(old,new)
    # 2.5.2. Four decimals in tables, extra digits in the arithmetic note.
    sub('adv31-modal-p2','相对偏差、周期和转速均由舍入前的数值计算。','原型复现、详细整塔与文献的首频分别按0.13718、0.15404及0.1361 Hz计算，前两者相对文献的偏差分别为0.79%和13.18%。周期和交会转速也按表列舍入前的频率计算。')
    sub('s2-rotor','详细整塔第一阶频率0.1540 Hz位于1P频带内，等效交会转速为9.242 r/min。','详细整塔前两阶频率均位于1P频带内，等效交会转速分别为9.242和9.274 r/min。')
    # 3.2.1
    rows=b['b0327']['rows']
    assert rows[5][0]=='100 m P50 / P95 / P99' and rows[6][0]=='100 m最大逐小时风速'
    rows[5][2]='100 m逐小时风速的第50、95和99百分位数'
    rows[6][2]='100 m逐小时水平风速的样本最大值'
    # 3.3.1–3.3.3
    sub('v7-0352-11','Vave为IEC模型定义的年平均风速参数。','Vave为IEC模型定义的年平均风速参数，1ETM按Ⅰ类取10 m/s，与区域外推均速4.796 m/s用途不同。')
    sub('wind-r11-005','在转子网格下方设置16个塔身补充风速节点','仅在另行生成的六组完整风场中，于转子网格下方设置16个塔身补充风速节点')
    sub('wind-r12-001','截取100～700 s的12000个采样点','截取100.00～699.95 s共12 000个采样点')
    sub('wind-r21-profile','提取额定风速NTM工况','提取额定风速NTM与1ETM两种工况')
    # 3.4.4, 3.6.2. RotThrust and actual aerodynamic hub wrench are different.
    sub('b0522','平均轴向风轮推力','低速轴轴向推力均值')
    sub('wind36-v9-sync-text','轴向风轮推力','低速轴轴向推力')
    sub('wind36-v9-sync','风轮推力','低速轴推力')
    sub('s2-wind-stat-intro','轴向风轮推力','低速轴轴向推力（RotThrust）')
    sub('s2-wind-interpret','风轮推力峰值','低速轴推力峰值')
    sub('wind36-v9-stat-text','表3-9及表3-10采用双向合量统计。','表3-9及表3-10的位移与弯矩峰值均由两正交分量同步求合量得到，表3-10的等效弯矩则按两个方向分别进行雨流计数。')
    # 3.5.2. Interpolate target and seven-wave mean over the original grid.
    rows=b['eq-r10-018']['rows']
    assert rows[4][2]=='0.067617'
    for row in rows[4:]:
        assert row[0]=='6.2270'
        row[0]='6.2271'
    rows[4][2]='0.067616'
    sub('eq-r10-015','表3-17在非采样周期按相邻点线性插值','表3-17对目标谱和七波平均谱分别在原离散周期网格上线性插值，设计预压模型采用舍入前周期6.22705073 s')
    # 3.6.2
    sub('s2-modal-spectrum','基于七波组既有5%阻尼RotD50平均谱，对详细整塔前四阶周期按相邻谱点线性插值，见表3-22。','表3-22取TD=6.56 s，在原周期网格上对目标谱与5%阻尼RotD50七波平均谱分别线性插值，读取详细整塔前四阶周期处的谱值。末两列为基准七波平均谱的2倍和4倍，与逐波重新拟合的K2和K4工况分开评价。')
    # 3.6.3
    sub('s3-prob-limit','多遇、设防和罕遇是彼此嵌套的超越阈值。','假定以同一地震动强度指标划分三个水准，超越罕遇阈值的事件同时超过设防和多遇阈值。')
    sub('s3-prob-limit','18格权重之和为1。','18格权重之和为1。20年内不同格的事件可先后发生，各格至少一次发生的概率不能直接相加。')
    # 3.6.5. Explicit 6 s endpoint and damping distinction.
    sub('r52-period','以6 s处的谱加速度为基准','在5%谱阻尼下，7度罕遇情景的地震影响系数最大值为0.50，特征周期为0.40 s，6 s处的谱加速度为0.75990 m/s²。各情景均以相应6 s处的谱加速度为基准')
    sub('b0809','2019, 4:325-342.','2019, 4:325-342. DOI:10.5194/wes-4-325-2019.')
    b['b0921']['text']='[55] OpenFAST Developers. AeroDyn v3.5.3, Section 4.2.1.3. Input Files[EB/OL]. [2026-12-19]. https://openfast.readthedocs.io/en/v3.5.3/source/user/aerodyn/input.html.'
    return copy
