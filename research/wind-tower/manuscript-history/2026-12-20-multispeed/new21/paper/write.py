"""Append structured evidence to the 10 draft while preserving all source files."""
from pathlib import Path as P
import hashlib,json,sys,csv,re
folder=P(__file__).resolve().parent
root=folder.parent
src=root.parent/'joint-focus'/'manuscript-advisor-v31.json'
def load(f):return list(csv.DictReader(f.open(encoding='utf8')))
final='--with-B' in sys.argv
out=folder/('v12' if final else 'v11')
out.mkdir(exist_ok=True)
assert hashlib.sha256(src.read_bytes()).hexdigest()=='830648f0eee0cab276c372b830f936e6b2221d22c5e7b93d9492734c1311cf15'
m=json.loads(src.read_bytes())
chs=[c['blocks'] for c in m['chapters']]
def idx(i,name):return next(j for j,b in enumerate(chs[i]) if b['id']==name)
def get(i,name):return chs[i][idx(i,name)]
def put(i,name,l,after=False):
    k=idx(i,name)+int(after)
    chs[i][k:k]=l
def par(code,s,k='text'):
    return dict(id='j21-'+code,kind=k,text=s,style={'h3':'论文二级标题','figure':'图题','caption':'表题'}.get(k,'Normal'),has_media=False,has_math=False)
def head(code,s,previous):
    put(0,previous,[dict(par(code,'　　'+s),id='toc-j21-'+code)],True)
    return par(code,s,'h3')
def table(code,cap,rows):return [par(code+'-caption',cap,'caption'),dict(id='j21-'+code,kind='table',rows=rows)]
def pic(code,title,asset):
    return dict(par(code,title,'figure'),figure_asset=asset)
tag='V31-R52-12' if final else 'V31-R52-11'
m['online_revision'].update(version=tag,base_commit='3b4b9e699808a39acdbfd044b30b1f7848371494',date='2026-12-21',base_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),scope='多风况与EQ07双向地震动下原构造与IR120的原生模态动力计算、截面积分与法兰控制位置比较。')
m['publication_state'].update(label_zh='匿名审阅稿 '+tag+'，钢混结合部原生动力分析。',evidence='research/wind-tower/manuscript-history/2026-12-20-multispeed/new21')
peaks={};sections={};intens={}
for group in ('AB' if final else 'A'):
    p=root/('results'+group)
    for row in load(p/'peaks.csv'):peaks[row['mm'],row['case']]=row
    for row in load(root/'sections'/(group+'_transfer.csv')):sections[row['thickness_mm'],row['case']]=row
    for row in load(p/'strength_comparison.csv'):intens[row['wind'],row['scenario']]=row
    for key in ['100','120']:
        ref=json.loads((p/(key+'_completion.json')).read_bytes())
        assert 'SUCCESSFULLY' in ref['sta_exit']
codes=['09','15','19','24'] if final else ['09','19']
vs={'09':'9.344','19':'19.202','15':'15.000','24':'24.000'}
allcases=['E07']+[k+code for k in 'WC' for code in codes]
assert len(peaks)==2*len(allcases)
def num(m,c,col):return float(peaks[str(m),c][col])
def change(c,col):return 100*(num(120,c,col)/num(100,c,col)-1)
def best(col):return max(codes,key=lambda code:num(100,'C'+code,col))
u=best('U_m');aa=best('Aa_m_s2');f=best('plate_MPa')
def quantity(key,c,unit):return '%.3f %s'%(num(100,'C'+c,key),unit)
def mech(case,k):return float(sections['100',case][k])
for b in chs[5]:
    if b.get('text'):
        b['text']=re.sub(r'表5-1[456](?!\d)',lambda z:'表5-'+str(int(z[0][3:])+2),b['text'])
        b['text']=re.sub(r'图5-1[23](?!\d)',lambda z:'图5-'+str(int(z[0][3:])+3),b['text'])
get(3,'r52-record')['text']=get(3,'r52-record')['text'].replace('按原波4.41755和4.58472倍调幅','按去除既有调幅系数的处理记录分别放大4.41755和4.58472倍').replace('保留11.4 m/s极端湍流风前史','降阶分析保留11.4 m/s极端湍流风前史')
put(3,'r52-record',[par('spectrum','为将同一输入用于整塔模态动力计算，将归档处理记录除以原有调幅系数，保留原滤波和基线处理。按7度罕遇研究情景的BF8一阶目标谱值对EQ07统一定幅，东向与南向的地面加速度绝对峰值为0.97981和0.91488 m/s²，不再按不同构造分别调幅。取求解器输出的前四阶频率0.14917、0.14969、0.52572和0.57454 Hz换算相应周期并计算反应谱，所保留位数用于复算。7度罕遇情景下，5%阻尼的双向地震动旋转中位反应谱在相应四个周期处依次为目标值的115.39%、114.70%、119.07%和119.53%。在原构造一阶周期的0.2倍至1.0倍范围内，38个离散谱点的相对偏差均方根为15.21%。该输入反映给定长周期地震动的作用，在0.40 s处仅达到目标的40.38%，因而不能代表完整的场地目标谱。')],True)
windlist='、'.join([vs[s] for s in codes])
wtext='各风况采用相同的正常湍流模型和随机种子，以控制生成方法的差别。'
if final:
    wtext+='在原有风速点之间补入15 m/s，另以24 m/s正常湍流考察接近名义切出风速时的响应。两者均独立生成全场入流和风轮气动时程。'
    put(3,'s2-wind-cases',[par('windadd','为分辨额定以上运行区的中间状态和接近名义切出风速时的荷载变化，另取15和24 m/s两档正常湍流风。两档沿用9.344与19.202 m/s配对样本的风场网格、湍流参数及随机种子20261124。每档用同一份全场风速同时计算风轮气动作用与塔身风阻。统计取100.00～699.95 s，保留12 000个时刻。该组采用固定种子的单次实现，独立于表3-9的六种子统计。'+(folder/'wind-state.txt').read_text('utf8').strip())],True)
p4=[head('h49','4.6.9 双水平地震动下整体响应与过渡区需求','toc-pairwind-468'),
par('design','为判断塔顶响应能否代表钢混结合部的需求，采用第2章的原构造和IR120整塔模型，分别建立预应力与重力平衡态，保留前30阶振型。原构造和IR120的重力末态筋束拉力之和分别为48.901和49.008 MN。同一构造各动力步均以本构造的平衡态为基准，采用相同的材料阻尼定义。'),
par('design2',f'风速取{windlist} m/s。'+wtext+'对36段塔身上下端分别施加两个方向的等效节点力，并在160 m参考点输入风轮气动合力及合矩。组合工况在经历30 s风振后引入按第3.6节7度罕遇研究情景首阶目标定幅的EQ07双水平地震动，保持风时程连续。单震为0～248.995 s，单风与组合取30～278.995 s，动力积分步长均为0.005 s。每种构造分别计算单震、各档单风及其组合。'),
par('definition','表4-17中，参考点水平相对位移和绝对加速度取每个时刻的两分量合量，再分别求峰值。绝对加速度先将相对加速度与同刻地面加速度按分量相加。近结合部截面弯矩按第5.1.2节积分，取250个保存帧的最大值。三项指标的峰值时刻可不同。')]
rows=[['工况','风速 / (m·s⁻¹)','相对位移 / m','绝对加速度 / (m·s⁻²)','混凝土侧弯矩 / (MN·m)','钢侧弯矩 / (MN·m)']]
for c in allcases:
    rows.append([dict(E='单震',C='组合',W='单风')[c[0]],vs.get(c[1:],'—'),'%.4f'%num(100,c,'U_m'),'%.4f'%num(100,c,'Aa_m_s2'),'%.3f'%mech(c,'CT_M_max_MNm'),'%.3f'%mech(c,'S_M_max_MNm')])
p4+=table('overall','表4-17　原构造同窗动力响应及结合部两侧合弯矩峰值',rows)
p4+=[par('global',f'表4-17中，组合位移峰值的最大值为{quantity("U_m",u,"m")}，对应{vs[u]} m/s。组合绝对加速度峰值的最大值为{quantity("Aa_m_s2",aa,"m/s²")}，对应{vs[aa]} m/s。'+'以9.344和19.202 m/s两档为例，二者单风位移峰值分别为1.868与1.901 m，加入同一地震动后分别为2.621与1.984 m，大小关系发生反转。'),
par('mech','分析两档风速下的外力来源可见，起震后共同时间窗内，风轮顺风向力均值由1.096 MN降至0.615 MN，112 m以上塔身顺风向阻力均值则由5.791 kN增至23.683 kN。将风轮力、风轮力矩与上部塔身风阻移至结合部中心，水平合弯矩峰值由73.170降至66.840 MN·m。该量仅由上部外风荷载求得，截面内力还受预压、自重和惯性作用影响。'),
par('vector','在组合第126秒，9.344和19.202 m/s两档风速下混凝土侧的风致扰动合弯矩分别为65.497与46.526 MN·m，单震扰动合弯矩为53.287 MN·m。两档风致弯矩矢量与地震扰动弯矩矢量夹角的余弦分别为0.396与0.327。考虑初始弯矩后，组合合弯矩分别为93.664与75.779 MN·m。较低风速样本在该时刻具有较大的风致弯矩，且与地震扰动的同向分量较大。')]
if final:
    p4.insert(-1,par('upperload','将风速由15提高至24 m/s，取同一结构分析窗，叶片1桨距角均值从11.31°增至22.07°，风轮顺风向力均值由0.799降至0.510 MN，结合部以上塔身顺风向阻力均值由14.590增至36.733 kN。将风轮与上部塔身外荷载移至112 m矩心，水平合弯矩峰值由72.740降至67.168 MN·m，标准差则由7.789增至10.298 MN·m。高风速运行样本中，均值、峰值与波动幅度呈现不同的变化趋势。'))
if final:
    p4.extend([pic('four','图4-18　原构造四档正常湍流下单风与风震组合的同窗响应峰值','fig/four_winds.png'),
    par('fourdetail','图4-18中，空心圆表示单风，实心菱形表示在同一风时程上加入EQ07后的组合。位移与加速度取160 m参考点，弯矩取混凝土侧截面，法兰等效应力的计算见第5.4.6节。15 m/s加入地震后，位移峰值降低0.18%，绝对加速度峰值增加116.99%。24 m/s相应增幅为6.08%和66.36%。'),
    par('fourmom','四档风速从低到高排列时，加入地震后，混凝土侧合弯矩峰值的相对增幅依次为34.30%、11.98%、5.32%和2.89%。增幅逐档减小，但24 m/s组合的弯矩峰值比19.202 m/s组合高。单风基准随风速而变，因而相对增幅与组合绝对需求应分开比较。')])
put(4,'v25-ch4-summary-title',p4)
get(4,'v25-ch4-summary')['text']+='\n在相同EQ07输入下，9.344 m/s组合的原构造位移及结合部两侧弯矩峰值均大于19.202 m/s组合，而绝对加速度峰值较小。两档风况在局部需求控制时刻的风致弯矩及其与地震扰动的夹角不同。'
put(5,'acad31-section-def',[par('cuts','为比较靠近法兰的两侧截面，统一取正Y向为截面法向，以高程112 m处的塔轴点为矩心。由式（5-1）和式（5-2）可知，三个方向的面力分量分别为S12、S22和S23。混凝土顶层在111.650 m处取96个减缩积分实体单元的中点，按水平截面面积加权，合计6.9593 m²。36束竖向预应力筋按各自轴力和穿越截面的位置另行计入。下文将两者的分量之和称为混凝土侧截面内力。'),
par('cuts2','钢塔首层取最靠近法兰的高斯积分层，高程为112.686 m。24个实体单元各取4个积分点，以截面坐标变换的雅可比行列式为面积权重，积分面积共0.5941 m²。将各力矩移至同一矩心后，以X向和Z向弯矩的平方和开方得到合弯矩。两截面间尚有自重及动力惯性作用，局部积分也未单列普通钢筋的内力。两侧合弯矩的差额不能作为界面反力。')],True)
get(5,'joint10-limit')['text']=get(5,'joint10-limit')['text'].replace('截面弯矩取自','上述109.55 m截面弯矩取自').split('若要定量分解')[0]+'下节另计入筋束轴力、截面切应力及移矩项，比较法兰两侧邻近截面的内力。'
p5=[head('h546','5.4.6 不同风况与地震水准下的法兰应力重分布','toc-reset-099'),
par('sampling','采用第4.6.9节的整塔模态动力结果，逐帧读取法兰6 912个实体单元的55 296个积分点。以各点重力末态的六分量应力与同点扰动应力相加，计算等效应力。表5-14按起震后0～248 s的整秒帧及248.995 s末帧取值，单风取相同风时刻。外缘范围为半径不小于2.35 m的区域。表中降幅为两构造在各自峰值处的比较。')]
rows=[['工况','风速 / (m·s⁻¹)','原构造 / MPa','IR120 / MPa','峰值降幅 / %','外缘增幅 / %','原构造应力比','IR120应力比']]
for c in allcases:rows.append([dict(E='单震',C='组合',W='单风')[c[0]],vs.get(c[1:],'—'),'%.3f'%num(100,c,'plate_MPa'),'%.3f'%num(120,c,'plate_MPa'),'%.2f'%-change(c,'plate_MPa'),'%.2f'%change(c,'outer_MPa'),'%.4f'%num(100,c,'plate_ratio'),'%.4f'%num(120,c,'plate_ratio')])
p5+=table('plate','表5-14　不同风况与EQ07作用下法兰保存帧峰值及名义应力比',rows)
p5+=[par('offset','图5-12中，9.344 m/s组合下原构造法兰的整秒帧峰值在126 s出现。至131 s，混凝土侧合弯矩由93.664增至96.188 MN·m，合剪力却由2.050降至1.800 MN，法兰最大等效应力也由364.089降至362.016 MPa。单震下，法兰峰值与混凝土侧合弯矩峰值分别出现在97和107 s。可见，按弯矩峰时选取局部应力场会漏掉部分较高需求。'),
pic('lag','图5-12　9.344 m/s组合下混凝土侧内力及原构造法兰应力随时间的变化','fig/joint_time.png'),
par('scale','图5-12中的下标CT表示顶层混凝土与穿越截面的筋束，曲线连接相邻保存帧。图5-13和图5-14采用同一应力色标，分别显示两种构造在126 s的法兰应力分布。云图采用节点外推与平均显示，积分点结果以表5-14为准。'),
pic('base','图5-13　9.344 m/s组合126 s时原构造法兰的重建等效应力（Pa）','viewerA/A100_C09.png'),
pic('improved','图5-14　9.344 m/s组合126 s时IR120法兰的重建等效应力（Pa）','viewerA/A120_C09.png'),
par('local','在126 s，内环加厚使混凝土侧和钢侧合弯矩分别由93.664和93.121 MN·m变为93.982和93.440 MN·m，增幅均约0.34%。同一时刻，法兰最大等效应力由364.089降至341.528 MPa。两构造的控制点均位于锚固带的4974号单元第8积分点。截面弯矩并未随局部应力一同减小，表明内环加厚主要改变了法兰内部的应力分布。'),
par('resolution','为检验整秒采样对局部极值的影响，另取既有算例中的6个代表单元，读取48个积分点间隔0.05 s的应力时程。9.344 m/s组合下，两构造的选点峰值为368.132与345.547 MPa，均出现在153.25 s的4992号单元第8积分点。19.202 m/s组合下，相应峰值为355.122与333.447 MPa。两档组合的名义应力比分别增加约0.23%与0.26%。全区场覆盖空间范围较大，选点时程的时间分辨率较高，两者均不足以确定全区连续时间极值。'),
par('sensitivity','为分离震强影响，将同一EQ07记录在不同情景下的定幅系数分别除以7度罕遇情景的定幅系数。保持初始应力和风致应力不变，仅将单震扰动应力张量按该比值缩放，再逐时逐点叠加六个分量并求等效应力。取比值为1时，9.344与19.202 m/s两组重建结果同独立组合步的全法兰等效应力最大绝对差小于0.00001 MPa。该检验适用于线性扰动范围，其他地震情景采用上述线性重建方法。')]
rows=[['设防烈度','目标水准','单震 / MPa']+[vs[s]+' m/s组合 / MPa'for s in codes]]
for key,degree,level in [('I6D','6度','设防'),('I7D','7度','设防'),('I8D','8度','设防'),('I7F','7度','多遇'),('I7R','7度','罕遇')]:
    rows.append([degree,level]+['%.3f'%float(intens[c,key]['base']) for c in ['00']+codes])
p5+=table('levels','表5-15　固定EQ07波形时原构造法兰等效应力峰值对地震输入的敏感性',rows)
p5+=[par('phase','表5-15中，按7度多遇、设防及罕遇水准依次比较，9.344 m/s组合下全法兰保存帧峰值由347.983增至351.593和364.089 MPa。19.202 m/s组合下则由348.732降至347.741 MPa，再增至350.660 MPa。地震动在不同风振相位可增强或抵消原有应力分量，控制时刻也可能随幅值改变。该现象限于本组记录和起震相位。')]
p5.extend([par('phase-switch','以原构造4992号单元第8积分点为例，按相同三水准分别重建19.202 m/s组合的应力。210.15 s时，等效应力依次为349.308、348.343和346.500 MPa，153.25 s时则依次为337.874、343.783和355.122 MPa。将初态与单风的合应力张量及地震扰动张量代入式（5-4），前一时刻两者偏应力的内积为负，后一时刻为正。对48个积分点的全部时刻逐一搜索，多遇和设防情景的点集峰值均由该点在210.15 s控制，罕遇情景的点集峰值则由该点在153.25 s控制。'),
par('concrete','混凝土顶节也存在较大的主拉应力需求。9.344 m/s组合下，顶节第一主应力的保存帧峰值由29.414降至28.745 MPa，峰时均为131 s，与该侧合弯矩峰时一致。19.202 m/s组合下，相应数值由24.743降至24.166 MPa。顶节采用线弹性C65材料，且顶面与法兰绑定。这些数值提示应复核顶节受拉和界面传力假定。模型未描述受拉开裂后的刚度退化与重分布，不能据此确定实际开裂范围。')])
if final:
    p5.append(par('additional',(folder/'additional.txt').read_text('utf8').strip()))
    p5.append(par('rank','原构造在15和24 m/s组合下的全法兰整秒峰值相差0.612 MPa，前者较高。按0.05 s间隔比较48个积分点时，峰值分别为355.308和356.502 MPa，后者较高，峰时分别为153.20和153.40 s。两种采样均显示内环加厚后峰值降低。风速间的细小差异则受采样范围影响，不能据此认定某一风速普遍更不利。'))
    p5.append(par('bseismic','保持EQ07波形及起震时刻不变，15 m/s组合下按7度多遇、设防、罕遇目标得到的原构造法兰保存帧峰值依次为347.601、347.676、351.907 MPa，24 m/s下依次为350.416、349.115、351.294 MPa。后者在设防情景下出现较低峰值，与19.202 m/s样本的变化方向相同。'))
put(5,'reset-risk',p5)
get(5,'adv31-ch5-5a')['text']=get(5,'adv31-ch5-5a')['text'].replace('内环由100加厚至120 mm后','在额定风与EQ04对照中，内环由100加厚至120 mm后')+'\n在9.344和19.202 m/s两档风与EQ07的组合中，IR120的法兰应力降幅均小于6.35%，未见名义峰值应力比降低。结合部两侧合弯矩相近的时刻，局部应力仍可因构造和截面剪力不同而变化。'
get(6,'v31-con-fat')['text']+='\n固定EQ07地震记录及起震时刻，9.344 m/s组合下原构造法兰保存帧峰值较19.202 m/s组合高3.83%。在前一组合中，法兰与相邻截面合弯矩的峰值相差5 s。内环加厚使该组合的法兰峰值应力降低6.20%，外缘峰值却增加5.34%，名义峰值应力比未见改善。'
ab=get(0,'b0139');ab['text']=ab['text'].replace('内环由100 mm增至120 mm后，单风','在额定风及EQ04对照中，内环由100 mm增至120 mm后，单风').replace('因此，评价构造改进需同时检查初态、控制位置和相邻区域。','改用EQ07时，9.344 m/s组合的法兰应力峰值高于19.202 m/s组合，加厚后两组名义峰值应力比均未降低。')
en=get(0,'b0142');en['text']=en['text'].replace('Peak equivalent flange stresses in saved frames fall','For rated wind and EQ04, the recorded peaks fall').replace('Linear perturbations cannot','With EQ07, peak flange stress is higher at 9.344 than at 19.202 m/s. Thickening does not reduce the nominal peak stress ratio in either case. Linear perturbations cannot')
if final:
    get(4,'v25-ch4-summary')['text']+='\n四档组合中，9.344 m/s样本的水平位移及混凝土侧合弯矩峰值最大，24 m/s样本的绝对加速度峰值最大。两档新风下组合位移接近，加速度与截面弯矩则有较明显差异。'
    b=get(5,'adv31-ch5-5a')
    b['text']=b['text'].replace('在9.344和19.202 m/s两档风与EQ07的组合中，IR120的法兰应力降幅均小于6.35%，未见名义峰值应力比降低。','在四档正常湍流与EQ07的组合中，加厚后法兰保存帧峰值降幅为6.18%～6.21%，外缘峰值增加5.34%～6.31%，名义峰值应力比均未降低。')
    b=get(6,'v31-con-fat')
    b['text']+='\n15和24 m/s组合下，原构造的水平位移峰值相差约2.5 mm。15 m/s组合的法兰与两侧合弯矩在同一整秒帧达峰，24 m/s组合的全法兰与外缘应力则分别在130和143 s达峰。四档正常湍流下，加厚后外缘应力峰值均增加，单独检查内环不足以评价构造改进。'
    ab['text']=ab['text'].replace('改用EQ07时，9.344 m/s组合的法兰应力峰值高于19.202 m/s组合，加厚后两组名义峰值应力比均未降低。','在四档正常湍流与EQ07组合中，9.344 m/s的位移及法兰保存帧应力峰值最大，24 m/s的绝对加速度峰值最大。加厚后四组外缘峰值均增加，名义峰值应力比均未降低。')
    en['text']=en['text'].replace('With EQ07, peak flange stress is higher at 9.344 than at 19.202 m/s. Thickening does not reduce the nominal peak stress ratio in either case.','With EQ07, displacement and recorded flange stress peak at 9.344 m/s, and absolute acceleration at 24 m/s. Thickening increases rim stress and does not reduce the nominal peak stress ratio in any of the four cases.')
    get(3,'v8r5-summary-1')['text']='在三档风速的六种子样本中，额定风速下塔底弯矩峰值的组均值最高，单次最大值出现在9.344 m/s极端湍流样本。降阶计算将三档风速、两类湍流与七条地震记录配对。整塔模型以11.4和22 m/s单风检验运行状态的影响，再以9.344、15、19.202和24 m/s四档正常湍流比较原构造与内环加厚构造。后两类分析采用不同的选样目的和荷载输入，分别评价。'+'\n'+'重现期用于描述给定统计尺度的超越概率，情景权重用于选样，动力分析中保留同步的风荷载与地震加速度时程。设防烈度与地震水准分别改变目标谱参数。对EQ07按首阶谱值定幅后，长短周期谱值仍难以同时满足目标，因而将该记录用于固定波形和起震时刻的参数对照。'
    get(4,'s2-wind-mech')['text']+='第4.6.9节另以四档正常湍流作整塔对照，风轮与塔身荷载取自同一入流。'
    put(4,'j21-h49',[par('multiple','固定19.202 m/s正常湍流和相同的80 s比较窗，基准组七条记录中，EQ03对应的位移峰值最大，为1.3073 m；EQ01对应的绝对加速度峰值最大，为0.9579 m/s²。EQ07的两项结果为1.2667 m和0.7629 m/s²。可见，仅固定风况也不能确定唯一控制记录。此处比较含各自调幅的地震动，下节则固定EQ07并改变风况，两组结果的记录范围、调幅依据与分析模型均有区别。'.replace('；','。'))])
    ab['text']=(folder/'abstract-zh.txt').read_text('utf8').strip()
    en['text']=(folder/'abstract-en.txt').read_text('utf8').strip()
    get(6,'v31-con-fat')['text']=get(6,'v31-con-fat')['text'].replace('（4）过渡法兰','（4）在额定风与EQ04对照中，过渡法兰').replace('组合57 s时','组合工况第57秒，')
    b=get(4,'j21-global');b['text']=b['text'].replace('2.140 m/s²','2.1395 m/s²').replace('2.621 m，','2.6214 m，')
    a=chs[5].pop(idx(5,'j21-local'))
    z=chs[5].pop(idx(5,'j21-resolution'))
    put(5,'j21-scale',[a,z],True)
blocks=[b for c in chs for b in c]
assert len(blocks)==len(set(b['id']for b in blocks))
for prefix in ['表5-','图5-','表4-','图4-']:
    nums=[int(re.search(prefix+r'(\d+)',b['text'])[1])for b in blocks if b.get('text','').startswith(prefix) and b['kind']in ['caption','figure']]
    print(prefix,nums)
(out/src.name).write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
