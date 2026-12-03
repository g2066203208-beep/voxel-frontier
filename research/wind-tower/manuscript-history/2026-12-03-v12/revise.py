from pathlib import Path
import json,subprocess,re,shutil
import numpy as np,pandas as pd
w=Path('work/v12');o=Path('outputs/学位论文修订V12');o.mkdir(exist_ok=True)
g=lambda path:subprocess.check_output(['git','-C','work/r57repo','show','1779334:public/thesis-studio/'+path])
d=json.loads(g('editor-data/manuscript-v8-bem.json'));owner=json.loads(g('editor-data/owner-published-draft.json'));patch=owner['patches'];bs={b['id']:b for c in d['chapters'] for b in c['blocks']}
def field(k):return 'rows' if bs[k]['kind']=='table' else 'text'
def val(k):return patch.get(k,{}).get('value',bs[k][field(k)])
def put(k,v):
 bs[k][field(k)]=v
 if k in patch:patch[k]['value']=v
def append(k,s):put(k,val(k)+s)
# Verify the spectrum evaluated below is the one used by the submitted selection.
import hashlib
raw=(w/'suite_spectrum.csv').read_bytes()
assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==subprocess.check_output(['git','-C','work/r57repo','rev-parse','1779334:public/thesis-studio/seismic-archive/v7/suite_spectrum.csv']).decode().strip()
s=pd.read_csv(w/'suite_spectrum.csv');T=1/.16059;x=s.T_s;y=s.mean_m_s2; old=7.3937
assert abs(np.interp(old,x,y)-.048637)<1e-6
a=pd.read_csv('outputs/整塔简化研究_V2/spectra.csv').groupby('record').first()
r=val('eq-r10-008');r[0][-1]='原轴PGA¹';r[0]+=['入模X向PGA¹','入模Z向PGA¹']
for line in r[1:]:
 row=a.loc[line[0]];line.extend([f'{row.PGA_X_ms2:.4f}',f'{row.PGA_Z_ms2:.4f}'])
put('eq-r10-008',r)
put('eq-r10-009','¹ 三列PGA的单位均为m/s²。原轴值取调幅后台站两条水平记录各自峰值的较大者；后两列取水平分量旋转至整塔坐标系后的各轴绝对峰值。分量峰值可出现在不同时刻。图3-29给出双水平输入时程，长周期激励强度另据图3-31的反应谱评价。')
r=val('eq-r10-018');rr=[['周期 / s','TD / s','目标谱 / (m·s⁻²)','七波平均谱 / (m·s⁻²)','周期处偏差 / %','频带最大偏差¹ / %']]
for t in [old,T]:
 for td in [6.14,6.56,7.12]:
  # Only the long-period branch changes with TD. All other ordinates follow the archived target.
  base=s.target_m_s2.to_numpy(); tg=base*np.minimum(1,td/x)/np.minimum(1,6.56/x)
  v=np.interp(t,x,y); u=np.interp(t,x,tg); mx=max(abs((y/tg-1)[x>=.2*t]))*100
  rr.append([f'{t:.4f}',f'{td:.2f}',f'{u:.6f}',f'{v:.6f}',f'{100*(v/u-1):.2f}',f'{mx:.2f}'])
assert all(abs(float(row[5])-float(prior[4]))<.02 for row,prior in zip(rr[1:4],r[1:]))
put('eq-r10-018',rr)
put('eq-r10-015','对七条调幅记录的5%阻尼RotD50谱取算术平均。相对偏差为平均谱与目标谱之差除以目标谱。分别以历史模型的一阶周期7.3937 s及设计配置一阶频率0.16059 Hz对应的周期6.2270 s评价同一波组。表3-25中，非采样周期的谱值按相邻周期点线性插值；频带最大值在0.2倍相应一阶周期至10 s的原始离散点上统计。')
put('eq-r10-019',f'¹ 表中频带偏差取绝对值。设计配置在TD=6.56 s条件下的一阶周期处，七波平均谱为{rr[5][3]} m/s²，相对偏差为{rr[5][4]}%。三种长周期分段参数对应的频带最大偏差依次为'+ '、'.join(row[5]+'%' for row in rr[4:])+'。这些偏差描述七条输入对参数化研究目标谱的匹配程度；场址危险性需采用场址专用谱评价。')
put('b0382','ElastoDyn分别以塔高归一化坐标的多项式描述前后向和侧向的前两阶弯曲振型[14,16]。图3-19检验其中两个主分量的空间拟合。35个上缘截面的位移均值按各自塔顶值归一化，第一阶X向和第二阶Z向的均方根残差分别为0.000705和0.000702，最大绝对残差分别为0.002081和0.002066。残差度量拟合曲线与节点截面均值的差异。')
put('ed10-area','图6-2采用低预压整塔R57_PT_RETRY作业，时程从3.5 s截取至末个保存帧4.960311 s。各缝面积取自对应接触对的CAREA历程，以风载步起点的面积归一化。表6-3采用同一作业统计首次越限。')
r=val('table-6-3');r[0][1]='截至4.960311 s越限缝数 / 30';put('table-6-3',r)
put('results-threshold','表6-3以首个达到阈值的保存帧计时。图6-4中阶梯的每次上升表示新增接缝首次越限。4.960311 s内，接触面积损失达到30%和40%的接缝分别有17道和10道。另一冲击事件算法作业R57_IMPACT_A在相同截止时刻分别为17道和9道，延长至5.000 s后分别为19道和11道。两个作业的输出帧不完全同步，时间分辨率和事件算法均影响越限计数。')
append('deg-evidence-10','表6-1的整塔面积及局部试件所用的5.000 s截面需求均对应R57_IMPACT_A。')
put('deg26-23','现有详细整塔对照覆盖低预压纯风起始段的4.96 s。设计预压配置的比较工况取NTM_EQ01、1ETM_EQ04及1ETM_EQ05，分别对应输入核对、降阶加速度和位移控制工况。比较量包括重力平衡后的36根钢绞线轴力、塔顶水平位移与绝对加速度、逐筋应力增量及30道接缝的接触面积和最大开口。这三项设计预压联合工况尚无完整详细模型时程。')
append('b0797','以基准设定冻结候选名单，在共享风、震输入的12套留出参数、14个组合中，绝对加速度最大低估13.35%。该幅度表征同一记录集内的参数外推误差。')
put('ed10-claim2','（2）以各接缝相对初始接触面积首次减少1%的保存帧为比较基准，量化最低缝对中部脱开的指示滞后。低预压整塔在同一短段纯风输入下，两个冲击事件算法作业中，61.88 m缝均先于最低缝越限，按保存帧计的时间差分别为0.617 s和0.625 s。该工况中仅监测底缝会漏掉中部脱开的起始过程。')
append('ed10-claim3','这里检验的是既定内力分配下的静力必要条件。判定干缝损伤仍需同期接触压力、开口和钢绞线轴力。')
append('deg26-26','Tan等[86]以压弯扭接缝试件的受压区分析截面传力。为区分受压范围与局部变形，本文在相同高程和时刻分别报告接触面积、峰值压力与最大开口（表6-1、表6-2及图6-3）。')
append('deg26-5','Brown等[28]采用2.8 MW实机的同期来流和运行观测分区间检验模拟载荷。本文使用同一方程的两种积分结果核查叠加运算，另以低预压详细模型的纯风起始段对照结构响应；两项比较的参照量和时窗分别报告。')
for k in ['b0221','b0216','b0223']:put(k,val(k).replace('表2-5','表2-5e'))
remove={'b0468'}|{k for k in bs if str(val(k)).startswith('证据图 E')}
for c in d['chapters']:
 blocks=c['blocks'];blocks[:]=[b for b in blocks if b['id'] not in remove]
 if c['id']=='03':
  blocks.remove(bs['b0330']);blocks.insert(blocks.index(bs['b0356']),bs['b0330'])
for k in remove:patch.pop(k,None)
d['online_revision']['version']='V12';d['online_revision']['date']='2026-12-03'
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
save(o/'manuscript-v8-bem.json',d);save(o/'owner-published-draft.json',owner)
pd.DataFrame(rr[1:],columns=rr[0]).to_csv(w/'周期与谱偏差.csv',index=False,encoding='utf-8-sig')
print(rr)
