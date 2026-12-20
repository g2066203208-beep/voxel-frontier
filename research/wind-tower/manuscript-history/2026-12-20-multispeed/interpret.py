"""Interpret verified outputs of a single fixed BF8 run. No new inputs."""
from pathlib import Path
from math import isclose
import csv,json,hashlib
from statistics import median
def read(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def interpret(root,pairs,opts):
    sig={}
    def dataset(key):
        p=root/key
        sig[key]=digest(p)
        return read(p)
    fields=['U_m','A_ms2','tendon_delta_MPa']
    kinds=['NTM','1ETM']
    ops=dataset('mechanics/operating.csv')
    op={(float(r['speed_mps']),r['turbulence']):r for r in ops if r['window']=='common'}
    assert len(op)==6 and all(int(r['samples'])==1600 for r in op.values())
    sensitivity=dataset('sensitivity/sensitivity_pairs.csv')
    assert len(sensitivity)==756
    for r in sensitivity:
        if r['scenario']=='BASE' and int(r['onset_s'])==30:
            ref=pairs[r['window'],float(r['speed_mps']),r['turbulence'],r['eq']]
            assert all(isclose(float(r[k]),float(ref[k]),rel_tol=1e-9) for k in fields)
    levels=['BASE','K2_CAP3','K4_CAP5']
    env={(r['scenario'],int(r['onset_s']),r['metric']):r for r in dataset('sensitivity/sensitivity_envelopes.csv') if r['window']=='common'}
    assert len(env)==27
    points=dataset('fig/points.csv')
    assert len(points)==84
    for r in points:
        a=pairs['common',float(r['speed_mps']),r['turbulence'],r['eq']]
        b=pairs['common',11.4,r['turbulence'],r['eq']]
        k=r['metric']
        assert isclose(float(r['diff_pct']),100*(float(a[k])/float(b[k])-1),abs_tol=1e-10)
    def series(k,s,t):
        return [float(r['diff_pct']) for r in points if r['metric']==k and r['turbulence']==t and float(r['speed_mps'])==s]
    def values(k,s):
        return '、'.join(f'{median(series(k,s,t)):+.2f}%' for t in kinds)
    def state(k,n):
        return '、'.join(format(float(op[s,'NTM'][k+'_mean']),'.'+str(n)+'f') for s in (9.343881,11.4,19.20214))
    mech=('图4-17以同一湍流类型、同一地震记录下的11.4 m/s组合峰值为基准，'
          '各柱表示另两档风速下组合峰值相对基准的变化率。横坐标为地震记录编号。'
          '先逐条计算变化率，再分别对NTM和1ETM的七条记录取中位数。'
          f'9.344 m/s下，位移变化率中位数依次为{values("U_m",9.343881)}，绝对加速度为{values("A_ms2",9.343881)}。'
          f'19.202 m/s下，两项指标的变化率中位数分别为{values("U_m",19.20214)}和{values("A_ms2",19.20214)}。')
    state_text=('以正常湍流为例，按9.344、11.400、19.202 m/s的顺序，'
          f'共同震时段内三条入流的纵向风速均值为{state("u_m_s",2)} m/s，'
          f'叶片1平均桨距角为{state("pitch_deg",2)}°，轮毂轴向气动力均值为{state("hub_axial_MN",3)} MN。'
          '塔身风阻随局部流速变化，叶轮推力还受桨距和转速调节。'
          '同一地震记录对固定线性模型产生的响应增量时程相同，组合峰值还取决于峰时风振状态及两水平分量的方向。')
    def envs(k):
        return '、'.join(f"{float(env[lev,30,k]['value']):.4f}" for lev in levels)
    off=[sum(float(env[l,t,k]['speed_mps'])!=11.4 for l in levels for t in (15,30,60)) for k in fields]
    strong=('为核对风况排序对地震输入的敏感性，将六种风况分别与基准、K2和K4研究谱下的七组双水平地震动配对，'
            '模态阻尼比取1%，起震时刻分别为15、30和60 s，各取起震后前80 s，共378项，包含前述42项。'
            f'30 s起震时，三档谱下六种风况的位移包络依次为{envs("U_m")} m，绝对加速度包络为{envs("A_ms2")} m/s²。'
            f'在三档谱与三个起震时刻构成的九种条件下，位移、绝对加速度及筋束拉应力增量分别有{off[0]}、{off[1]}、{off[2]}种条件由非额定风速控制。'
            '各工况沿用第4.6.4节各记录的实际调幅比。研究谱等级不对应设防烈度，各条件的控制次数也不代表发生概率。')
    boundary=('表4-16给出整体模型中的塔顶响应及筋束拉应力增量。两项塔顶指标均不能直接确定法兰的控制积分点，'
              '筋束拉应力增量也不能替代法兰板厚方向的应力。下文以荷载一致且初始状态可比的原构造及改进构造算例评价局部效果，'
              '结论限于已复核的单风、单震及组合工况。')
    control,=[r for r in dataset('qa/controls.csv') if r['window']=='common' and r['group']=='all']
    stable=[r for r in dataset('qa/stability.csv') if r['window']=='common' and r['group']=='all' and r['score']=='max_combined']
    assert len(stable)==3 and all(r['unchanged_of_7']=='7' for r in stable)
    assert control['U_wind']=='11.4_1ETM' and control['A_wind']=='19.20214_1ETM' and control['U_eq']=='EQ05' and control['A_eq']=='EQ01'
    separation=('正常湍流下，EQ04和EQ05的绝对加速度仍由额定风速控制。逐条剔除一组地震动后，三项指标各自的控制风况均未改变。'
                f"若仅验算位移最大的11.4 m/s、1ETM与EQ05组合，得到的加速度峰值为{float(control['A_peak_in_U_pair']):.4f} m/s²，"
                f"比42项组合的加速度包络低{float(control['A_missed_pct_if_U_only']):.2f}%。"
                '因此，位移与加速度应分别选取控制工况。')
    assert all(float(env[l,60,k]['speed_mps'])==9.343881 and env[l,60,k]['eq']=='EQ03' for l in levels[1:] for k in (fields[0],fields[2]))
    strong=strong.replace('各工况沿用','其中，60 s起震时，K2和K4下的位移和筋束拉应力增量均由9.344 m/s的极端湍流与EQ03组合控制。各工况沿用')
    sig['fig/paired.png']=digest(root/'fig/paired.png')
    return dict(separation=separation,operating=state_text,paired=mech,strength=strong,boundary=boundary,digests=sig)
