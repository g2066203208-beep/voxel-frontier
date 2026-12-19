"""Apply to the immutable V31-R52-06 manuscript. Writes V31-R52-07 files here only."""
from pathlib import Path as P
import json,sys,hashlib,csv,re,runpy
v=P(__file__).resolve().parent
h=v.parent
src=P(sys.argv[1])
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
assert sha(src)=='8186fe8fa24cd090156bcac51cc478a84f2fb7636a6ef547dd458749791e59c1'
base=json.loads(src.read_bytes())
m=runpy.run_path(str(v/'loads/proposed.py'))['apply'](base)
ch=m['chapters']
for x in [4,5]: ch[x]['blocks']=runpy.run_path(str(v/'analysis/patch.py'))['apply'](ch[x]['blocks'])
def block(i,j):return ch[i]['blocks'][j]
def settext(i,j,t):block(i,j)['text']=t
def get(i,j):return block(i,j)['text']
def sub(i,j,old,new):
 t=get(i,j);assert t.count(old)==1,(i,j,t[:45])
 settext(i,j,t.replace(old,new))
byid={b['id']:b for c in ch for b in c['blocks']}
def edit(id,term,repl):
 b=byid[id];assert term in b['text'];b['text']=b['text'].replace(term,repl)
byid['b0139']['text']='''风轮推力主要从塔顶传入，地震惯性力则沿塔高分布。对于截面和材料随高度变化的混合塔筒，塔顶位移或塔底弯矩能否代表钢混结合部的受力需求，是评价过渡构造时需要回答的问题。本文以10 MW参考风力机和158 m混合塔筒为对象，研究风与地震作用下的整体动力响应、结合部传力及法兰内环加厚的效果。
建立包含112 m预应力混凝土段、46 m钢段和风轮—机舱组件的有限元模型。原型复现模型的一阶频率与文献数值相差0.79%。低预压详细整机的前四阶频率为0.1540、0.1546、0.5269和0.5723 Hz，前两阶以塔筒水平弯曲为主，后两阶以叶片运动为主。根据风速统计和运行状态选择风荷载，分别考察设防烈度与地震水准。保留起震前风荷载及双向地震动相位，采用30阶降阶模型筛选工况，再用整塔模态动力分析比较代表工况。
对于内环厚度为120 mm的构造，在额定风速正常湍流下加入EQ04地震动后，160 m参考点位移与塔底倾覆弯矩峰值较同窗单风分别降低1.25%和2.29%，绝对加速度与基底水平合反力峰值分别提高16.93%和10.95%。在风时程第57 s，风与地震引起的弯矩在近塔底处部分抵消，在结合部附近相互增强。按混凝土轴向应力积分估算，0.455 m和109.55 m截面的弯矩较同刻单风分别降低9.90%和提高5.39%。
过渡法兰外缘的动力扰动较大，计入预压与重力初态后，原构造由内侧承压带的径向弯曲控制。内环由100 mm增至120 mm后，单风、单震及组合下全法兰重建等效应力的保存帧峰值分别降低6.85%、7.72%和6.74%，控制位置移至锚固带。考虑板厚对应的名义屈服强度后，组合峰值应力比仅降低0.417%，外缘应力峰值反增5.67%。因此，评价构造改进需同时检查初态、控制位置和相邻区域。上述结果限于给定输入与模型状态，线性模态扰动不能用于判定累积塑性或接缝破坏。'''
byid['b0142']['text']='''Wind thrust enters a hybrid tower mainly at its top, whereas seismic inertia acts along its height. This study examines whether global response measures capture demand at the steel–concrete transition of a 158 m tower supporting a 10 MW reference turbine.
The model includes a 112 m prestressed concrete shaft, a 46 m steel section and a rotor–nacelle assembly. The first frequency of the reproduced prototype differs from the published numerical value by 0.79%. The detailed model at low prestress has frequencies of 0.1540, 0.1546, 0.5269 and 0.5723 Hz. Tower bending dominates the first two modes and blade motion the next two. A 30-mode reduced model screens load cases. Full-tower modal analyses retain the wind history before shaking and both horizontal ground-motion components.
For a 120 mm inner ring, adding record EQ04 to normal turbulence at rated wind speed reduces peak displacement at 160 m and peak base overturning moment by 1.25% and 2.29% relative to wind alone over the same interval. Peak absolute acceleration and horizontal base reaction rise by 16.93% and 10.95%. At 57 s, wind and seismic bending moments partly cancel near the base but reinforce each other near the transition. Moments estimated from concrete stresses fall by 9.90% at 0.455 m and rise by 5.39% at 109.55 m relative to wind alone at that instant.
Including gravity and prestress shifts the critical region from the outer rim to the inner bearing zone. Increasing the ring thickness from 100 to 120 mm shifts the critical point towards the anchors and reduces peak reconstructed equivalent stress across the flange by 6.85%, 7.72% and 6.74% under wind, earthquake and combined loading. Under combined loading, the peak stress ratio falls by only 0.417% after accounting for thickness-dependent nominal yield strength, while outer rim stress rises by 5.67%. Linear perturbations cannot establish cumulative plastic strain or joint failure.'''
settext(1,29,'Wang等[30]分别计算了160 m级混塔在强风和不同水准地震下的响应，并针对罕遇地震下混凝土段受拉的问题调整预应力。Wang等[33]进一步研究了混塔在风与地震共同作用下的动力响应。前者关注接缝压紧状态，后者涉及两类荷载的同时作用。对于预压下已经受弯的过渡法兰，还需考察两个问题。风与地震引起的弯矩在同一时刻如何随高度改变方向？降低原控制点应力后，其他传力部位会不会成为新的薄弱处？')
settext(1,39,'（2）组合效应沿高程的变化。风轮推力和塔身惯性力的空间分布不同。不同高度的峰值差异既可能来自峰值时刻不同，也可能来自同一时刻风、震弯矩方向不同。需在相同结构状态下分别比较同窗峰值和同刻截面响应。')
sub(1,45,'识别位移、加速度、截面内力及材料应力的候选控制部位。','辨别各指标的控制工况，再用同一时刻的弯矩分量解释沿高需求的变化。')
sub(2,89,'本文采用文献数值模型进行整体低阶动力特性对比。','本文以文献[9]的数值结果核对原型首阶频率，再对详细模型分别检查振型方向和部件运动。两项比较的对象和作用不同。')
sub(2,112,'其多阶识别方法可供参考，频率不能作为本模型的直接验收目标。','该文有限元模型以偏心质量和转动惯量表示上部组件，未保留本文的柔性叶片自由度。将其实测第二、三阶与本文同序号的整机模态直接配对，会把不同部件的运动混为一谈。')
sub(2,135,'与文献第一弯曲形状的MAC均约0.9997','与文献第一弯曲形状的MAC均约0.9997')
sub(3,141,'图3-28所示的塔筒','塔筒')
sub(3,214,'该段用于检验风载起始响应。','该段用于检验风载起始响应。风轮合力、力矩及塔身分布风阻向结构模型的传递路径见图3-28。')
edit('r50-eq-004','第四章采用降阶模型计算，低预压详细整塔的短时单独风荷载对照见图3-27。','第四章采用BF8降阶模型筛选组合工况，第4.6.6、4.6.7节另对原构造和内环加厚构造开展整塔模态动力分析。图3-27仅比较低预压模型的单风起始响应。')
sub(3,353,'时间域保留原风载和地震双向分量，不用发生概率缩放荷载。','风速分箱与地震强度区间的联合权重用于描述工况出现的相对频率。设计组合系数作用于相应的设计效应。动力计算则保留风荷载前史及地震动两水平分量的符号与相位，输入幅值由风况和目标谱确定。')

for i,j,txt in [
 (2,73,'表2-7列出各模型的比较条件与结果。'),(2,107,'图2-8按同一高度坐标比较两向振型与文献形状函数。'),(2,109,'各部件的相对贡献见图2-9。'),(2,117,'图2-10给出两种离散尺度下的累计有效质量。'),
 (3,166,'图3-21按风速和湍流模型比较整机峰值响应。'),(3,276,'统一调幅对七波平均谱的影响见图3-34。'),(3,281,'表3-23比较两组候选记录的拟合误差。'),(3,292,'各风况的组内离散程度见表3-25。'),(3,303,'表3-27汇总全高风阻，图3-37给出其沿高分布。'),(3,327,'图3-40将气动外力矩时程与频谱相对应。'),(3,329,'表3-32比较两档风速下的瞬态响应。'),(3,347,'各情景的拟合结果见表3-35和图3-41。'),
 (4,40,'两种风输入下的七组记录对照见图4-1。'),(4,58,'三类工况的场输出极值见表4-4。'),(4,73,'三项需求对阻尼与起震时刻的敏感性见图4-7。'),(4,83,'图4-9给出配置排序的变化，表4-8列出对应的加速度控制值。'),(4,93,'图4-10对比调幅前后的控制台站。'),(4,121,'首阶匹配与短周期谱值的差异见图4-13。'),
 (5,55,'三类计算的应力输出及控制点见表5-5。'),(5,61,'图5-4给出该路径上各应力分量的板厚分布。'),(5,66,'图5-5给出了所选材料点的塑性应变历程。'),(5,72,'各传力位置与控制区域的关系见表5-8。'),(5,79,'各厚度下的截面指标见表5-9。'),(5,82,'图5-6标出加厚范围及其与外环之间的过渡段。'),(5,90,'三种构造的径向应力沿板厚的变化见图5-7。'),(5,99,'表5-12分列重力末态与附加静力作用下的结果。')]:
 assert block(i,j)['kind']=='text',(i,j)
 settext(i,j,get(i,j)+txt)
sub(4,48,'位移的前两位峰值更为接近，表明位移控制工况的峰值间距较小。','图4-2中各项需求的排序并不一致，因而还需检查按位移选出的工况能否覆盖加速度峰值。')
sub(4,57,'上述时程均采用极端湍流风时程','图4-3、图4-4和图4-5均采用极端湍流风时程')
sub(5,90,'表中路径','表5-10中的路径')
settext(5,96,'由表5-11和图5-8可见，'+get(5,96))
settext(5,142,'表5-16显示，'+get(5,142))
settext(5,108,'图5-9　原构造与IR120单风及组合控制帧的重建等效应力（Pa）')
sub(5,148,'IR120的组合应力比仅改善0.417%，外缘峰值上升5.67%。','IR120的组合峰值应力比仅降低0.417%，外缘应力峰值上升5.67%。逐帧比较时，303对中有11对的名义应力比略有升高，增幅均小于0.07%。')
sub(4,144,'以风时程57 s、地震动27 s为同一相位','将风时程57 s与地震动27 s对齐')
sub(4,140,'这一结果适用于给定外载下的线性模态扰动。','若将单风与纯震的加速度峰值直接相加，所得1.0775 m/s²较同步计算峰值高35.29%。这是两个向量各自最大模长之和，只有两者同时达到峰值且方向相同时才能取到。该比较限于给定外载下的线性模态扰动。')
# Recompute the independent-peak comparison from the unrounded inputs.
z=next(x for x in csv.DictReader((h/'global/data/peak_decomposition.csv').read_text('utf-8-sig').splitlines()) if x['metric']=='Aabs_ms2')
pa=float(z['wind_peak'])+float(z['quake_peak'])
diff=100*(pa/float(z['comb_peak'])-1)
sub(4,140,'1.0775 m/s²较同步计算峰值高35.29%',f'{pa:.4f} m/s²较同步计算峰值高{diff:.2f}%')
sub(6,5,'塔底弯矩减小的同时，结合部附近的需求仍可能增加。','在风时程57 s，近底部和近结合部两个混凝土截面的风、震弯矩夹角余弦分别为−0.846和0.891。两个高度的弯矩变化方向相反，既有沿高分布的原因，也与两项作用的相对方向有关。')
sub(6,6,'改善0.417%。','降幅为0.417%。逐帧比较则有292对应力比降低，另11对略升，最大相对升幅约为0.067%。')
for k in ['ml18-ref71','sec17-reference']:
 b=byid[k];b['text']+=' '+' '.join(u for u in b['source_urls'] if u.endswith('.htm'))+'.'
edit('ch1-integrated-ref-150','2026-01-29.','2026-01-29[2026-12-19].')
edit('b0807','Climate Data Store.','Climate Data Store[2026-12-19].')
byid['b0860']['text']='[46] SCIPY DEVELOPERS. Interpolation on regular grids with interpn[EB/OL]. SciPy documentation[2026-12-19]. https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.interpn.html.'
byid['b0848']['text']='[47] ECMWF. ERA5: How to calculate wind speed and wind direction from u and v components of the wind?[EB/OL]. Copernicus Knowledge Base[2026-12-19]. https://confluence.ecmwf.int/pages/viewpage.action?pageId=133262398.'

block(2,57)['figure_asset']='./thesis-figures/V31-R52-07/R57_model_plate.png'
edit('b0142','A 30-mode reduced model screens load cases.','Seismic intensity and hazard level are varied separately. A 30-mode model screens load cases.')
edit('b0142','peak reconstructed equivalent stress across the flange','peak reconstructed flange stress in the saved frames')
edit('b0142','in the saved frames','in saved frames')
edit('b0142','peak reconstructed flange stress','peak reconstructed equivalent flange stress')
sub(2,85,'模态频率对比见图2-6，相关质量与模态参数列于表2-8。','频率见图2-6，质量和模态参数见表2-8。')
sub(2,99,'为区分频率差异与振型相似性的含义，对无阻尼线性化体系，','对无阻尼线性化体系，')
sub(2,102,'设B为叶片质量节点集合、R为全部RNA质量节点集合，则','设B、R分别为叶片和全部RNA质量节点集，则')
settext(3,157,'本节比较36组整机运行样本。图3-22和图3-33中的“风轮推力”均指低速轴推力通道RotThrust，反映轴向传力，须与叶片纯气动力区分。')
sub(3,270,'风轮推力','低速轴推力')
settext(3,278,'表3-22取TD=6.56 s，按原周期网格分别插值目标谱与5%阻尼RotD50七波平均谱。末两列为平均谱的2倍和4倍，区别于逐波拟合的K2、K4。第3、4阶谱加速度较高，但叶片位移占主导。评价各阶对塔筒响应的贡献还须考虑激励参与因子和测点模态系数。')
sub(3,281,'表3-23比较两组候选记录的拟合误差。','表3-23列出各倍率下均方根偏差较小的一组。')
sub(3,284,'以均方根偏差较小为准，两组候选中均选出SBT、CADA和CSA','各倍率下均以SBT、CADA和CSA组合为优')
sub(4,57,'图4-3、图4-4和图4-5均采用极端湍流风时程，竖向虚线为30 s起震时刻。','图4-3至图4-6均采用极端湍流风时程，竖向虚线表示30 s起震时刻。')
sub(5,61,'图5-4给出该路径上各应力分量的板厚分布。','板厚分布见图5-4。')
edit('r52-risk','帧数仅用于比较保存的离散结果，不能解释为超限持续时间或独立事件数。','帧数不代表连续超限时间或独立事件数。')
edit('b0860','Interpolation on regular grids with interpn','interpn')

m['online_revision'].update(version='V31-R52-07',base_commit='369550a28ac01608db83912eef75d20e15252e46',base_sha256=sha(src),scope='修正风速与地震谱表，区分不同层次的模型与输入。用同一时刻的弯矩矢量解释沿高差异，核查三类工况逐帧应力比、区域峰值及控制位置。')
m['publication_state']['label_zh']=m['publication_state']['label_zh'].replace('R52-06','R52-07')
m['publication_state']['evidence']+='/v07'
def write(n,o):(v/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n','utf8')
changes=[]
for c,oc in zip(ch,base['chapters'],strict=True):
 for b,a in zip(c['blocks'],oc['blocks'],strict=True):
  assert a['id']==b['id']
  if a!=b:
   field='figure_asset' if a.get('figure_asset')!=b.get('figure_asset') else 'rows' if a['kind']=='table' else 'text'
   changes.append(dict(chapter=c['id'],id=a['id'],before=a[field],after=b[field]))
write('changes.json',changes);write('manuscript-advisor-v31.json',m)
write('peak_check.json',dict(source='global/data/peak_decomposition.csv',row=z,independent_sum=pa,overestimate_relative_to_combination_pct=diff))
ledger=h/'ADVISOR_REQUIREMENTS_MASTER.csv'
rows=list(csv.DictReader(ledger.read_text('utf-8-sig').splitlines()))
for row in rows:
 k=row['编号']
 if k=='A36':row['落实答复']='在风时程57 s，近塔底和近结合部混凝土截面的风震弯矩夹角余弦为−0.846和0.891。前者部分抵消，后者增强。该比较仅计混凝土贡献。法兰分列动力扰动、初始应力和重建总应力。'
 if k=='A38':row['落实答复']='单风、单震、组合的法兰峰值分别降低6.85%、7.72%、6.74%。303对保存帧中，等效应力最大值均降低，名义应力比有292对降低、11对微升。组合峰值应力比仅降低0.417%，外缘应力峰值提高5.67%。'
 if k in ('A36','A38'):row['证据定位']+='；H/2026-12-19-advisor-scope/v07/analysis/'
 for key in row: row[key]=row[key].replace('V31-R52-06','V31-R52-07')
with (v/'ADVISOR_REQUIREMENTS_MASTER.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
print(len(changes),'blocks',diff)

