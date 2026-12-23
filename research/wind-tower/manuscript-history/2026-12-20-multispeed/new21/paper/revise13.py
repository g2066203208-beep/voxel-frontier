"""Revision V31-R52-13. Read-only V12, data keyed by construction, case and common window."""
from pathlib import Path as P
import json,csv,re,hashlib,sys,copy
h=P(__file__).resolve().parent;sys.path.insert(0,str(h))
import sources13,joint13
n=h.parent;z=n/'height13/data';r=n/'rated/results'
src=h/'v12/manuscript-advisor-v31.json';target=h/'v13'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='d028b3551fe6841ebb08d0eec16875b2a22c3e072e9c7926b2ebb268c1d86b16'
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def load(p):return json.loads(p.read_bytes())
m=load(src);orig=copy.deepcopy(m)
sources13.revise(m)
joint13.revise(m)
cs=[c['blocks'] for c in m['chapters']]
bs={b['id']:b for c in cs for b in c}
def text(k,s):
    assert bs[k]['kind']in ('text','caption','figure','h2','h3')
    bs[k]['text']=s.strip()
def par(key,s):
    return dict(id=key,text=s,kind='text',style='Normal',has_media=False,has_math=False)
def fig(key,s,file):
    return dict(id=key,text=s,kind='figure',style='图题',figure_asset='fig/'+file,has_media=False,has_math=False)
def table(k,rows):
    assert bs[k]['kind']=='table' and all(len(x)==len(rows[0])for x in rows)
    bs[k]['rows']=rows
def val(q,k,n=3):return f'{float(q[k]):.{n}f}'
five={(x['mm'],x['case']):x for x in read(r/'five_speed.csv')}
peaks={(x['mm'],x['case']):x for x in read(r/'peaks.csv')}
tr={(x['thickness_mm'],x['case']):x for x in read(r/'transfer.csv')}
assert len(five)==20 and len(peaks)==8 and len(tr)==8
iv=load(z/'independent.json');assert iv['verified'] and load(z/'profile_check.json')['verified']
assert load(z/'window.json')['positive']==31
check=load(r/'checks.json')
assert all(all(q['checks'].values())and not q['legacy_equivalence']['same_loading']for q in check.values())
m['online_revision'].update(version='V31-R52-13',date='2026-12-21',base_commit='0d92f31740fd5d1b7e6c1ad018ed3178f67e7a67',base_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),scope='排除历史动力步附加自重，按五档正常湍流比较EQ07组合。补充IR120额定风、设防组合、35段沿高分析与结合部原改校核。')
m['publication_state'].update(label_zh='匿名审阅稿 V31-R52-13，整体动力响应与钢混结合部对照。')
text('b0139','''高耸混合塔筒在钢混交界处存在截面和材料变化。仅以塔顶位移或塔底弯矩选取控制工况，能否反映过渡连接区的受力需求，直接关系到构造改进的评价。本文以10 MW参考风力机和158 m混合塔筒为对象，研究风与地震荷载作用下的整体动力响应及过渡法兰内环加厚的效果。
建立包含112 m预应力混凝土段、46 m钢段及风轮机舱组件的有限元模型。原型复现模型的一阶频率较文献模拟值高0.79%。详细整机模型前两阶以塔筒弯曲为主，第三、第四阶以叶片运动为主。以30阶降阶模型比较三档风速、两类湍流和七组地震动的42项组合，再用整塔模态动力分析比较五档正常湍流与同一双水平地震动的组合作用。按同一时刻的应力分量积分截面内力，计入预压和自重初态后评价法兰应力。
在按7度罕遇研究情景定幅的五组样本中，9.344 m/s时原构造的参考点水平位移和法兰保存帧应力峰值最大，24 m/s时参考点水平绝对加速度峰值最大。额定风速下，八个观测截面中以112 m钢混交界处的环平均绝对加速度峰值最大，为3.3084 m/s²，约为160 m参考点的1.81倍。内环加厚构造在设防地震情景下，近塔底和近交界处的混凝土截面弯矩增量全窗峰值与单风接近。在地面加速度平方和累计积分的5%～95%时段内，两处组合峰值则分别提高10.11%和6.22%。
内环由100 mm加厚至120 mm后，五档罕遇组合下法兰全区保存帧等效应力峰值降低6.18%～6.21%，外缘峰值增加5.34%～6.31%。按板厚对应的名义屈服强度折算，五组峰值应力比均未降低。因而需结合内侧承压带、外缘及邻近截面的响应评价内环加厚的效果。上述结果限于所取时程和线性扰动范围，不能用于判定累积塑性与接缝破坏。''')
text('b0142','''This study examines whether tower-top displacement and base bending moment capture the demand at the steel–concrete joint of a 158 m hybrid tower supporting a 10 MW reference wind turbine. It also evaluates the effect of thickening the inner flange ring.
The finite element model comprises a 112 m prestressed concrete segment, a 46 m steel segment and the rotor–nacelle assembly. The first frequency of the benchmark model exceeds the published numerical value by 0.79%. Tower bending dominates the first two modes of the detailed model and blade motion the next two. A 30-mode reduced model covers 42 combinations of three wind speeds, two turbulence conditions and seven ground motions. Full-tower modal analyses then compare five wind speeds under normal turbulence paired with the same two-component motion. Flange stresses include prestress and gravity.
For the rare-earthquake scenario at seismic intensity 7, the original tower reaches its largest reference-point displacement and recorded flange stress at 9.344 m/s and its largest reference-point absolute acceleration at 24 m/s. At rated wind speed, the joint at 112 m has the largest peak ring-averaged horizontal absolute acceleration among eight sections. This peak of 3.3084 m/s² is 1.81 times that at the 160 m reference point. In the design-earthquake scenario for the thickened ring, peak concrete bending moment increments near the base and joint change little over the full record. Within the central 90% of the cumulative integral of squared ground acceleration, the respective peaks exceed the wind-only values by 10.11% and 6.22%.
Thickening the ring from 100 to 120 mm reduces recorded flange stress peaks by 6.18% to 6.21% across the five rare-earthquake combinations but raises rim peaks by 5.34% to 6.31%. The nominal peak stress ratios do not decrease after accounting for thickness-dependent yield strength. The selected histories and linear perturbation analyses cannot establish cumulative plasticity or joint failure.''')
text('ml18-improvement-window','''原构造与内环加厚构造分别建立预压和自重平衡态。动力步的荷载以平衡态为参照，自重不再作为扰动荷载施加。早期额定风及与EQ04配对的两类算例在动力步另含一个竖向重力增量。该增量与气动力同时作用，故不将这些算例的绝对峰值用于本文的单风及组合对照。BF8的42项组合采用独立的计算方法，仍保留EQ04记录。
整塔配对以相同的风速、起震时刻、双向地震输入及取样间隔比较两种构造。风荷载从结构步零时刻起施加，30 s后输入EQ07。风时程30～278.995 s与震时程0～248.995 s一一对应。按0.005 s积分，参考点每个增量输出，截面及法兰应力取起震后0～248 s的整秒场和248.995 s末帧，共250帧。表中另列的研究谱与其他持时工况按各自窗口统计。''')
text('native18-1','''另取22 m/s正常湍流样本校核从风轮到结构参考点的外荷载传递。以塔底为原点，Y轴向上。将叶轮各气动节点的荷载归并为合力F和对塔底的合力矩M₀，参考点位置为r＝(0，160，0) m，施加力矩为M₀－r×F。塔身风阻按36段上下节点环分别加载。对12 001个采样时刻回算，关于塔底的合力矩分量最大绝对差为2.98×10⁻⁸ N·m。该样本仅用于校核外力传递，未纳入同一入流生成条件下的五档风速对照。''')
tab=bs['ml18-load-table']['rows']
tab[5]=['R4单风','9.344、11.400、15.000、19.202及24.000 m/s，NTM','无震','同一风场生成条件下比较运行响应']
tab[-1]=['原构造及IR120','五档正常湍流及无风对照','EQ07，7度罕遇研究情景','截面传力与法兰应力']
tab.append(['水准对照','11.4 m/s，NTM','EQ07，7度多遇、设防和罕遇','两构造多遇及罕遇，IR120另算设防组合'])
text('v8r5-summary-1','''（1）三档风速、两类湍流各取六个随机种子。额定风速下塔底弯矩峰值的组均值最高，单次最大值出现在9.344 m/s极端湍流样本。第四章分别比较不同风速和湍流类型，以考察控制工况是否随响应指标改变。
（2）按100 m高度逐时风速的年最大值估计，5年及10年一遇风速分别为15.77和16.39 m/s。假定各年独立且年超越概率不变，20年内至少超越一次的概率分别为98.85%和87.84%。这些概率描述风速的长期超越事件，无法据此确定地震发生时的风速。情景权重用于选样，动力计算仍保留各时程的量纲、方向及相位。
（3）地震输入分别在相同设防水准下比较6、7、8度，在7度条件下比较多遇、设防与罕遇三个水准。对EQ07按首阶目标谱值定幅后，短周期谱值仍存在偏差。扩展记录池的52个候选组中，8度设防时即使把1.0 s均谱上限放至目标的120%，6.0 s均谱仍至多达到目标的71.99%。后文以这类输入考察参数影响，结论受记录与场地假定限制。
（4）降阶模型将三档风速、两类湍流与七组地震动配对，共42项组合。整塔模型以五档正常湍流比较同一地震记录下的响应。先施风30 s，再保持风荷载连续并输入双水平地震动。各构造分别建立预压和自重平衡态。比较法兰应力时，在同一积分点将平衡态与扰动应力分量相加，再计算等效应力。''')
text('s2-wind-mech','表4-1中的两项单风均为额定风速。第4.5.2节在同一BF8模型内比较三档风速与不同地震动的组合作用。第4.6.6节及第4.6.9节采用原构造整塔模型，先比较额定风与接近切出风速时的响应，再比较五档风速下的组合需求。')
text('native18-3','整塔分析中，额定风速与24 m/s样本采用相同的正常湍流生成参数及荷载传递方法。在风时程30～278.995 s内，原构造160 m参考点的水平相对位移峰值分别为2.0907和1.9458 m，水平绝对加速度峰值分别为0.6724和1.2861 m/s²。由额定风速提高至24 m/s后，位移峰值下降6.93%，加速度峰值增大91.26%。')
text('r52-wind','参考点反映机舱所在高度的运动，段顶环平均位移反映塔身截面的整体平移。比较二者时还需考虑高度差及采样间隔。额定风分量的求法见第4.6.6节。')
text('v335-dyn-method','''为比较不同构件的受力，另取原构造9.344 m/s正常湍流及按7度罕遇研究情景定幅的EQ07。单风、单震及组合分别采用独立的整塔模态动力步，比较第3.6.5节规定的250个保存场。S22为全局竖向正应力，混凝土取顶节，钢段取紧邻法兰的第一段。等效应力分别由扰动应力张量、平衡态与扰动之和求得。''')
text('v335-dyn-caption','表4-4　原构造三类作用下交界邻近构件的保存帧应力峰值')
fields=[]
for case in ['W09','E07','C09']:
    subset=[x for x in read(n/'resultsA'/('100_'+case+'_fields.csv'))if case=='E07'or float(x['t_s'])>=30]
    assert len(subset)==250;fields.append(subset)
lines=[['指标 / MPa','单风','单震','组合']]
for label,key in [('混凝土顶节S22增量绝对值','c31_dS22_MPa'),('钢塔首段S22增量绝对值','s01_dS22_MPa'),('法兰扰动等效应力','disturbance_vm_MPa'),('法兰总等效应力','plate_MPa'),('钢塔首段总等效应力','s01_vm_MPa')]:
    lines.append([label]+[f'{max(abs(float(row[key]))for row in flow):.3f}'for flow in fields])
table('v335-dyn-table',lines)
text('v335-dyn-analysis','在该组合同窗内，钢塔首段的竖向应力增量绝对峰值由单风下的107.321 MPa升至138.851 MPa。法兰扰动等效应力峰值由118.687升至154.610 MPa，而计入预压与自重后，总等效应力峰值由347.320升至364.089 MPa。两种应力指标的增幅不同。')
text('v335-dyn-source','平衡态应力与扰动应力在各点的主方向、大小和符号均可能不同。表中各行的峰值也未必位于同点同刻，第5.2节据此分别核对控制位置及其应力分量。')

text('r53-native-history-head','4.6.6 代表工况的动力时程及控制指标')
text('r53-native-history-method','''取表2-11原构造模型的30阶模态动力响应。图4-14比较11.4和24 m/s正常湍流，图4-15及表4-13比较K4研究谱EQ03和EQ05的完整地震记录。160 m参考点的水平位移及绝对加速度均先在同一时刻合成X、Z分量，再沿时间取峰。纯震工况的合反力与倾覆弯矩由塔底支承反力及力矩求得。
对额定风，分别以F和C表示同一风时程配以EQ07多遇、罕遇情景所得的有符号扰动分量。两种地震输入的幅值比k为0.154836。按线性模态方程，F＝W＋kE，C＝W＋E，故W＝(F－kC)/(1－k)。在相同初态、时刻和测点逐分量分离额定单风W，再计算合量。不能直接对峰值或等效应力应用该式。24 m/s单风取自独立动力步。''')
text('r53-native-peak-cap','表4-13　K4研究谱两组地震动下的水平响应峰值')
rows=bs['r53-native-peak-tab']['rows'];table('r53-native-peak-tab',[rows[0]]+rows[-2:])
def image(key,s,name):
    text(key,s);bs[key]['figure_asset']='fig/'+name
image('r53-wind-native','图4-14　原构造在11.4和24 m/s正常湍流下的参考点水平响应时程','windhist13.png')
text('r53-wind-meaning','按风时程30～278.995 s取峰，两档风速的位移峰值分别出现在237.205和237.280 s，绝对加速度峰值则分别出现在64.100和195.435 s。24 m/s样本的位移峰值较低，加速度峰值却接近额定风的两倍。这种差异与风轮荷载及塔身风阻随运行状态的变化有关，详见第4.6.9节。')
text('r54-height-method','''采用11.4 m/s正常湍流与7度罕遇情景的EQ07，比较原构造及内环加厚至120 mm的构造（IR120）。各模型独立建立预应力及重力平衡态。单震和组合采用独立动力步，单风按第4.6.6节分离。IR120另以相同平衡态独立计算单风，逐点比较49 800组参考点响应，水平位移分量最大绝对差小于2.43×10⁻⁷ m，法兰逐帧等效应力峰值的最大绝对差为3.31×10⁻⁶ MPa。该校核针对线性分离过程，不能代替实测验证。''')
text('r54-height-cap','表4-14　额定单风、单震及罕遇组合下两构造的响应峰值')
rows=[['构造','作用','位移 / m','绝对加速度 / (m·s⁻²)','混凝土侧弯矩 / (MN·m)','钢侧弯矩 / (MN·m)']]
for mm,label in [('100','原构造'),('120','IR120')]:
    for case,kind in [('W11','单风'),('E07','单震'),('C11','组合')]:
        q=peaks[mm,case];t=tr[mm,case]
        rows.append([label,kind,val(q,'U_m',4),val(q,'Aa_m_s2',4),val(t,'CT_M_max_MNm'),val(t,'S_M_max_MNm')])
table('r54-height-tab',rows)
text('r54-height-note','注　单风与组合取30～278.995 s，单震取0～248.995 s。参考点取49 800个时刻，结合部两侧合弯矩按第5.1.2节计入初态，取250个保存帧。')
text('r54-height-phase','''原构造的单风和单震绝对加速度峰值之和较组合高31.63%。为区分峰值错时与方向差异，对IR120分别求单风与单震的峰值模长之和P、同一时刻两模长之和的最大值Q、同一时刻两向量之和的最大模长R。由最大值性质及三角不等式可得P≥Q≥R。表4-15的内力仅取混凝土侧相对平衡态的增量，避免将初始内力计入两次。''')
text('rev08-peak-cap','表4-15　IR120额定风与罕遇情景EQ07组合的峰值差异')
rows=[bs['rev08-peak-table']['rows'][0]]
ph=read(h/'fig/phase13.csv')
assert [q['metric']for q in ph]==['U_m','Aa_m_s2','dM_MNm','dF_MN']
for name,q in zip(['位移 / m','绝对加速度 / (m·s⁻²)','弯矩增量 / (MN·m)','剪力增量 / MN'],ph):
    rows.append([name]+[val(q,x,4)for x in ['P','Q','R']]+[val(q,x,2)for x in ['delay_pct','direction_pct']])
table('rev08-peak-table',rows)
text('rev08-peak-detail','''注　错时差和方向差分别取P－Q与Q－R，以独立组合动力步的相应峰值为分母。
位移的单项峰值和为3.6559 m，限定为同一时刻后降至3.1574 m，再考虑方向后为2.4481 m。以起震为零时刻，单风和单震的加速度峰值分别出现在34.100和96.735 s，错时差为30.21%，方向差仅为1.51%。由此可见，位移与加速度受方向的影响程度不同，不能用同一折减比例将两项单独取峰的结果转换为组合峰值。''')
text('r54-height-along','''为考察设防水准下塔身各段的响应，另对IR120施加额定单风及额定风与设防情景EQ07的组合，分别记为W11和D11。两次独立计算仅相差双水平地震输入，故按分量相减得到该水准的地震扰动。以独立罕遇单震乘以两水准幅值比0.445154复核，混凝土顶节及钢塔首段各积分点的竖向应力增量差值绝对值均小于8.21×10⁻⁶ MPa。''')
text('r54-height-section','''图4-16采用同一组250帧。将31段混凝土塔与4段钢塔各段顶环外缘节点的两个水平位移分量分别平均，求合量后取峰。竖向应力增量取段内全部积分点S22增量的绝对峰值。对每个混凝土段，在底层单元中高处截取水平截面，将96个单元的竖向应力增量乘以相应截面面积，以积分点水平坐标为力臂求绕X、Z轴的弯矩并合成。该弯矩仅计混凝土实体的增量，未计入其他材料及初始应力，与表4-14的截面总弯矩定义不同。''')
image('r54-height-fig','图4-16　IR120额定风及设防情景下的位移、混凝土截面弯矩增量和竖向应力增量','profile35.png')
text('r54-height-gradient','''由单风变为设防组合时，158 m处的段顶环位移峰值由2.0359降至1.9513 m，112 m处两者均约为1.0082 m。钢塔首段竖向应力增量绝对峰值分别为118.002和118.001 MPa。0.455 m截面的弯矩增量峰值分别为285.458和285.456 MN·m，109.55 m截面分别为88.057和88.056 MN·m。两处均由起震后较早的响应控制，分别出现在风时程60和57 s。
为检验统计时段对判断的影响，将地面两水平加速度分量的平方和按0.005 s间隔作梯形积分，取累积值由总量的5%增至95%的区间。对应震时程76.385～137.975 s，含61个整秒场。仅在该区间内分别取峰，31个混凝土截面组合弯矩增量峰值均高于单风，增幅为6.22%～10.78%。其中0.455 m处由219.548升至241.746 MN·m，109.55 m处由71.305升至75.742 MN·m。''')
text('r54-height-link','''以109.55 m截面为例，风时程126 s对应震时程96 s。此时风、震弯矩增量模长分别为63.090和24.315 MN·m，两向量夹角余弦为0.380，合成后达到该区间的峰值75.742 MN·m，仍低于全时段单风峰值。限定时段有助于识别地震输入较强时的需求变化。评价全程最大需求则仍应保留完整时程。''')
text('j21-design2','''风速取9.344、11.400、15.000、19.202和24.000 m/s。各档均采用正常湍流和相同随机种子，分别生成全场入流与风轮气动时程。对36段塔身上下端施加两个方向的等效节点力，并在160 m参考点施加气动合力及合矩。组合工况在风时程30 s引入按第3.6节7度罕遇研究情景首阶目标定幅的双水平EQ07，保持风时程连续。各档组合、单震及四档非额定单风均来自独立动力步。额定单风的分离与复核见第4.6.6及4.6.7节。''')
text('j21-definition','''表4-17取与表4-14一致的计算窗口与截面定义。绝对加速度由相对加速度和同一时刻的地面加速度逐分量相加后求水平合量。参考点位移、加速度与结合部两侧截面弯矩分别取峰。''')
rows=bs['j21-overall']['rows']
for idx,case,name in [(7,'C11','组合'),(3,'W11','单风')]:
    q=five['100',case]
    rows.insert(idx,[name,'11.400',val(q,'U_m',4),val(q,'Aa_m_s2',4),val(q,'CT_M_max_MNm'),val(q,'S_M_max_MNm')])
assert [q[1] for q in rows[2:7]]==[q[1]for q in rows[7:]]
image('j21-four','图4-18　原构造五档正常湍流下单风与风震组合的同窗响应峰值','five_winds.png')
text('j21-fourmom','五档风速从低到高排列，加入地震后混凝土侧合弯矩峰值的相对增幅依次为34.30%、11.60%、11.98%、5.32%和2.89%。由额定风速增至15 m/s，增幅略有回升，组合绝对峰值却由89.046降至77.194 MN·m。这是因为单风基准也随风速改变。')
idx=cs[4].index(bs['v25-ch4-summary-title'])
cs[4][idx:idx]=[
    par('j21-ring-method','''选取8个段顶环。图4-19中，F11和C11分别为额定风与多遇、罕遇地震的组合，环上单风W11和罕遇单震E07由两组合逐分量分离。将混凝土环48个或钢环24个节点的水平相对加速度按分量平均，加回地面加速度后取合量。各环及160 m参考点均按0.025 s取样并保留末帧，共9 961个时刻。'''),
    fig('j21-ring','图4-19　额定风及EQ07不同输入下的环平均与参考点水平绝对加速度峰值','ring_profile.png'),
    par('j21-ring-result','''额定风与罕遇情景组合下，两构造的8个观测环均在112 m处达到最大的环平均峰值。原构造和IR120在该处分别为3.3084与3.2979 m/s²，是同采样参考点峰值的1.81和1.80倍。两构造的交界环均在风时程144.750 s取峰，参考点则在126.725 s取峰。塔顶加速度难以单独反映交界处的惯性需求。环平均值无法反映单个节点的极值，局部应力见第五章。''')]
summary=bs['v25-ch4-summary']['text']
text('v25-ch4-summary','''（1）三档风速的六种子样本中，11.4 m/s时塔底合弯矩峰值均值最大，单次最大值出现在9.344 m/s极端湍流组。该样本的31段毛截面名义弯曲需求在约60 m处最大。
'''+summary[summary.index('（2）'):summary.index('（4）')]+'''（4）整塔模型五档正常湍流与同一罕遇情景EQ07组合时，原构造的参考点位移及混凝土侧合弯矩峰值均由9.344 m/s样本控制，参考点绝对加速度峰值则由24 m/s样本控制。额定组合下，112 m交界环和160 m参考点的加速度峰值相差18.025 s。
（5）IR120在额定风与设防地震组合下，近塔底和近交界处的混凝土弯矩增量全窗峰值与单风接近。取双水平地面加速度平方和累计积分的5%～95%时段，31个混凝土截面的组合峰值均超过同窗单风。两种统计时段分别反映全程最大需求和地震主要作用期间的变化。''')
text('b0797','''（3）整塔模型在不同风速下的组合响应由不同指标控制。固定EQ07罕遇研究情景及起震时刻，五档正常湍流中，原构造参考点位移及混凝土侧合弯矩的最大峰值分别为2.6214 m和96.188 MN·m，均出现在9.344 m/s，参考点绝对加速度最大峰值为2.1395 m/s²，出现在24 m/s。额定组合下，112 m交界环平均水平绝对加速度峰值为同采样参考点的1.81倍。对IR120额定风与设防地震组合，近塔底和近结合部的混凝土弯矩增量全时段峰值与单风接近，而在地面加速度平方和累计积分5%～95%时段内分别提高10.11%和6.22%。''')
text('v31-con-fat','''（4）单纯加厚内环能够降低法兰全区的等效应力峰值，但外缘需求同时上升。内环由100 mm加厚至120 mm后，五档正常湍流与罕遇情景EQ07组合的全法兰保存帧峰值降低6.18%～6.21%，外缘峰值增加5.34%～6.31%。其中额定组合的全区峰值降低6.18%，外缘峰值提高5.89%。考虑板厚对名义屈服强度的影响，该组合的峰值应力比由1.1453升至1.1473，其他四档亦未降低。构造选择需同时核查内侧承压带、锚固圈与外缘的受力变化。名义应力比超过1表明需进一步核实局部弹塑性响应，仅凭线性扰动结果无法确定实际屈服范围或接缝破坏。''')

bs['toc-reset-078']['text']='　　'+bs['r53-native-history-head']['text']
text('s2-rotor',bs['s2-rotor']['text'].replace('详细整塔前两阶','R57详细整塔前两阶'))
text('r50-eq-004',bs['r50-eq-004']['text'].replace('4.6.6、4.6.7节','4.6.6、4.6.7及4.6.9节'))
text('v335-dyn-source',bs['v335-dyn-source']['text'].replace('第5.2节','第5.2及5.3节'))
text('j21-four',bs['j21-four']['text'].replace('风震组合','风与地震荷载组合'))
tab[5][-1]='额定单风由组合分离，其余独立计算'
tab[-1][-1]='原构造设防组合由分量重建，IR120另算设防组合'
text('ml18-improvement-window',bs['ml18-improvement-window']['text']+'\n两构造的额定单风对照均由多遇与罕遇组合逐分量分离。原构造的额定风与设防地震组合由同一风扰动和设防地震扰动重建。IR120另行独立计算额定单风及设防组合，校核参考点响应与法兰逐帧峰值。')
text('v31-con-fat-result',bs['v31-con-fat-result']['text'].replace('在14项','在BF8降阶模型的14项').replace('固定7度','在同一降阶模型中固定7度'))
for b in sum(cs,[]):
    if b.get('figure_asset'):
        b['figure_caption_match']=b['text']
        file=b['figure_asset']
        data={'fig/profile35.png':'height13/data/profile_peaks.csv','fig/five_winds.png':'paper/fig/five_winds.csv','fig/ring_profile.png':'paper/fig/ring_profile.csv','fig/windhist13.png':'paper/fig/phase13_sources.json'}.get(file)
        if data:b['evidence_scope']=dict(kind='V13 modal response postprocessing',source=data)
        if 'j13_' in file:b['evidence_scope']=dict(kind='V13 joint data plot',source='paper/jointfig13.py')
        if 'viewerR/' in file:b['evidence_scope']=dict(kind='Abaqus Viewer',source=file)
assert len(set(b['id'] for c in cs for b in c))==sum(map(len,cs))
target.mkdir(exist_ok=True)
(target/'manuscript-advisor-v31.json').write_text(json.dumps(m,ensure_ascii=False,indent=2),encoding='utf8')
print('V13',list(map(len,cs)))
