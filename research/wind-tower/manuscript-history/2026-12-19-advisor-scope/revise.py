"""Apply to the thesis editor JSON at 255a8f9. Arguments: input JSON, output JSON. Run from the manuscript-history/2026-12-19-advisor-scope directory."""
from pathlib import Path as P
from copy import deepcopy as cp
import json,sys,re,hashlib,collections
sys.path[:0]=['loads','global']
from chapter3 import apply as load_edit
from revise_global import apply as overall_edit
raw=P(sys.argv[1]).read_bytes()
m=json.loads(raw.decode('utf-8-sig'))
C=m['chapters']
assert sum(len(c['blocks']) for c in C)==1025
old={p['id']:cp(p) for c in C for p in c['blocks']}
prefix='./thesis-figures/V31-R52-06/'
def fig(id,t,fn):
 return dict(kind='figure',text=t,id='reset-'+id,style='Normal',has_media=True,has_math=False,figure_asset=prefix+fn)
def block(k,s,kind='text'):
 return dict(kind=kind,text=s,id='reset-'+k,style=dict(h2='论文一级标题',h3='论文二级标题').get(kind,'Normal'),has_media=False,has_math=False)
def setn(j,v):b[j]['text']=v
def append(j,v):b[j]['text']+=v
b=C[0]['blocks'];cn,en=P("abstract.txt").read_text('utf-8-sig').strip().split('@@')
setn(0,'匿名审阅稿');setn(5,cn.strip());setn(8,en.strip())
b=C[1]['blocks']
b[3]['figure_asset']=prefix+'capacity.png'
setn(16,'高塔的整体位移与局部应变对预应力的敏感程度可能不同。Kenna[17]在混合塔筒研究中发现，预应力对塔顶受迫响应的影响较小，而局部单元的主方向应变变化更明显。Li等[3]和李泽宇[18]采用不同尺度的试验或数值模型考察塔筒性能。本文分别采用环平均位移、截面内力和积分点应力，以保留不同空间尺度上的响应差异。')
setn(37,'已有研究分别给出了混合塔筒低阶动力特征、运行状态下的荷载和过渡构造局部响应[3,5,17,28,30,32,34]。将上述方法用于158 m参考塔筒时，仍需解决三个相互关联的问题。')
setn(38,'（1）模型间的振型对应。保留柔性叶片后，叶片模态可能排在塔筒高阶弯曲模态之前。单凭一阶频率接近或塔身测点振型相似，难以判断整机动力特性是否一致。')
setn(39,'（2）组合效应沿高程的变化。风轮力和塔身惯性力的空间分布不同，两类响应峰值又未必同时出现。需在同一结构状态和相同时间窗内，检验塔顶位移、塔底弯矩与钢混过渡处的截面需求是否由同一工况控制。')
setn(40,'（3）静力初态对构造评价的影响。预应力与自重已使过渡法兰受弯。若只比较动力应力增量或改进前的单一控制点，可能漏掉其他位置的高应力，也难以判断板厚变化对名义屈服裕度的影响。')
setn(46,'（4）分离法兰的预压及重力初态和动力扰动，按板厚路径辨别膜力、弯曲和局部应力。对原构造与内环加厚构造分别进行三类荷载对照，从应力重分布、厚度对应强度和附加质量评价改进效果。')
setn(48,'图1-4给出本文技术路线。第二章确定模型的适用范围，第三章给出风荷载、双水平地震动及同步输入方式。第四章筛选控制工况并沿塔高追踪内力和应力。第五章从混凝土顶段及钢塔首段的作用出发，研究法兰传力和构造改进。第六章归纳各指标的控制条件及结论的适用范围。')
b[49]['figure_asset']=prefix+'route.png'
b=C[2]['blocks']
b[6]['rows'][3]=['RNA等效模型','R57质量点合计676 727.234 kg；早期分布质量梁模型676 723.996 kg；OpenFAST等效676 753.238 kg','第2.4.3节及第3.4.5节']
setn(52,'详细整机模型以三支叶片的150个B31梁单元描述柔性骨架，采用质量点和转动惯量表示风轮—机舱组件（RNA）的惯性。R57原生模态导出的153个叶片质量点和轮毂、机舱两个质量点合计676 727.234 kg。模态分析中叶片方位固定，叶片运动由振型位移给出。运行时旋转产生的气动力在第三章计算，再作为已知荷载传给结构。')
setn(53,'第3.4.5节另以早期分布质量梁模型检查气动荷载传递中两侧的惯性表示。该模型与OpenFAST等效RNA的质量分别为676 723.996和676 753.238 kg，相对差约0.00432%，质心间距为0.535907 m，质心惯量矩阵相对差约3.488%。这一对照与R57的质量点求和对应不同的质量离散方法。')
append(55,'R4原构造及内环加厚模型将30道混凝土节间接缝和5处其余连接均设为绑定。塔底混凝土与预应力筋下端固定，Y轴竖直，X、Z为水平轴。该模型可比较变形及法兰的局部应力需求，不能反映已绑定接缝的开闭或错动。')
setn(95,'何泽瑜[9]第25页表3-4中，自由衰减行分别给出8自由度模型、OpenFAST模型、Abaqus模型与非线性混合模型的一阶频率。其中0.1361 Hz来自Abaqus数值模拟。第36页表4-1比较不同混合模型，也未列出相同构型的第二至四阶频率。表2-9保留缺项，避免将不同模型或其他塔筒的频率按阶次配对。')
setn(98,'计算频率显示至小数点后四位，保留第一对相近频率的差别，并与文献Abaqus结果的列示精度一致。相对偏差、周期和转速均由舍入前的数值计算。显示位数不代表现场测量精度。')
setn(127,'第四章以BF8筛选工况，用R4及IR120整塔模态结果复核具体荷载下的时程和沿高分布。第五章保持原改各自独立的预压与重力平衡态，对照过渡法兰的应力分布。局部接缝和材料初态计算用于解释边界与本构假设的影响。')
b[130:130]=[
 block('m-proj','图2-12将35个塔段顶环的水平平均位移与153个叶片质量点的三分量位移投影到同一竖直面。横轴取X减Z后除以根号2，纵轴为高程。塔筒只显示环中心的水平移动，各阶按RNA节点最大位移分别放大。虚线为初始位置，连线反映观测点运动。'),
 fig('m-fit','图2-12　R57整机前四阶振型的塔筒顶环及叶片质量点投影','R57_observations.png'),
 block('m-r4','为核实第五章原构造的线性化状态，图2-13另列R4预压及重力平衡后的整机振型。前四阶频率为0.1492、0.1497、0.5257和0.5745 Hz。图中Y轴竖直，细线表示未变形构形，色标表示各阶归一方式下的位移模。前两阶塔身有明显横向变形，第三、第四阶主要为叶片弯曲。两种模型的振型特征相近，但接缝条件与预压水平不同，不能将这组图当作图2-12的原始场或当成独立实测验证。'),
 fig('m-odb','图2-13　R4原构造前四阶整机振型（Abaqus/Viewer，模态位移模，分阶放大）','R4_modes.png')]
b=C[3]['blocks']=load_edit(C[3]['blocks'])
next(v for v in b if v.get('figure_asset') and v['text'].startswith('图3-17'))['figure_asset']=prefix+'blade.png'
b=C[4]['blocks']=overall_edit(C[4]['blocks'])
pos=next(i for i,v in enumerate(b) if v.get('text','').startswith('4.6.6 '))
b[pos:pos]=[
 block('levels','为分离同一烈度下的地震水准效应，取7度、设计基本地震加速度0.10g、Ⅱ类场地第一组，保留等位移延拓和1%结构阻尼。按多遇、设防和罕遇三个水准的首阶谱值，将EQ07两水平分量分别统一调至原记录的0.68400、1.96649和4.41755倍。在线性降阶模型内，与同一11.4 m/s极端湍流响应逐点合成。30～278.995 s内，三水准纯震位移峰值分别为0.2428、0.6981和1.5683 m，绝对加速度峰值为0.3106、0.8930和2.0060 m/s²。对应组合峰值为1.8267、1.8565和2.1349 m及0.9325、1.1527和2.1997 m/s²。'),
 block('levels-time','组合位移峰时依次为61.145、228.850和124.985 s。多遇情景峰时地震位移合量仅7.84 μm，故组合位移与表4-12中6度设防情景在四位小数下相同。罕遇情景峰时风与地震分量的模分别为1.3053和0.8539 m，两向量点积为正，合量为2.1349 m。前两水准在0.35 s处的谱值仅达目标的36.47%，罕遇水准在0.40 s处为40.38%。该对照反映单条记录长周期强度与相位的影响，不能代替目标频带内的多记录验证。')]
b=C[5]['blocks']
setn(9,'第4.6.7节的IR120同窗比较表明，叠加EQ04后，0.455 m处混凝土截面的近似弯矩峰值由294.49降至288.87 MN·m，109.55 m处却由80.36增至84.69 MN·m，且钢塔首段的轴向扰动应力绝对峰值提高4.28%。在相同输入下，不同高度截面的受力变化方向并不一致。为解释过渡区的局部需求，以下先分析原构造的钢塔壁与法兰，再比较内环厚度改变后的受力分布。')
setn(12,'选取正常湍流风、EQ04双水平地震动及二者组合作用，提取原构造三种模态动力步中相对于平衡态的应力扰动。单风与组合记录为600 s，纯震为79.995 s。表5-1给出各记录内约1 s间隔保存帧的包络，图5-3另在相同地震相位比较。节点外推云图用于辨认应力分布，极值取积分点结果。第5.4节评价构造改进时，单风及组合另按原改共同的前110 s取值。')
setn(104,'IR120使原控制区的应力下降，法兰增重1.224 t。继续增厚至140 mm时，原控制区的应力进一步下降，但纯震全法兰峰值较IR120高约0.25 MPa，且额外增重约1.23 t。综合原控制区、全法兰峰值和用钢量，选取IR120进行三类荷载对照。')
setn(105,'5.4.5 三类作用下的改进效果与控制位置迁移')
b[111]['rows'][2][0]='纯震EQ04（0～79.995 s）'
setn(112,'按保存时刻逐对比较，单风111帧、纯震81帧和组合111帧中，IR120的全法兰最大等效应力均小于原构造。两种构造的单风峰值分别出现在56和57 s，纯震分别出现在28和43 s，组合均出现在57 s。表5-13按同一时间窗内的各自峰值计算降幅，未限定改进后仍由原时刻或原材料点控制。')
setn(117,'在图5-11的单风和组合记录中，IR120各有104个保存帧的全法兰最大等效应力超过295 MPa，纯震81帧中未超过该值。帧数仅描述离散采样。由100 mm增厚至120 mm，内环单位宽度弹性弯曲刚度提高72.8%，但相应毛坯的名义屈服强度从315降至295 MPa，降低6.35%。因此组合应力峰值虽降低6.74%，应力比从1.0904降至1.0858，相对降幅仅0.417%。该比值用于比较材料需求，未包含工程设计强度及分项系数。')
setn(118,'5.5.1 法兰受弯与局部压剪风险')
setn(122,'毛坯分档会改变固定需求下的应力比。100 mm成品若由大于100 mm且不超过150 mm的Q420N毛坯加工，按340 MPa得到的组合应力比为1.0102。相同几何方案的判断随名义厚度和材料参数变化，因而仅以表5-14替换分母无法说明结构的弹塑性响应。')
setn(123,'5.5.2 接缝开闭与初始损伤的影响')
setn(136,'5.5.3 材料初态与动力分析的区别')
setn(145,'5.6 本章小结')
setn(146,'过渡法兰上部外缘承受较大的动力扰动，而内侧承压带在预压及自重作用下已形成径向弯曲。将两者按材料点重建后，控制位置与单看扰动所得的位置不同。原构造20 s直接动力试算中可观察到选定外缘积分点的塑性增长。模态动力分析则用于比较线性化需求，两类证据应分别解释。\n内环由100加厚至120 mm后，单风、纯震和组合的全法兰保存帧峰值依次降低6.85%、7.72%和6.74%。控制区域移向锚固圈。继续增厚至140 mm未进一步降低纯震全区峰值。IR120的组合应力比仅改善0.417%，外缘峰值上升5.67%。该方案的主要作用是缓解内侧弯曲并改变应力分布，不能据以认定法兰各处均有足够强度。')
b[124:136]=[b[124],b[125],b[126],b[127],b[128],b[129],b[130],b[131],block('cut','将局部模型下切面下移一节后，预压末最大拉伸损伤由0.748923变为0.749904，仍在顶节上端附近。另一整塔诊断模型取消局部端面指定位移，在顶端两节采用混凝土损伤塑性本构，并保留两节间的摩擦接触。预压步在伪时间0.312711后中止，既未完成初态平衡，也未进入动力加载。该分支不能确定开裂荷载或地震破坏次序。'),b[134],block('joint-meaning','图5-12所示拉伸损伤在施加地震选帧位移前已经出现。受弯时，若接缝局部法向压应力消失，接缝可能张开，随后摩擦抗力也会下降。判定滑移需同时考察接触压力、切向牵引及相对位移历程。两个选帧的无正开口结果不足以排除中间过程的张开或滑移。')]
b[118:119]=[block('risk','5.5 可能破坏形式与模型适用范围','h2'),b[118],
 block('risks','钢塔壁下方、承压内缘和预应力筋上端对应三条不同的传力路径。钢塔壁将随高度积累的弯矩传入法兰外缘，外缘板厚方向的剪应力梯度较大。预应力筋与混凝土承压内缘间约235 mm的径向距离使内伸板受弯。加厚后原内侧路径的曲率需求降低，控制位置转向离散集中力输入附近。'),
 block('e-limit','据此可区分两类钢材风险。内伸板厚度方向的径向应力变号，表面可能先出现弯曲屈服。钢壁下方及集中力传入区还受局部压应力与剪应力共同作用，可能产生局部塑性。表5-7给出前者以外的直接动力材料点证据，其中6734号单元第7积分点等效塑性应变增加0.027759。该局部增量不代表贯穿屈服，也不能外推为锚具压溃、焊缝断裂或结构倒塌。以更高名义强度作为辅助对照，可检验仅靠改变屈服参数是否足以解释初态差异。')]

b=C[6]['blocks']
setn(1,'本文以158 m混合塔筒及10 MW参考风力机为对象，分别考察结构动力特征、风与地震荷载输入、沿高响应和过渡法兰的局部受力。')
setn(3,'（1）塔身振型相近不保证整机模态逐阶对应。原型复现模型一阶频率与文献数值相差0.79%，低预压详细整机的一阶频率则高13.18%。详细模型前两阶为整体水平弯曲，频率为0.1540和0.1546 Hz，第三、第四阶以叶片运动为主，频率为0.5269和0.5723 Hz。只用塔身观测点比较，第四阶与独立梁第二弯曲模态的MAC达到0.9235，但叶片占RNA平动质量二次型的99.74%。部件运动提供了阶次与塔身形状以外的判别依据。')
setn(4,'（2）组合效应取决于控制指标和输入相位。在14项基准组合中，极端湍流与EQ05组合控制位移及筋束拉应力增量，与EQ04组合控制绝对加速度。固定7度、Ⅱ类场地第一组及1%结构阻尼，对EQ07按首阶谱值匹配时，多遇、设防及罕遇三种情景的组合位移峰值依次为1.8267、1.8565和2.1349 m。重现期及考察期内超越概率用于描述代表工况，实际时程保留两方向的符号与相位。特征周期附近的谱值仍低于目标，不能据此确定工程场址的抗震性能。')
setn(5,'（3）高塔的整体变形与不同截面的内力需求并不同步。原构造的22 m/s正常湍流样本较11.4 m/s样本位移低22.34%、绝对加速度高29.38%，该结果同时受输入样本和荷载映射影响。IR120的额定风速正常湍流与EQ04组合下，160 m参考点位移和塔底弯矩较同窗单风分别降低1.25%和2.29%，绝对加速度和水平合反力分别提高16.93%和10.95%。在80个共同整秒场中，109.55 m混凝土截面的近似弯矩峰值与钢塔首段的轴向扰动应力绝对峰值分别提高5.39%和4.28%。塔底弯矩减小的同时，结合部附近的需求仍可能增加。')
setn(6,'（4）过渡法兰的动力扰动峰值位于外缘，叠加初态应力张量后，原构造的控制位置转至内侧承压带。组合57 s时原控制路径上表面径向弯曲应力为362.18 MPa，其中311.65 MPa来自初态。内环由100加厚至120 mm后，单风、纯震及组合的全法兰重建等效应力峰值分别下降6.85%、7.72%及6.74%，三组共303对保存帧的全区峰值均降低。控制位置移至锚固圈，组合外缘峰值反增5.67%。考虑板厚分档后，组合名义应力比从1.0904降至1.0858，改善0.417%。继续加厚至140 mm未进一步降低纯震全法兰峰值。')
setn(7,'（5）内伸板受弯屈服及局部压剪作用下的塑性发展是应关注的潜在形式。原构造20 s直接动力试算中，选定材料点出现塑性增长。改进对照中的模态扰动则未更新塑性变量。两节混凝土局部模型在施加地震选帧位移前已有拉伸损伤，结果受端面条件及网格影响。不能由上述重建应力、初始损伤或计算中止推定实际地震破坏。')
setn(9,'本研究在固定基础和给定气动外力下比较响应。若取得相同构型的运行模态测量，可结合塔筒与叶片测点检验高阶模态对应关系，并研究运行转速和气动阻尼的影响。代表地震情景仍受记录池和长周期谱形制约，后续宜结合场地资料，选取同时覆盖塔身及叶片主要频带的记录组。对于过渡连接区，可通过局部试验或有实测初态约束的非线性分析，核实内环加厚后的实际应力重分布。')
setn(68,'[58] OpenFAST Developers. OpenFAST Documentation v3.5.3[EB/OL]. (2024-05-13)[2026-12-19]. https://openfast.readthedocs.io/en/v3.5.3/.')
assert b[-1]['text']=='致谢'
b.pop()
b.extend(block('ref'+str(i),v) for i,v in enumerate(json.loads(P('loads/references.json').read_text('utf-8-sig')),72))
# Order bibliography by first appearance in the revised text and tables.
import csv
b=C[3]['blocks']
a=next(x for x in b if x['id']=='v7-0317-00')
a['text']='风切变指数随地点与时间变化[47]。参考Ma等[21]和Jourdier[22]的两高度幂律方法，按小时将ERA5水平风速外推至研究机组轮毂高度。10 m和100 m高度的水平风速分别为'
a=next(x for x in C[5]['blocks'] if x['id']=='total17-hotspot-distinction')
a['text']='表5-3保留另一个由循环应力幅选出的比较位置，即6649号单元的10105号节点。循环幅值、瞬时动力扰动和重建总应力所对应的控制位置不同。后文沿板厚选取路径时分别跟踪这些位置，并在相同材料点比较各应力分量。'
a=next(x for x in C[5]['blocks'] if x['id']=='reset-e-limit')
a['text']=a['text'].replace('表5-7给出前者以外的直接动力材料点证据，其中','表5-7所列外缘材料点在直接动力试算中出现塑性发展，其中')
order={}
def convert(g):
 a=[int(x) for x in g[1].split(',')]
 for n in a:
  assert n in range(1,79)
  if n not in order:order[n]=len(order)+1
 return '['+','.join(str(t) for t in sorted(order[n] for n in a))+']'
def ren(s):
 return re.sub(r'\[([0-9]+(?:,[0-9]+)*)\]',convert,s)
for ch in C[1:6]:
 for a in ch['blocks']:
  if a.get('text'):a['text']=ren(a['text'])
  if a.get('rows'):a['rows']=[[ren(x) if type(x)==str else x for x in xs] for xs in a['rows']]
assert len(order)==78 and order[9]==9
ref=C[6]['blocks'][11:];assert len(ref)==78
newrefs=[]
with P(sys.argv[2]).with_name('reference_map.csv').open('w',encoding='utf-8-sig',newline='') as z:
 w=csv.writer(z);w.writerow(['旧编号（含增补72至78）','本版首次出现编号','文献'])
 for n,idx in order.items():
  a=ref[n-1];assert a['text'].startswith('[%d] '%n)
  a['text']=a['text'].replace('[%d] '%n,'[%d] '%idx,1)
  w.writerow([n,idx,a['text']]);newrefs.append(a)
C[6]['blocks'][11:]=newrefs

C[0]['blocks'][11:]=[dict(id=f'toc-reset-{i:03}',kind='text',style='Normal',text='　'*(int(a['kind'][1])-1)+a['text'],has_math=False,has_media=False) for i,a in enumerate([a for c in C[1:] for a in c['blocks'] if a['kind'].startswith('h')],1)]
m['online_revision']=dict(version='V31-R52-06',date='2026-12-19',base_commit='255a8f9c5ab4187ac61144dfd511aadcf413a33a',base_sha256=hashlib.sha256(raw).hexdigest(),scope='基于六章研究问题逐章修订。补充原生振型、同烈度分水准和同窗沿高结果，继承三类构造复算。')
m['publication_state']=dict(status='anonymous_research_review',current_text='editor-data/manuscript-advisor-v31.json',historical_downloads_are_current=False,label_zh='匿名审阅稿 V31-R52-06，原生模型与代表工况的研究结论。正式提交前须完成师生核定。',evidence='research/wind-tower/manuscript-history/2026-12-19-advisor-scope')
new={a['id']:a for c in C for a in c['blocks']}
assert len(new)==sum(len(c['blocks']) for c in C)
assert [(id,a['equation_latex']) for id,a in old.items() if a.get('equation_latex')]==[(id,a['equation_latex']) for id,a in new.items() if a.get('equation_latex')]
for c in C[1:6]:
 for k,p in [('figure','图'),('caption','表')]:
  ids=[int(v[1]) for a in c['blocks'] if a['kind']==k or (k=='figure' and a.get('figure_asset')) for v in re.findall('^'+p+r'(\d+)-(\d+)',a.get('text',''))]
  if ids!=list(range(1,len(ids)+1)):print(c['title'],p,ids)
dest=P(sys.argv[2]);dest.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n','utf8',newline='\n')
z=dict(sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),blocks=len(new),figures=sum(bool(a.get('figure_asset')) for a in new.values()),tables=sum(a['kind']=='table' for a in new.values()),equations=sum(bool(a.get('equation_latex')) for a in new.values()),abstract=len(cn.strip()),modified=[q for q in new if q in old and old[q]!=new[q]],added=[q for q in new if q not in old],removed=[q for q in old if q not in new])
dest.with_name('revision.json').write_text(json.dumps(z,ensure_ascii=False,indent=2),'utf8')
print({k:len(v) if isinstance(v,list) else v for k,v in z.items()})
