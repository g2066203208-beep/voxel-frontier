#!/usr/bin/env python3
"""Existing native modal vectors -> mode classification and manuscript case matrix.
No Abaqus/OpenFAST jobs; no alteration of original modes, time histories or ODBs.
"""
from pathlib import Path
import copy,csv,hashlib,json,math,re
import numpy as np
from scipy.linalg import eigh
BASE=Path('research/wind-tower/he-response-reproduction')
OUT=Path('research/wind-tower/manuscript-history/2026-12-18-modal-loads')
FIG=Path('public/thesis-studio/thesis-figures/modal-loads-20261218')
MP=Path('public/thesis-studio/editor-data/manuscript-advisor-v31.json')
SRC='57a6493e0b725dc48fffce71a6314852edb92057'
OUT.mkdir(parents=True,exist_ok=True);FIG.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def readcsv(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def savecsv(p,rows):
    with p.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def MAC(x,y):
    x=np.asarray(x,float);y=np.asarray(y,float)
    assert np.dot(x,x)>0 and np.dot(y,y)>0
    return float(np.dot(x,y)**2/(np.dot(x,x)*np.dot(y,y)))
srcs=[BASE/'r57-native/modal_sections.csv',BASE/'r57-native/modal_inputs.csv',BASE/'r57-native/mode-shape.csv',BASE/'mass-and-stiffness/native_translation.npz',BASE/'static-dynamic/beam1.npz',BASE/'mass-and-stiffness/geometry.tsv',BASE/'mass-and-stiffness/extract_rna.py',Path('public/thesis-studio/documents/He_Zeyu_2024_hybrid_tower_thesis.pdf')]
npz=np.load(srcs[3]);node=npz['node'];mass=npz['mass'];u=npz['u'].astype(float);ring=npz['ring'];freq=npz['freq']
assert node.shape==(155,) and mass.shape==(155,) and u.shape==(30,155,3)
assert np.all(mass>0) and np.isfinite(u).all() and abs(mass.sum()-676727.2338445096)<1e-5
blade=node<900000;hub=node==900001;nac=node==900002
assert blade.sum()==153 and hub.sum()==1 and nac.sum()==1
sections=readcsv(srcs[0]);inputs=readcsv(srcs[1]);reference=sorted(readcsv(srcs[2]),key=lambda r:float(r['height']))
z=np.array([float(r['height']) for r in reference]);he=np.array([float(r['He']) for r in reference]);assert len(z)==35
assert np.allclose(he,(-.99689*(z/158)**6+3.31473*(z/158)**5-4.57971*(z/158)**4+3.08299*(z/158)**3+.17888*(z/158)**2),rtol=1e-10,atol=1e-12)
he=he/he[-1]
beam=np.load(srcs[4]);ev,V=eigh(beam['K'],beam['M'],subset_by_index=[0,3]);bf=np.sqrt(ev)/(2*np.pi)
assert V.shape==(280,4);bmodes=V[6::8,:];assert bmodes.shape==(35,4)
residual=max(np.linalg.norm(beam['K']@V[:,i]-ev[i]*beam['M']@V[:,i])/(np.linalg.norm(beam['K'])*np.linalg.norm(V[:,i])+abs(ev[i])*np.linalg.norm(beam['M'])*np.linalg.norm(V[:,i])) for i in range(4))
assert residual<1e-10
rows=[];shape_rows=[];beamrows=[]
for i in range(30):
    mode=i+1;s=sorted([r for r in sections if int(r['mode'])==mode],key=lambda r:float(r['height']))
    assert len(s)==35 and np.allclose([float(r['height']) for r in s],z,rtol=0,atol=1e-9)
    xy=np.array([[float(r['ux']),float(r['uz'])] for r in s]);ii=inputs[i]
    assert int(ii['mode'])==mode and abs(float(ii['freq'])-freq[i])<1e-12
    assert np.allclose(xy[-1],ring[i,[0,2]],rtol=1e-10,atol=1e-15)
    A=np.sum(mass[:,None]*u[i]**2,axis=1);den=A.sum();xfrac=np.sum(xy[:,0]**2)/np.sum(xy**2)
    direction='X' if xfrac>=.5 else 'Z';d=xy[:,0] if direction=='X' else xy[:,1]
    root_relative=0
    for start in (200000,201000,202000):
        mask=(node>start)&(node<=start+51);assert mask.sum()==51
        root=np.flatnonzero(node==start+1)[0]
        root_relative+=float(np.sum(mass[mask,None]*(u[i,mask]-u[i,root])**2))
    r=dict(mode=mode,frequency_Hz=float(freq[i]),period_s=float(1/freq[i]),tower_X_squared_amplitude_fraction=float(xfrac),tower_dominant_direction=direction,blade_fraction_RNA_translational=float(A[blade].sum()/den),hub_fraction_RNA_translational=float(A[hub].sum()/den),nacelle_fraction_RNA_translational=float(A[nac].sum()/den),blade_massweighted_RMS_over_top=float(np.sqrt(A[blade].sum()/mass[blade].sum())/np.linalg.norm(ring[i])),max_RNA_displacement_over_top=float(np.linalg.norm(u[i],axis=1).max()/np.linalg.norm(ring[i])),blade_root_relative_squared_norm_over_RNA=float(root_relative/den),tower_shape_MAC_He_first=MAC(d,he),tower_shape_max_abs_diff_He=float(np.max(np.abs(d/d[-1]-he))),participation_X=float(ii['participation_x']))
    rows.append(r)
    for k in range(4):beamrows.append(dict(global_mode=mode,beam_bending_order=k+1,beam_frequency_Hz=float(bf[k]),tower_observation_MAC=MAC(d,bmodes[:,k])))
    if mode<=4:
        for h,x,zz,q in zip(z,xy[:,0],xy[:,1],he):shape_rows.append(dict(mode=mode,height_m=float(h),ux=float(x),uz=float(zz),normalized_dominant=float((x if direction=='X' else zz)/d[-1]),He_first=float(q)))
assert rows[0]['tower_X_squared_amplitude_fraction']>.99 and rows[1]['tower_X_squared_amplitude_fraction']<.01
assert rows[2]['blade_fraction_RNA_translational']>.98 and rows[3]['blade_fraction_RNA_translational']>.99
savecsv(OUT/'modal_characteristics_30.csv',rows);savecsv(OUT/'tower_mode_profiles_first4.csv',shape_rows);savecsv(OUT/'tower_only_MAC_matrix.csv',beamrows)
savecsv(OUT/'beam_frequency.csv',[dict(order=i+1,frequency_Hz=float(f)) for i,f in enumerate(bf)])
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
fonts=[Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'),Path('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc')]
font=next((FontProperties(fname=str(p)) for p in fonts if p.exists()),FontProperties(family=['sans-serif']))
plt.rcParams.update({'font.size':11,'axes.unicode_minus':False,'svg.fonttype':'none'})
fig,ax=plt.subplots(figsize=(6.5,6.2))
ax.plot(np.r_[0,he],np.r_[0,z],linestyle='--',linewidth=1.6,label='何文式（3.24）')
for mode,direction in [(1,'X'),(2,'Z')]:
    ss=[r for r in shape_rows if r['mode']==mode]
    ax.plot(np.r_[0,[r['normalized_dominant'] for r in ss]],np.r_[0,z],marker='o' if mode==1 else 's',markersize=3,markevery=3,linewidth=1.4,label=f'第{mode}阶：{direction}向')
ax.set_xlim(-.03,1.05);ax.set_ylim(0,162);ax.set_xlabel('归一化水平位移',fontproperties=font);ax.set_ylabel('高度 / m',fontproperties=font);ax.legend(prop=font,frameon=False);ax.grid(True,alpha=.2);fig.tight_layout()
fig.savefig(FIG/'tower_first_pair.png',dpi=190);fig.savefig(FIG/'tower_first_pair.svg');plt.close(fig)
fig,ax=plt.subplots(figsize=(7.6,4.7));xx=np.arange(4);bot=np.zeros(4)
for key,label in [('blade_fraction_RNA_translational','三支叶片'),('hub_fraction_RNA_translational','轮毂'),('nacelle_fraction_RNA_translational','机舱')]:
    val=100*np.array([r[key] for r in rows[:4]]);ax.bar(xx,val,bottom=bot,label=label,width=.58);bot+=val
ax.set_xticks(xx,[f'{i+1}\n{freq[i]:.5f} Hz' for i in range(4)]);ax.set_ylim(0,105);ax.set_xlabel('全局模态阶次',fontproperties=font);ax.set_ylabel('RNA内平移惯性二次型占比 / %',fontproperties=font);ax.legend(prop=font,ncol=3,loc='upper center',bbox_to_anchor=(.5,1.12),frameon=False)
for i,r in enumerate(rows[:4]):ax.text(i,100*r['blade_fraction_RNA_translational']/2,f"{100*r['blade_fraction_RNA_translational']:.2f}%",ha='center',va='center')
fig.tight_layout();fig.savefig(FIG/'RNA_partition_first4.png',dpi=190);fig.savefig(FIG/'RNA_partition_first4.svg');plt.close(fig)
matrix=[
 dict(id='W-RATED',wind='11.4 m/s，NTM/1ETM',state='正常发电参考状态',earthquake='无',time='600 s；与对应组合取相同评价窗',purpose='基准风致响应',existing='两项整塔降阶响应，36组整机统计'),
 dict(id='E-BASE',wind='无风荷载',state='相应平衡构形',earthquake='七组基准双水平记录',time='采用各记录原始时标和方向',purpose='纯地震基准响应',existing='七项整塔降阶响应及EQ04局部结果'),
 dict(id='WE-BASE',wind='与W-RATED逐样本一致',state='与单风对照一致',earthquake='与E-BASE逐分量一致',time='既有30 s起震；比较地震作用窗',purpose='风与地震共同作用的增量',existing='十四项整塔降阶响应'),
 dict(id='W-HIGH',wind='22 m/s NTM/1ETM；24 m/s均匀风',state='额定以上变桨运行',earthquake='无',time='保留稳态段及原随机种子',purpose='高风速与湍流影响',existing='整机结果、22 m/s风轮及塔身外载'),
 dict(id='E-STRONG',wind='无风荷载或与指定单风配对',state='保持对应对照状态',earthquake='较高目标谱；7/8度情景另由场地参数定义',time='双分量采用一致调幅及原持续时间',purpose='强度敏感性与薄弱部位变化',existing='K2/K4研究谱及18份输入'),
 dict(id='STOP',wind='11.4、22 m/s均匀风',state='120 s定时脱网、2°/s顺桨',earthquake='现有单独瞬态不含地震',time='100–180 s；明确脱网时刻',purpose='运行状态变化的瞬态需求',existing='两项OpenFAST完整输出'),
 dict(id='PARK',wind='0或25 m/s与地震的状态比较；50 m/s单独极端风研究',state='空转/停机，明确桨距及制动',earthquake='采用指定地震记录，而非叠加两个独立极值',time='从对应停机平衡状态开始',purpose='停机状态与正常运行区分',existing='25/50 m/s理想停机研究'),
 dict(id='IR120-COMP',wind='采用选定代表组合原风时程',state='原构造与120 mm构造各自平衡',earthquake='同记录、同方向、同起震时刻',time='保持共同评价窗和此前风致状态',purpose='验证改进后的控制点迁移',existing='纯震和静力已完成；代表组合属于后续对照')]
savecsv(OUT/'load_case_matrix.csv',matrix);dump(OUT/'load_case_matrix.json',matrix)
references=[dict(id='He2024',kind='user-provided thesis',path=str(srcs[-1]),pages_pdf=[33,35,36,47],pages_printed=[22,24,25,36],uses='Equation 3.24, same first shape in two directions; Table 3-4 lists different models, not four eigenmodes.'),dict(id='Ishihara2024',doi='10.1016/j.istruc.2024.105886',url='https://windeng.t.u-tokyo.ac.jp/ishihara/paper/2024-1.pdf',pages=[1,3,4,9],uses='Compare modal direction, shape and frequency; distinguish normal operation, stop and parked states; parameters not copied to 10 MW tower.'),dict(id='Abaqus2025',url='https://docs.software.vt.edu/abaqusv2025/English/SIMACAETHERefMap/simathe-c-modalvars.htm',uses='Generalized mass and directional effective mass definitions; RNA partition used here is not full-model effective mass.'),dict(id='IEC2019',url='https://webstore.iec.ch/en/publication/26423',clause='11.6',uses='Explicit 2019 baseline interpretation alongside published research.'),dict(id='IEC_current',url='https://webstore.iec.ch/en/publication/111042',edition='4.1; consolidated 2019+AMD1:2025, corrected version 2026-11',uses='Edition identity checked; do not present an FDIS table as final published clause text.'),dict(id='IEC_FDIS',url='https://www.aresca.us/wp-content/uploads/2025/08/88_1109e_FDIS.pdf',pages=[13,14],uses='Research note only: draft lists 1.8/6.7 earthquake plus grid loss. Not used to relabel completed research as certified DLCs.')]
dump(OUT/'reference_sources.json',references)
receipt=dict(source_commit=SRC,files=[dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size) for p in srcs],modes=30,tower_rings_per_mode=35,RNA_mass_points=155,blade_mass_points=153,physical_RNA_mass_kg=float(mass.sum()),first_four=rows[:4],beam_eigen_residual=float(residual),metric_definition='RNA translational nodal-mass quadratic partition and mass-weighted blade RMS / tower-top vector magnitude; no rotary inertia and no full-structure kinetic-energy claim',solver_invoked=False,ODB_reopened=False)
dump(OUT/'receipt.json',receipt)
raw=MP.read_bytes();doc=json.loads(raw);old=copy.deepcopy(doc);by={b['id']:b for c in doc['chapters'] for b in c['blocks']};changes=[];added=[]
assert 'modal_loads_20261218' not in doc['online_revision']
def block(i,t,kind='text'):return dict(id=i,kind=kind,style='Normal',text=t,has_math=False,has_media=False)
def patch(i,t):changes.append(dict(id=i,before=by[i].get('text',''),after=t));by[i]['text']=t
def figblock(i,t,name):return dict(**block(i,t,'figure'),figure_asset='./thesis-figures/modal-loads-20261218/'+name,online_only=True,evidence_scope=dict(source_commit=SRC,source_files=[str(p) for p in srcs[:4]],kind='plot of original ODB-exported vectors, not an Abaqus contour'))
new=[]
new.append(block('ml18-definition','为识别完整机组模型前四阶振型，读取同一模态作业中35个塔段顶环的平均水平位移，以及153个叶片质量节点、轮毂和机舱质量节点的三分量位移。先按塔筒水平位移方向比较振型，再用RNA内部平移惯性分布区分塔筒整体弯曲与叶片位移占优的模态。设B为叶片质量节点集合、R为全部RNA质量节点集合，则'))
eq=block('ml18-equation','（2-7）');eq.update(equation_latex=r'\eta_{B,j}=\frac{\sum_{i\in B}m_i\lVert\boldsymbol\phi_{i,j}\rVert^2}{\sum_{i\in R}m_i\lVert\boldsymbol\phi_{i,j}\rVert^2},\qquad A_{B/T,j}=\frac{\sqrt{\sum_{i\in B}m_i\lVert\boldsymbol\phi_{i,j}\rVert^2/\sum_{i\in B}m_i}}{\lVert\overline{\boldsymbol\phi}_{T,j}\rVert}',equation_label='2-7',has_math=True);new.append(eq)
new.append(block('ml18-metric-scope','式中，φ为原生模态位移，顶环向量取158 m处48个节点的平均值。η为RNA内平动质量二次型的叶片占比，A为叶片质量加权均方根振幅与顶环振幅之比，两者均不受单阶模态整体缩放影响。该占比只用于RNA平动分布辨识，与包含全结构质量矩阵及激励方向的有效模态质量[71]分别报告。'))
new.append(block('ml18-table-cap','表2-10　原生前四阶振型的方向与RNA平动分布','caption'))
tab=block('ml18-table','','table');tab['rows']=[['全局阶次','频率/Hz','塔筒水平主方向','叶片占RNA平动二次型/%','叶片RMS/顶环振幅','振型特征']]+[[str(r['mode']),f"{r['frequency_Hz']:.5f}",r['tower_dominant_direction'],f"{100*r['blade_fraction_RNA_translational']:.2f}",f"{r['blade_massweighted_RMS_over_top']:.2f}",'整体水平弯曲' if r['mode']<3 else '叶片位移主导的耦合振型'] for r in rows[:4]];new.append(tab)
new.append(block('ml18-first-pair',f"第一、第二阶塔筒水平位移平方和分别有{100*rows[0]['tower_X_squared_amplitude_fraction']:.2f}%沿X向、{100*(1-rows[1]['tower_X_squared_amplitude_fraction']):.2f}%沿Z向，构成一对近频水平弯曲振型。何文[9]式（3.24）对两个水平向使用同一塔筒形状函数。采用相同35个高度位置比较，两阶主方向振型与该函数的MAC分别为{rows[0]['tower_shape_MAC_He_first']:.6f}和{rows[1]['tower_shape_MAC_He_first']:.6f}，最大归一化点差分别为{rows[0]['tower_shape_max_abs_diff_He']:.5f}和{rows[1]['tower_shape_max_abs_diff_He']:.5f}。"))
new.append(figblock('ml18-fig9','图2-9　原生第一对水平弯曲振型与文献形状函数对比','tower_first_pair.png'))
new.append(block('ml18-blade-modes',f"第三、第四阶的叶片质量加权振幅分别达到顶环的{rows[2]['blade_massweighted_RMS_over_top']:.2f}倍和{rows[3]['blade_massweighted_RMS_over_top']:.2f}倍，叶片占RNA平动二次型的比例为{100*rows[2]['blade_fraction_RNA_translational']:.2f}%和{100*rows[3]['blade_fraction_RNA_translational']:.2f}%。两阶塔顶环运动较小而叶片响应突出，因此属于叶片位移主导的整机耦合模态，不对应无柔性叶片塔架的第二对水平弯曲模态。"))
new.append(figblock('ml18-fig10','图2-10　前四阶振型中RNA各部件的平动惯性分布','RNA_partition_first4.png'))
mac4=next(r['tower_observation_MAC'] for r in beamrows if r['global_mode']==4 and r['beam_bending_order']==2)
new.append(block('ml18-pairing-result',f"对已归档140单元Euler–Bernoulli梁的质量、刚度矩阵重新提取前四阶弯曲模态，频率为{bf[0]:.5f}、{bf[1]:.5f}、{bf[2]:.5f}和{bf[3]:.5f} Hz。该梁采用塔顶集中质量、不含柔性叶片。仅在35个塔筒观测点计算时，详细模型第四阶与该梁第二弯曲模态的MAC仍可达到{mac4:.4f}，但其RNA运动以叶片为主。由此采用频率、塔筒方向和RNA部件参与的联合辨识方法，不单凭塔筒观测点的高MAC或全局阶号确定模态对应关系。"))
ch2=next(c for c in doc['chapters'] if c['id']=='02');idx=ch2['blocks'].index(by['adv31-modal-p2']);ch2['blocks'][idx+1:idx+1]=new;added.extend(b['id'] for b in new)
patch('adv31-modal-p2','表2-9相对差异按原始频率计算。何文[9]表3-4的各列对应不同模型的一阶塔体频率，而非同一模型的前四阶；其式（3.24）给出两水平向共用的第一弯曲形状。下文基于原生位移向量进一步辨识本模型前四阶的振型组成。')
patch('b0310','本章建立158 m混合塔筒有限元模型，完成初始平衡、静力柔度及模态特性的比较。原型复现模型一阶水平频率为0.13718 Hz，较文献数值0.1361 Hz偏差0.79%；低预压详细模型首频为0.15404 Hz，偏差13.18%。详细模型第一、第二阶分别以X、Z向整体弯曲为主，与文献第一弯曲形状的MAC均约0.9997；第三、第四阶为叶片位移主导的整机耦合模态。频率、振型方向及部件参与应结合使用，以区分模型质量表示、结构刚度及RNA柔性自由度的影响。')
ch3=next(c for c in doc['chapters'] if c['id']=='03');n3=[block('ml18-combination-head','3.6.3 代表工况矩阵与响应比较口径','h3'),block('ml18-combination-method','参照Ishihara等[32]对正常运行、停机过程和停驻状态的分别研究，本文将荷载强度与机组状态作为两个独立工况维度。IEC 61400-1:2019基础版第11.6节[70]的地震组合框架用于说明运行状态选择；既有确定性时程研究则保留风速、地震记录、起震时刻和方向的具体取值。表3-33统一各组研究的比较对象，不将额定以上风速、脱网过程和停机极端风视为同一载荷状态。'),block('ml18-load-cap','表3-33　风、地震及结构改进的代表工况组织','caption')]
b=block('ml18-load-table','','table');b['rows']=[['情景','风与运行状态','地震输入','比较目的']]+[[r['id'],r['wind']+'；'+r['state'],r['earthquake'],r['purpose']] for r in matrix];n3.append(b)
n3.append(block('ml18-strong-seismic','较强地震情景同时规定设计基本地震加速度、设防水准、场地类别、设计地震分组、阻尼比和目标谱有效周期范围。既有K2、K4表示原研究目标谱的倍率，其记录PGA由实际调幅结果确定；这两个倍率不直接替代7度、8度情景的完整地震参数。保持双水平分量的时标、相对幅值与相位关系，可在明确目标谱之后比较强度提高对整体和局部需求的影响。'))
n3.append(block('ml18-load-statistics','正常运行统计分别采用平均载荷、波动和峰值；脱网顺桨统计还记录控制事件时刻。结构对照在相同评价窗内先计算同步分量合量再取峰值，风、震独立峰值不直接相加。额定以上变桨能够降低平均推力，但不能据此排除湍流和停机瞬态的控制作用；停机工况还需明确桨距、制动与转速状态。'))
n3.append(block('ml18-improvement-window','原构造与改进构造采用相同外部输入，各自建立预应力和重力平衡态。组合分析从完整既有加载历程延续，或从包含位移、速度及材料状态的有效重启动状态继续；单独截取峰值附近荷载并令结构从静止起算，不作为同条件响应对照。法兰与相邻部件在共同时间和空间定义下比较，并同时保留各构造的全区域控制点。'))
idx=ch3['blocks'].index(by['b0642']);ch3['blocks'][idx:idx]=n3;added.extend(b['id'] for b in n3)
front=doc['chapters'][0];idx=front['blocks'].index(by['toc-b0642']);b=block('toc-ml18-combination-head','　　3.6.3 代表工况矩阵与响应比较口径');front['blocks'].insert(idx,b);added.append(b['id'])
patch('a18-iec-base','IEC 61400-1:2019基础版第11.6节[70]提出地震与运行荷载的组合评价，包括额定风速发电平均荷载、额定风速紧急停机荷载，以及无风和切出风速下空转或停机荷载。本文将该基础版框架与Ishihara等[32]的运行状态分析相对应，用于区分代表情景；本研究的确定性同时作用及扩展工况按表3-33单独定义。')
patch('v33-ch4-intro-body','本章分析风荷载、地震作用及组合作用下的混合塔筒动力响应，并考察预应力、阻尼和起震时刻的影响。采用第3.6.3节统一的模型、输入和评价时窗口径；表4-1对应已有两项单风、七项单震及十四项组合响应，高风速气动力和停机瞬态在第三章按其整机模型单独讨论。')
patch('s2-modal-spectrum','基于七波组既有5%阻尼RotD50平均谱，对详细整塔前四阶周期按相邻谱点线性插值，见表3-22。第3、4阶频段谱加速度高于第1、2阶，但其位移主要集中于叶片。评价塔筒或局部材料响应时，应同时采用相应激励参与因子与测点模态系数，谱加速度大小本身不等于该阶对塔筒响应的贡献。')
ch6=next(c for c in doc['chapters'] if c['id']=='06');refblocks=[dict(**block('ml18-ref70','[70] International Electrotechnical Commission. Wind energy generation systems—Part 1: Design requirements: IEC 61400-1:2019[S]. Geneva: IEC, 2019.'),source_urls=['https://webstore.iec.ch/en/publication/26423']),dict(**block('ml18-ref71','[71] DASSAULT SYSTÈMES. Abaqus 2025 Documentation: Variables associated with the natural modes of a model[EB/OL]. 2025[2026-12-18].'),source_urls=[references[2]['url']])]
idx=ch6['blocks'].index(by['v32-acknowledgments']);ch6['blocks'][idx:idx]=refblocks;added.extend(b['id'] for b in refblocks)
patch('b0795','（1）原型复现模型一阶水平弯曲频率与文献数值相差0.79%。低预压详细模型前两阶为X、Z向整体弯曲，频率分别为0.15404 Hz和0.15457 Hz，两阶主方向振型与文献第一弯曲形状的MAC均约0.9997；首频较文献值高13.18%。第三、第四阶的叶片占RNA平动惯性二次型比例分别为98.71%和99.74%，属于叶片位移主导的耦合模态。完整机组与简化塔架的比较须按振型组成配对，不能仅按全局阶号对应。')
oldids={b['id'] for c in old['chapters'] for b in c['blocks']};assert not oldids.intersection(added)
allids=[b['id'] for c in doc['chapters'] for b in c['blocks']];assert len(allids)==len(set(allids))
for oc,nc in zip(old['chapters'],doc['chapters']):
    nd={b['id']:b for b in nc['blocks']}
    for b in oc['blocks']:
        for k in ('rows','equation_latex','figure_asset'):assert b.get(k)==nd[b['id']].get(k),(b['id'],k)
doc['online_revision']['date']='2026-12-18';doc['online_revision']['modal_loads_20261218']=dict(parent_commit=SRC,parent_manuscript_sha256=hashlib.sha256(raw).hexdigest(),added_block_ids=added,changed_text_ids=[x['id'] for x in changes],receipt=str(OUT/'receipt.json'),solver_invoked=False,scope='Native first-four mode identification and direction/observation-aware comparisons; research case matrix; existing results reused')
dump(MP,doc);dump(OUT/'changed_blocks.json',changes);dump(OUT/'new_blocks.json',new+n3+refblocks)
q=Path('scripts/check-issue52-evidence-repair.cjs');s=q.read_text()
a='const approvedAdded=new Set(';assert s.count(a)==1;s=s.replace(a,'const modalLoads=manuscript.online_revision.modal_loads_20261218;\nconst approvedAdded=new Set(')
a='...(inner?.added_block_ids||[])';assert s.count(a)==1;s=s.replace(a,a+',...(modalLoads?.added_block_ids||[])')
a='if(inner?.added_block_ids.includes(b.id))';assert s.count(a)==1;s=s.replace(a,'if(modalLoads?.added_block_ids.includes(b.id)){assert.equal(b.evidence_scope.source_commit,modalLoads.parent_commit);}else '+a)
s+='\nconst ml=j(modalLoads.receipt);assert.equal(ml.modes,30);assert.equal(ml.RNA_mass_points,155);assert.equal(ml.first_four.length,4);assert.ok(ml.first_four[2].blade_fraction_RNA_translational>.98);assert.ok(by("ml18-table").rows.length===5);console.log("MODAL_LOADS_REUSE_PASS");\n';q.write_text(s)
g=Path('research/wind-tower/governance/ADVISOR_18_REQUIREMENTS_20261215.md');s=g.read_text();replacement='|04 前四阶模态验证|M03|2.5.2|原生35环位移及155个RNA节点完成前四阶辨识；前两阶X/Z弯曲与何文MAC约0.9997，3/4阶叶片主导；完成独立梁观测空间MAC对照|何文未提供完整机组3/4阶独立参考；正式模型状态差异继续说明|已完成前四阶组成辨识及可比振型对照|频率、方向和部件参与联合配对|';s,n=re.subn(r'^\|04 .*\|$',replacement,s,flags=re.M);assert n==1
replacement='|07 荷载组合依据|M07|3.6.3、4.2|按IEC2019基础版与Ishihara2024区分运行、脱网和停机；表3-33明确既有/扩展情景、方向与同窗比较|代表性扩展结构响应及改进组合对照|工况组织与比较口径已明确|运行状态、完整初态及同步响应|';s,n=re.subn(r'^\|07 .*\|$',replacement,s,flags=re.M);assert n==1;g.write_text(s)
(OUT/'README.md').write_text(f'''# 前四阶振型辨识与荷载工况整理

本轮基于固定主分支{SRC}，复用30阶×35塔段顶环、30阶×155个RNA质量节点原生位移及140单元梁的原矩阵。没有调用Abaqus、OpenFAST或重新扫描ODB。

## 实际发现

第一、第二阶为X/Z整体弯曲，与何文式3.24的观测点MAC分别为{rows[0]['tower_shape_MAC_He_first']:.8f}、{rows[1]['tower_shape_MAC_He_first']:.8f}。第三、第四阶叶片占RNA平动二次型比例为{100*rows[2]['blade_fraction_RNA_translational']:.4f}%、{100*rows[3]['blade_fraction_RNA_translational']:.4f}%，叶片质量加权RMS为顶环的{rows[2]['blade_massweighted_RMS_over_top']:.4f}、{rows[3]['blade_massweighted_RMS_over_top']:.4f}倍。此占比不是全结构有效模态质量，也未包含转动惯量。第四阶只在塔筒点与独立梁二阶比较时MAC达到{mac4:.6f}，但完整振型为叶片位移主导，说明只看塔筒MAC会漏掉部件差别。

何文原PDF第33/35/36/47页已按原页检查：表3-4为不同模型的一阶频率，不是四阶表；式3.24对两水平向使用同一形状。独立梁频率由归档矩阵求得，不进行频率拟合。

## 本轮论文增量

第二章加入表2-10、图2-9/2-10、式2-7及量化解释；第三章新增3.6.3和表3-33；同步目录、第四章输入说明和第六章结论。既有数值表与原始场图均未更改。源数据和派生CSV、脚本可复算。

## 文献与版本

方法来自Ishihara等2024年原文第3/4页的同方向频率/振型对照与运行状态区分；未复制其2.4 MW参数到本模型。IEC官方当前版本已至2019+AMD1:2025、2026-11勘误；本次具体条款解释明确引用2019基础版。ARESCA公开FDIS中的1.8/6.7只作版本线索，不将草案等同最终条文或把已有均匀风试算冒称相应DLC。详见reference_sources.json。

下一步利用既有正式模态ODB补齐原生首四阶截图及方向参与数据可由Codex只读完成；本轮未派发重新求解。较强地震和高风速结构响应按表3-33与既有基准配对推进，不重跑已完成的36组整机风工况和内环纯震/静力对照。
''',encoding='utf-8')
dump(OUT/'publication.json',dict(manuscript_sha256=sha(MP),added_block_ids=added,changed_text_ids=[x['id'] for x in changes],source_commit=SRC,figures=[dict(path=str(p),sha256=sha(p)) for p in FIG.glob('*')]))
print('MODAL_LOADS_ANALYSIS_PASS',json.dumps(dict(first4=rows[:4],beam_eigen_residual=float(residual),new_blocks=len(added),modified_text=len(changes),manuscript_sha256=sha(MP)),ensure_ascii=False))
