from pathlib import Path as P
import json, re, hashlib, sys
from decimal import Decimal,ROUND_HALF_UP
src=P(sys.argv[1] if len(sys.argv)>1 else '../repo/public/thesis-studio/editor-data/manuscript-advisor-v31.json')
o=P('publish');o.mkdir(exist_ok=True)
m=json.loads(src.read_text('utf8'))
cs=[c['blocks'] for c in m['chapters']]
bs={b['id']:b for c in cs for b in c}
assert len(bs)==947
v='V31-R52-04'
raw={}
def freq(key,numbers):
 b=bs[key]; src=b.get('rows',b.get('text'))
 raw[key]=dict(source=src,Hz={s:str(Decimal(s).quantize(Decimal('.0001'),rounding=ROUND_HALF_UP)) for s in numbers.split()})
 s=json.dumps(src,ensure_ascii=False)
 for n,x in raw[key]['Hz'].items():
  assert n in s
  s=s.replace(n,x)
 b['rows' if 'rows' in b else 'text']=json.loads(s)
def settext(k,t):bs[k]['text']=t
def extra(target,k,t,kind='text',rows=None):
 c=next(c for c in cs if bs[target] in c)
 b=dict(id='r52-'+k,kind=kind,style='Normal',text=t,has_math=False,has_media=False)
 if rows:b['rows']=rows
 c.insert(c.index(bs[target]),b)
def table(target,k,caption,rows):
 extra(target,k+'-cap',caption,'caption')
 extra(target,k+'-tab','','table',rows)
for k in ['b0228','b0233','b0235']:freq(k,'0.13718')
freq('b0286','0.13883184 0.74848855')
freq('b0243','0.13883 0.13941 0.71254 0.74849')
for k in ['v32b-native-modal','b0795']:freq(k,'0.15404 0.15457')
freq('adv31-modal-p2','0.15404 0.15457 0.52687 0.57229')
freq('ml18-pairing-result','0.17121 0.93541 2.78361 5.97992')
freq('s2-rotor','0.15404')
freq('s3-beam-evidence','0.17121 0.16431')
freq('s3-beam-fit','0.135709 0.137102')
freq('b0310','0.13718 0.15404')
freq('b0451','0.13513 0.13568 0.70700 0.74218')
freq('eq-r10-015','0.16059')
freq('ir17-modal-result','0.14917 0.14969 0.52572 0.57454 0.14916 0.14967 0.57451 0.14914 0.14965 0.57448')
settext('adv31-modal-p2','何文[9]表3-4各列给出不同模型的塔体一阶频率，不能据其列序推算同一模型的第二至第四阶频率。本文统一将计算模态频率显示至小数点后四位。偏差、周期、阻尼系数及交会转速均采用未舍入的归档值计算。显示位数不代表实测精度。下文依据原生位移向量及部件运动特征辨识前四阶振型。')
settext('ir17-modal-result','平衡后，原构造的前四阶频率依次为0.1492、0.1497、0.5257和0.5745 Hz。IR120在四位小数下与原构造相同，IR140依次为0.1491、0.1497、0.5257和0.5745 Hz。按归档原值逐阶比较，两种方案的最大相对变化分别为0.013%和0.027%。局部加厚对低阶频率影响较小。')
settext('b0237','图2-6　一阶水平弯曲频率对比（图中保留原始精度，文献编号按本文[9]）')
bs['b0237']['figure_caption_match']=bs['b0237']['text']
for k in ('b0286','b0310','b0795','v32b-native-modal'):
 settext(k,bs[k]['text'].replace('；','。'))
settext('eq-r10-015',bs['eq-r10-015']['text'].replace('6.2270 s','6.2271 s'))
settext('b0139','以10 MW参考风力机与158 m钢—预应力混凝土混合塔筒为对象，采用随机风场、整机气动荷载及双水平地震动，研究动力响应与过渡法兰局部受力。基准30阶降阶模型中，极端湍流叠加CACS地震动使同窗水平相对位移峰值由1.8267 m增至1.9180 m，叠加PFAS地震动使绝对加速度峰值由0.9325 m/s²增至1.0448 m/s²。原构造前110 s内，22 m/s正常湍流样本较11.4 m/s样本的参考点位移峰值低22.34%，绝对加速度峰值高29.38%，两者的荷载映射与时序不同。内环由100 mm加厚至120 mm后，单风、纯震及组合工况的全法兰重建应力峰值分别降低6.85%、7.72%和6.74%，热点转移至锚固圈。考虑毛坯厚度对应的名义屈服强度后，单风及组合的峰值应力比仅降低0.535%和0.417%。按既有需求筛查，100 mm与120 mm毛坯的Q420N组合应力比分别为0.9541和0.9421。局部接缝模型在预压步已出现拉伸损伤，不能将初损伤归因于地震。代表场地长周期研究显示，现有记录的首阶谱值与全频段匹配仍有差距。材料与构造改进尚需在可信初始平衡下开展弹塑性验证。')
settext('b0142','This study examines the response of a 10 MW reference turbine on a 158 m hybrid steel and prestressed concrete tower under wind and earthquake loading. In the baseline 30-mode analysis, adding the CACS record to extreme turbulence increased peak horizontal relative displacement from 1.8267 to 1.9180 m. The PFAS record increased peak absolute acceleration from 0.9325 to 1.0448 m/s². Over the first 110 s, the 22 m/s normal-turbulence case had 22.34% lower peak displacement and 29.38% higher peak absolute acceleration at the reference point than the 11.4 m/s case. The two load histories and their spatial mappings differed. Thickening the inner flange ring from 100 to 120 mm reduced the sampled peak stresses across the flange by 6.85% under wind, 7.72% under earthquake loading and 6.74% under combined loading. The critical location shifted to the anchorage ring. With thickness-dependent nominal yield strengths, the stress ratios fell by only 0.535% under wind and 0.417% under combined loading. At fixed demand, Q420N plate gave combined ratios of 0.9541 and 0.9421 for nominal stock thicknesses of 100 and 120 mm. Tensile damage appeared during prestressing in the local joint models, before the earthquake displacements were applied. A representative site study found that matching the first-mode ordinate left substantial spectral discrepancies at other periods. The proposed material and geometry changes require elastoplastic verification from credible initial equilibrium states.')
extra('b0642','site','参照GB 55002—2021表4.2.2[65]与GB/T 50011—2010（2024年版）第5.1.4、5.1.5条[63]，假定Ⅱ类场地、设计地震第一组，并分别选取6、7、8度的一档设计基本地震加速度。表3-34按行区分设防烈度，按列区分多遇、设防、罕遇水准。目标谱阻尼比取5%，多遇及设防的特征周期取0.35 s，罕遇取0.40 s。该参数组用于代表场地研究，嘉鱼工程场址及风机专用设计条件尚待核实。')
table('b0642','site','表3-34　代表场地不同烈度与水准的水平地震影响系数最大值',[['设防烈度','设计基本加速度','多遇','设防','罕遇'],['6度','0.05g','0.04','0.12','0.28'],['7度','0.10g','0.08','0.23','0.50'],['8度','0.20g','0.16','0.45','0.90']])
extra('b0642','period','设计预压降阶模型BF8的首阶周期为6.2271 s，超出常规谱的6 s范围。仅为研究长周期假设的影响，取6 s处谱加速度乘以(6 s/T)²或6 s/T，分别按等位移或等速度延拓至长周期。7度罕遇条件下，两条目标谱在首阶周期的谱加速度为0.70550和0.73219 m/s²。将七条原记录均调至研究上限5倍，首阶平均谱值仅达等位移目标的48.21%。')
extra('b0642','record','选取双水平记录EQ07，按原始记录的4.41755及4.58472倍分别匹配上述首阶谱值。特征周期处仅达相应目标的40.38%和41.90%，故该记录用于首阶敏感性分析。与11.4 m/s极端湍流（1ETM）组合时，保持风荷载前史并于第30 s起震，取30～278.995 s同步合成响应。结构模态阻尼比取1%及2%，与输入谱的5%阻尼比分别处理。')
settext('v8r5-summary-1',bs['v8r5-summary-1']['text'].split('隔离RNA')[0]+'代表场地九组参数明确区分烈度和地震水准。第4章分别讨论研究谱、单周期匹配记录以及22 m/s样本的结构响应。')
settext('native18-3','原构造的两个正常湍流样本均取0～110 s。按0.005 s间隔计算160 m参考点水平合量，11.4 m/s和22 m/s下的位移峰值分别为1.9757和1.5343 m，绝对加速度峰值分别为0.6883和0.8906 m/s²。高风速样本位移峰值低22.34%，绝对加速度峰值高29.38%，两项峰值分别出现于61.430和108.350 s。该样本的基底水平剪力及倾覆弯矩峰值分别为1.926 MN和211.748 MN·m。')
extra('v25-ch4-summary-title','wind','另按约1 s间隔的保存帧，对158 m塔顶环各节点位移分量先平均再合成，两个样本的峰值依次为1.8997和1.4643 m。顶环与参考点的高程和采样间隔均有差异。两个样本的气动荷载来源、映射方式及时序不同，比较结果不能单独归因于风速。')
extra('v25-ch4-summary-title','combined','在表3-34的7度罕遇参数下，BF8模型采用30阶线性叠加，计算EQ07与1ETM的同步响应。结构阻尼比为1%时，等位移延拓对应的同窗单风及纯震水平相对位移峰值为1.8553和1.5683 m，绝对加速度峰值为0.9325和2.0060 m/s²。表4-11中组合峰值取自同一时刻的合成响应，未直接叠加单项峰值。')
table('v25-ch4-summary-title','combined','表4-11　EQ07首阶匹配与极端湍流组合的降阶响应（30～278.995 s）',[['延拓假设','结构阻尼','位移/m','绝对加速度/(m·s⁻²)','筋束拉应力增量/MPa'],['等位移','1%','2.1349','2.1997','55.780'],['等速度','1%','2.1667','2.2720','56.608'],['等位移','2%','2.0323','1.7699','53.049'],['等速度','2%','2.0621','1.8276','53.832']])
settext('v25-ch4-summary',bs['v25-ch4-summary']['text']+'\n（6）正常湍流前110 s内，高风速样本的参考点位移峰值低22.34%，绝对加速度峰值高29.38%。代表场地的首阶匹配组合表明，长周期延拓及结构阻尼均影响响应。现有记录在特征周期处仍有明显缺口。')
settext('native18-5','在半径不小于2.35 m的外缘区域，单风峰值由157.626增至166.911 MPa，组合峰值由162.521增至171.735 MPa，分别提高5.89%和5.67%。158 m顶环位移峰值仅下降0.015%和0.018%。图5-9显示IR120组合控制时刻的重建应力分布。')
extra('native18-7','norm','以全法兰保存帧最大等效应力除以毛坯对应的名义屈服强度，定义应力比。单风与组合下，原构造的控制点均为6114号单元第5积分点，IR120均转至4992号单元第8积分点。半径1.70～1.80 m的锚固带控制帧数，单风由7帧增至110帧，组合由6帧增至110帧，各工况均有111个保存帧。组合57 s时，两构造各自控制点的板面切应力合量由10.46增至94.72 MPa。该数值为不同点的分量对照，不能视作同一材料点的变化。')
table('native18-7','norm','表5-13　毛坯厚度对全法兰峰值应力比的影响',[['工况','原构造（315 MPa）','IR120（295 MPa）','应力比相对降幅'],['单风','1.0859','1.0800','0.535%'],['EQ04','1.0110','0.9962','1.461%'],['风与EQ04','1.0904','1.0858','0.417%']])
extra('native18-7','risk','应力比降幅按未舍入值计算。IR120单风和组合各有104帧超过295 MPa，帧数反映抽样结果，不能换算成连续超限时长或屈服概率。原构造与IR120在重力平衡末态均已有等效塑性应变。线性模态扰动不更新塑性状态，判断锚固圈能否继续累积塑性应变，需保留初态并按相同外载历程直接积分。')
extra('native18-7','material','按GB/T 1591—2018[69]表7脚注c，热轧Q420、Q460所列强度限于型钢与棒材。钢板候选采用表9规定的正火或正火轧制Q420N。固定既有组合应力需求，分别考察100 mm毛坯材料替换及120 mm毛坯材料与几何同步调整，结果列于表5-14。')
table('native18-7','material','表5-14　固定组合需求下钢板候选的名义应力比',[['几何方案','毛坯公称厚度/mm','组合需求/MPa','热轧Q390','Q420N','Q420N名义屈服强度/MPa'],['原构造','100','343.466','1.0102','0.9541','360'],['原构造','＞100且≤150','343.466','1.0733','1.0102','340'],['IR120','120','320.318','1.0010','0.9421','340']])
extra('native18-7','stock','若100 mm成品需留加工余量而采用公称厚度超过100 mm的毛坯，Q420N按340 MPa计算的组合应力比将超过1。法兰外径4.970 m，整板下料还需核查板幅及加工余量。优先核查原构造换材与IR120换材两案的实际订货尺寸、质量等级、低温冲击韧性、厚度方向性能、焊接接头及循环本构。表中比值仅用于筛查，新材料的预压、重力平衡及弹塑性响应需分别求解。')
settext('joint18-2','两条路径在预压步（PT）末态的最大拉伸损伤变量DAMAGET已达0.74892348，均位于顶节108号单元第1积分点。重力末态的最大值未增加。每例4条负特征值警告均出现于预压步。初始损伤早于地震位移施加，热点又邻近端面，需区分位移约束和锚固传力的影响。两条路径均未计入中间循环及局部惯性，两个末态无正开口不足以说明接缝全程闭合。')
extra('adv31-ch5-5','damage','EQ03和EQ05对应末态的最大拉伸损伤分别为0.895178和0.805326。EQ05的空间最大值之差约0.0564，小于逐积分点作差后取最大值所得的0.0584。评价局部损伤演化应在同一积分点跟踪，并保留预压形成的损伤。')
settext('adv31-ch5-5a',bs['adv31-ch5-5a']['text']+'单风与组合下，IR120的名义应力比改善均不足0.6%，锚固圈及外缘仍需复核。Q420N候选对毛坯厚度敏感。局部接缝的初始拉伸损伤出现在预压阶段。')
settext('native18-8','（6）单风与组合前110 s内，IR120使全法兰重建应力峰值分别下降6.85%和6.74%，但名义应力比只降低0.535%和0.417%。外缘峰值提高5.89%和5.67%，热点转移至锚固圈。保持组合需求不变，100 mm与120 mm毛坯的Q420N候选应力比为0.9541和0.9421。若100 mm成品的毛坯公称厚度超过100 mm且不大于150 mm，前者升至1.0102。')
extra('b0798','wind-con','（7）在前110 s内，22 m/s正常湍流样本比11.4 m/s样本的参考点位移峰值低22.34%，绝对加速度峰值高29.38%。两样本的荷载映射和时序不同。7度罕遇代表参数下，等位移延拓的首阶匹配记录与极端湍流组合，在1%结构阻尼下的位移和绝对加速度峰值为2.1349 m和2.1997 m/s²。特征周期处输入谱明显偏低，结果仅用于长周期敏感性研究。')
extra('b0798','damage-con','（8）第30道干接缝局部模型在预压步末态已出现0.74892348的最大拉伸损伤，重力末态未进一步提高该最大值。两条准静力路径的末态接缝均未出现正开口。损伤起因和完整地震历程中的开闭状态仍需独立验证。')
settext('b0799','后续研究应以工程供货文件和材料试验确定厚板及接头本构，依据实际锚具与预应力传力构造核对局部端面约束、反力及网格敏感性。在各方案建立可信初态后，以相同的单风和风震组合历程复核锚固圈塑性应变、接缝开闭及混凝土损伤。同时需补充同构型独立振型资料、场址勘察及长周期危险性依据，并采用覆盖关键频带的地震记录。')
settext('adv31-ch1-q1','（1）根据塔筒几何、配筋和预应力布置，建立混合塔筒有限元模型。通过静力柔度、固有频率、振型与部件参与程度对照，区分塔筒弯曲与叶片主导的耦合模态。')
settext('adv31-ch1-q2','（2）结合区域风速统计与机组运行状态建立风荷载。区分设防烈度和地震水准，考察长周期谱形与选波对输入的影响，确定风与地震组合作用的同步加载方式。')
settext('adv31-ch1-q4','（4）研究钢—混凝土结合部的传力路径。由预压及重力平衡状态出发，对法兰板厚方向的应力分量和锚固圈局部需求进行比较，考察内环加厚、钢板材料选择及局部端面约束的影响。')
settext('adv31-ch1-route-text','图1-4给出本文技术路线。首先用静力和模态结果检验塔筒模型，再将风荷载与双水平地震动按统一时标输入。采用降阶模型筛选控制记录，采用整塔模型提取内力和材料点应力。最后对比钢—混凝土结合部的应力分布、名义屈服强度及局部初始损伤，评价构造改进的作用和限制。')
settext('v33-ch4-intro-body','本章分析风与地震单独及组合作用下混合塔筒的动力响应，考察预应力、阻尼、起震时刻与输入强度的影响。表4-1给出30阶降阶模型的两项单风、七项纯震及十四项组合结果。第4.6节将长周期代表情景的降阶组合与整塔模态结果分别讨论。机组脱网顺桨等瞬态工况仅用于第3章的外荷载研究。')
settext('ret17-case-definition','单风20 s试算采用直接非线性动力分析，3 481个场帧中有11帧保存应力。纯震及600 s风震组合采用相同的重力平衡态与模态动力扰动，分别具有81和601个应力帧。前者用于考察非线性材料状态，后两者用于评价线性化需求，三者不能作为同一线性体系的荷载增量对照。')
settext('ret17-case-cap','表5-5　三类动力分析的应力输出及全法兰控制材料点')
settext('adv31-ch5-11a','研究区域位于高程112 m处的钢—混凝土结合部。钢塔壁将截面轴力、剪力及弯矩传至过渡法兰。法兰通过承压区向混凝土顶节传力，预应力筋经锚固位置形成局部集中力。法兰内环弯曲、锚固圈受力与钢塔壁下方的外缘应力需分别评价。高程109.20 m的第30道混凝土干接缝位于结合部下方，接缝压力不能直接代替法兰承压。')
extra('v25-ch4-summary-title','spectrum','图4-13　代表场地目标谱、EQ07首阶匹配与风震组合响应','figure')
cs[4][-3].update(figure_asset='./thesis-figures/V31-R52-EQ07.png',figure_caption_match=cs[4][-3]['text'])
extra('adv31-ch5-5','boundary','预压阶段两端面平均缩短量为1.48982 mm，上端面竖向位移极差为1.42343 mm。保持上端面竖向位移均值不变，将其空间分布改为均匀分布，并将两节各自的轴向分层数由4层增至8层。表5-15将反力和损伤同时列出，以判断端面位移调整能否保持相同传力。')
table('adv31-ch5-5','boundary','表5-15　局部预压步对上端面竖向位移与轴向网格的敏感性',[['每节轴向层数','上端面竖向位移','底端反力/MN','最大拉伸损伤','负特征值警告数'],['4','原分布','48.232','0.748923','4'],['4','均匀','54.786','0.022699','0'],['8','原分布','45.801','0.775554','20'],['8','均匀','52.164','0.652485','0']])
extra('adv31-ch5-5','interpret','均匀位移边界下底端反力增大，说明平均缩短量相同并不足以保证预压力相同。该边界下两种网格均无负特征值警告，最大拉伸损伤却由0.022699增至0.652485。以上结果尚未显示网格收敛，不能因某一粗网格得到较低损伤就将其选为实际初态。')
settext('b0139',bs['b0139']['text'].replace('局部接缝模型在预压步已出现拉伸损伤，不能将初损伤归因于地震。','局部接缝模型在预压步已出现拉伸损伤，端面约束及网格分层均影响损伤峰值。'))
settext('b0142',bs['b0142']['text'].replace('before the earthquake displacements were applied.','before the earthquake displacements were applied. Boundary conditions and mesh refinement affected its peak value.'))
for b in cs[6]:
 if b['id']=='r52-damage-con':b['text']+='均匀化上端面竖向位移改变了反力，且网格加密后损伤明显增加。判断初态可信度还需核对锚固传力和边界等效性。'

extra('adv31-ch5-5','qmodel','进一步采用原构造和IR120两种整塔模型，对过渡法兰单独改用理想弹塑性Q420N。弹性模量、泊松比及密度仍取206 GPa、0.30和7 850 kg/m³，屈服应力按毛坯厚度分别设为360和340 MPa。混凝土取弹性，30道接缝采用绑定约束。36束预应力筋取1 280 MPa初应力，锚固端由四节点加权传力。每个方案独立施加预压和重力，各经44个增量完成平衡。')
table('adv31-ch5-5','qstate','表5-16　法兰换材前后的整塔重力平衡末态对比',[['几何方案','Q355最大等效塑性应变','Q420N最大等效塑性应变','降幅','Q420N最大等效应力/MPa','Q420N方案筋力合计/MN'],['原构造','0.00152137','0.00095727','37.08%','359.983','48.919'],['IR120','0.00098129','0.00053712','45.26%','336.920','49.008']])
extra('adv31-ch5-5','qinterpret','两种Q420N方案的最大等效塑性应变均在预压步形成于锚固带4849号单元第7积分点，并保留至重力末态。在IR120原钢级组合控制位置4992号单元第8积分点，两种换材方案重力末态的等效塑性应变分别为0.000951和0.000533。卸载后等效应力可以低于屈服应力，表5-14中低于1的比值也不能据以排除既往塑性。')
extra('adv31-ch5-5','qscope','仅换材方案保留原几何，便于区分材料贡献。IR120与Q420N组合方案的预压塑性峰值较低，但两者均未消除锚固带塑性。四节点加权传力不能完整表征实际锚板接触压力。上述比较用于评价理想本构下的预压效应，尚未验证实际厚板和接头的循环塑性或风震动力响应。')
settext('b0139',bs['b0139']['text'].replace('局部接缝模型','两方案分别建立预压及重力平衡时，法兰最大等效塑性应变较同构造Q355分别低37.08%和45.26%，锚固带仍有塑性。局部接缝模型').replace('材料与构造改进尚需在可信初始平衡下开展弹塑性验证。','锚固区的动力塑性演化仍待验证。'))
settext('b0142',bs['b0142']['text'].replace('Tensile damage appeared','Independent prestress and gravity analyses reduced peak equivalent plastic strain by 37.08% and 45.26% relative to Q355 at the same geometries. Both anchorage zones still accumulated plastic strain. Tensile damage appeared').replace('The proposed material and geometry changes require elastoplastic verification from credible initial equilibrium states.','Dynamic plastic strain accumulation remains unverified.'))
settext('adv31-ch5-5a',bs['adv31-ch5-5a']['text']+'在理想弹塑性假设下，Q420N降低了两种构造的初始塑性应变峰值，但均未消除锚固带塑性。')
extra('b0798','qcon','（9）以同构造Q355为基准，100 mm及120 mm毛坯的Q420N法兰在重力平衡末态的最大等效塑性应变分别降低37.08%和45.26%。两案在预压步均已出现锚固带塑性。单独换材保留原几何，换材并加厚的初始塑性峰值更低，两案的动力塑性演化尚待验证。')

settext('b0237','图2-6　一阶水平弯曲频率对比')
bs['b0237'].update(figure_caption_match=bs['b0237']['text'],figure_asset='./thesis-figures/V31-R52-Frequency.png')
settext('v32-speed-effect','三种平均风速下的整机响应特征见第3.4.4节。表4-1所用风速为11.4 m/s。另以原构造整塔模型考察22 m/s高风速运行样本。')
def relocate(key,front):
 b=next(x for x in cs[4] if x['id']==key)
 cs[4].remove(b);cs[4].insert(cs[4].index(bs[front]),b)
relocate('native18-3','v31-ch4-43');relocate('r52-wind','v31-ch4-43')
def section(ch,front,key,t,toc):
 g=cs[ch];b=dict(id='r52-'+key,kind='h3',style='论文二级标题',text=t,has_media=False,has_math=False)
 g.insert(next(i for i,x in enumerate(g) if x['id']==front),b)
 cs[0].insert(cs[0].index(bs['toc-'+toc]),dict(b,id='toc-'+b['id'],kind='text',style='Normal',text='　　'+t))
section(4,'r52-combined','h4','4.6.5 代表场地长周期地震动与风荷载组合','v25-ch4-summary-title')
section(5,'native18-4','h51','5.4.5 风与地震组合作用下的锚固圈应力','adv31-ch5-5')
section(5,'r52-material','h52','5.4.6 钢板材料与毛坯厚度筛选','adv31-ch5-5')
section(5,'joint18-0','h53','5.4.7 干接缝初始损伤与边界敏感性','adv31-ch5-5')
section(5,'r52-qmodel','h54','5.4.8 法兰换材后的预压塑性','adv31-ch5-5')
extra('native18-7','anchor','图5-10　组合57 s时法兰控制积分点与第4束锚固方程节点的空间关系','figure')
fig=next(b for b in cs[5] if b['id']=='r52-anchor');fig.update(figure_asset='./thesis-figures/V31-R52-Anchor.png',figure_caption_match=fig['text'])
extra('native18-7','anchor-p','以正X轴向正Z轴为方位角正向，图5-10中两处控制点的方位角为109.61°和279.90°，相差约170.28°。IR120的4992号单元包含第4束锚固方程节点8376，积分点8与该节点并不重合。第4束轴力为1 398.190 kN，按节点权重0.248928分配的分力为348.049 kN。此值表征离散模型传力，实际锚具承压分布尚待核实。')
extra('v25-ch4-summary-title','levels','为分离烈度与地震水准的影响，固定设防地震水准、1%结构阻尼及等位移延拓，分别匹配6、7、8度情景的首阶谱值。其余输入和评价窗与表4-11一致。三档记录在0.35 s处均仅达目标谱的36.47%。表4-12的对照仅反映给定记录及首阶匹配条件下的强度效应。')
table('v25-ch4-summary-title','levels','表4-12　同一设防地震水准下纯震及风震组合的降阶响应',[['烈度','EQ07倍率','纯震位移/m','组合位移/m','纯震加速度/(m·s⁻²)','组合加速度/(m·s⁻²)','组合筋束增量/MPa'],['6度','1.025996','0.3642','1.8267','0.4659','0.9325','48.368'],['7度','1.966492','0.6981','1.8565','0.8930','1.1527','48.496'],['8度','3.847483','1.3659','2.0483','1.7472','1.9531','53.383']])
extra('v25-ch4-summary-title','timing','三档组合位移峰值依次出现于61.145、228.850和234.685 s，控制拉应力正增量的筋束依次为第32、4和33束。6度组合位移峰值小于同窗单风的1.8553 m，说明同步分量的方向及峰时对组合结果有直接影响。')
settext('b0139',bs['b0139']['text'].replace('代表场地长周期研究显示，现有记录的首阶谱值与全频段匹配仍有差距。','在代表场地6、7、8度的设防地震水准下，以首阶匹配记录与极端湍流组合，位移峰值分别为1.8267、1.8565和2.0483 m。该记录未满足全频段匹配。'))
settext('b0142',bs['b0142']['text'].replace('A representative site study found that matching the first-mode ordinate left substantial spectral discrepancies at other periods.','For a representative site at seismic intensities 6, 7 and 8, combining a first-mode-matched record with extreme turbulence at the design earthquake level gave peak displacements of 1.8267, 1.8565 and 2.0483 m. The record did not match the full target spectra.'))
def before5(front,key,txt):
 c=cs[5];c.insert(next(i for i,b in enumerate(c) if b['id']==front),dict(id='r52-'+key,kind='text',style='Normal',text=txt,has_media=False,has_math=False))
before5('r52-h54','cut','将下切面从105.56 m下移至101.92 m，纳入第29节并将其与第30节绑定。保持112 m上端与第30道干接缝不变，采用EQ05对应整塔预压步的切面位移。底端反力由48.232增至48.627 MN，最大拉伸损伤由0.748923变为0.749904，仍位于第31节108号单元，单元中心高程为111.65 m。下切面移动一节未消除上端热点，仍需核查上部锚固传力。')
for b in cs[6]:
 if b['id']=='r52-wind-con':b['text']+='在相同设防地震水准下，6、7、8度组合位移峰值依次为1.8267、1.8565和2.0483 m，控制筋束随输入强度变化。'
for k in ('ret17-heading','toc-ret17-heading'):settext(k,bs[k]['text'].replace('原生材料点与板厚分量结果','控制材料点与板厚方向应力分量'))

before5('r52-h54','embedded','为排查指定位移的影响，另在100 mm原构造整塔中保留实体法兰与36束预应力筋，取消局部两端的位移边界。仅第30、31节采用混凝土损伤塑性本构，第30道接缝采用硬接触及0.50摩擦系数，其余29道保持绑定。预压反复回退后外部终止。最后收敛的第52增量对应预压伪时间0.312711，混凝土基底反力为15.275 MN，第31节9号单元第1积分点的拉伸损伤为0.9250，最大接缝正开口为0.1278 mm，法兰最大等效塑性应变为零。取消端面指定位移后仍出现局部损伤与开口信号，但该增量未完成预压平衡，不能与上述末态直接比较，也不足以判定物理破坏或地震致损。')
before5('r52-qscope','ip','在半径1.70～1.80 m的锚固带内，以等效塑性应变超过10⁻⁸作为积分点计数条件。在预压及重力步末态，100 mm原钢级模型均有504个积分点满足条件，每束14个。两种Q420N方案均有288个积分点满足条件，每束8个。这些积分点均位于包含锚固方程节点的单元中。换材并加厚虽进一步降低峰值，但在36处锚固位置均保留局部塑性。网格布置及传力离散方式影响计数，不能直接按点数估计塑性区体积。')
for ident in ('r52-anchor','r52-anchor-p','native18-7'):
 gg=cs[5];bb=next(z for z in gg if z['id']==ident);gg.remove(bb);gg.insert(next(j for j,z in enumerate(gg) if z['id']=='r52-h52'),bb)


if P('local.json').exists():
 loc=json.loads(P('local.json').read_text('utf-8-sig'))
 for i,t in enumerate(loc['text']):extra('adv31-ch5-5','local-'+str(i),t)
 if loc.get('summary'):extra('b0798','local-con',loc['summary'])
m['online_revision']['review52_04']=dict(version=v,base_commit='37da31b00fa698e72c503ebfe279649fd5b1db9b',comment=7839370864,source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),modal_frequency_raw=raw)
m['publication_state']['label_zh']='研究稿 V31-R52-04。代表场地与材料筛查仅供研究，历史下载版不对应本稿。'
assert len({b['id'] for c in cs for b in c})==sum(map(len,cs))
(o/src.name).write_text(json.dumps(m,ensure_ascii=False,indent=2),encoding='utf8',newline='\r\n')
print(sum(map(len,cs)),len(raw))


