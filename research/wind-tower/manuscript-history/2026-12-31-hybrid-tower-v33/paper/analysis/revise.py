"""Rebuild the review manuscript from the immutable V32 chapter blocks and saved checks.
python V33/paper/analysis/revise.py V32_print/source/manuscript.json
"""
import re,json,sys,csv,collections,hashlib,math
from pathlib import Path as P
from copy import deepcopy
root=P(__file__).resolve().parents[2];src=root/'source';data=root/'paper/data';ev=src/'evidence'
def read(n):
 with (data/(n+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def dump(p,d):
 p.write_text(json.dumps(d,ensure_ascii=False,indent=1)+'\n',encoding='utf-8')
def save(n,head,rows):
 with (ev/(n+'.csv')).open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.writer(f);w.writerow(head);w.writerows(rows)
base=P(sys.argv[1]);assert hashlib.sha256(base.read_bytes()).hexdigest()=='146579fadb782f878fa312786609eb01db2054ec6e531de9d5d54f877080ebda'
orig=json.loads(base.read_bytes());m=deepcopy(orig)
m['online_revision']='v33.1-20261231';m['publication_state']='review_only'
cc=m['chapters'];B=[c['blocks'] for c in cc];add=collections.defaultdict(list)
def b(k,tx,kind='text',**rest):
 ar=add[k];v=dict(id='v33-%s-%03d'%(k,len(ar)+1),kind=kind,text=tx,has_media=kind=='figure',has_math='equation_latex'in rest,**rest);ar.append(v);return v
def hdr(k,s):b(k,s,'h3')
def para(k,*ss):
 for t in ss:b(k,t)
def tbl(k,n,c,e,rows,widths,note):
 assert len(widths)>1 and all(len(r)==len(widths) for r in rows)
 b(k,'表'+n+'　'+c,'caption',en=e);b(k,'','table',rows=rows,widths=widths)
 if note:b(k,'注　'+note,role='note')
def fig(k,n,c,e,name):
 text='图'+n+'　'+c
 assert (src/'figures'/(name+'.png')).exists()
 b(k,text,'figure',en=e,figure_asset='figures/'+name+'.png',figure_caption_match=text)
def eq(k,n,s):b(k,'（'+n+'）',equation_latex=s,equation_label=n)
def replace(ch,i,s):B[ch][i]['text']=s
def signed(v,n=3):
 a=float(v)
 if abs(a)<.5*10**-n:return f'{0:.{n}f}'
 return f'{a:+.{n}f}'.replace('-','−')
def grouped(s):return f'{int(s):,}'.replace(',',' ')
def refno(t):return int(re.match(r'\[(\d+)\]',t)[1])
# Shift existing labels and cross references, independently of the new text.
def renum(text):
 def f(q):
  a,c,n=q.groups();num=int(n)
  if c=='4':
   if a=='图'and num>=12:num+=1
   if a=='表'and num>=24:num+=1
  if c=='5':
   if a=='图'and num>=11:num+=3
   if a=='表'and num>=18:num+=3
   if a=='（'and num>=22:num+=3
  return a+c+'-'+str(num)
 text=re.sub(r'(图|表|（)([45])-(\d+)',f,text)
 text=re.sub(r'(?<!\d)4\.6\.5(?!\d)','4.6.6',text)
 return re.sub(r'(?<!\d)5\.4\.8(?!\d)','5.4.11',text)
for ch in B:
 for v in ch:
  if v['kind']=='reference':continue
  for attr in ['text','figure_caption_match']:
   if attr in v:v[attr]=renum(v[attr])
  if 'rows'in v:v['rows']=[[renum(x)for x in r]for r in v['rows']]
  if v.get('equation_label'):v['equation_label']=v['text'].strip('（）')
# Bilingual abstracts. Use similar lengths and the original paragraph structure.
replace(0,2,'钢—混凝土混合塔筒在材料和截面突变处传递上部荷载与预应力。塔顶位移达到峰值时，交界处的弯矩可能已经回落。局部加厚也可能在降低本构件应力的同时增大邻接构件的应力。本文以158 m混合塔筒和10 MW参考机组为对象，研究风与地震作用下不同部位的控制时刻及局部改型引起的应力重分布。')
replace(0,3,'建立含预应力筋与柔性叶片的整机有限元模型，核对首阶频率、模态截断及取样间隔。在同一平衡态上组合风与双水平地震动引起的有符号响应增量。11.4 m/s正常湍流风与七度设防候选记录D05组合时，法兰弯矩增量比塔顶环位移提前34.25 s达峰。改用D07后两者同帧达峰，最大绝对加速度所在高度由123.50 m移至112.10 m。')
replace(0,4,'以各项响应峰值的低估率为约束，利用弯矩和等效应力的平方包络，选取不同采样间隔下共用的复核时段。在630组停驻风与地震组合中，固定风及初始应力，地震响应倍率在0.3125～1内连续变化。仅按0.25 s数据选段再补读段内0.05 s应力，191组的峰值低估超过1%。联合两种间隔选取1 555段后，三个截面弯矩和法兰内外区监测应力均满足1%限值，段数达到逐组下界。连续检验后顺序删段也能达到该下界。')
replace(0,5,'将法兰弯曲应力变化分为截面模量、平衡弯矩和动力弯矩三项。固定筋端位置，内悬臂由100 mm增厚至103.844 mm时，控制截线的弯曲应力幅值仅降低0.750 MPa。另将混凝土顶节中部壁厚由457 mm增至467 mm，单风、单震和风震组合下其主拉应力峰值均降低，法兰外区等效应力峰值在单风和组合下增加，单震下降低。在D05组合峰时，四套网格的法兰外区峰值增加0.133～0.552 MPa，体积均值却降低0.315～0.328 MPa。平衡态与动力增量的偏应力内积增大，解释了两项等效值各自减小而总等效应力升高的现象。')
replace(0,6,'混合塔筒，风与地震荷载，动力响应，峰值误差，应力重分布')
replace(0,8,'In a hybrid wind turbine tower, bending at the steel–concrete connection can peak well before tower-top displacement. Local thickening can also raise the stress in an adjacent component. This study examines the timing of critical responses and stress redistribution in a 158 m tower supporting a 10 MW reference turbine under wind and earthquake loads.')
replace(0,9,'A finite element model included prestressing tendons and flexible blades. Checks covered the first natural frequency, modal truncation and sampling interval. Signed response increments due to wind and two horizontal ground-motion components were combined about the same equilibrium state. Under normal turbulence at 11.4 m/s and record D05, scaled for an intensity VII design-level scenario, the flange bending moment increment peaked 34.25 s before the top-ring displacement. With record D07 the peaks coincided, and the largest absolute acceleration shifted from 123.50 to 112.10 m.')
replace(0,10,'Envelopes of squared bending moments and equivalent stresses were used to bound peak underestimation and select common time intervals. For 630 parked combinations, the earthquake multiplier varied continuously from 0.3125 to 1 at fixed wind and initial stress. Selecting intervals from 0.25 s samples and then reading 0.05 s stresses within them led to errors above 1% in 191 cases. Joint selection retained 1,555 intervals and met the 1% limit for moments at three sections and monitored stresses in both flange regions. This count attained the sum of the case-specific lower bounds. Sequential deletion with continuous checks attained the same count.')
replace(0,11,'Changes in flange bending stress were resolved into contributions from the section modulus, equilibrium moment and dynamic moment. Thickening the inner cantilever from 100 to 103.844 mm at fixed tendon ends reduced the bending stress magnitude by only 0.750 MPa at the sizing section. Separately, increasing the mid-height wall thickness of the uppermost concrete segment from 457 to 467 mm reduced its peak tensile stress under wind, earthquake and combined loading. The outer flange peak rose under wind and combined loading but fell under earthquake loading. At the combined peak with D05, four meshes gave increases of 0.133–0.552 MPa in the outer flange peak and decreases of 0.315–0.328 MPa in its volume average. At the critical point the inner product of the equilibrium and incremental deviatoric stresses increased enough to offset the decrease in each equivalent stress magnitude.')
replace(0,12,'hybrid wind turbine tower, wind and earthquake loads, dynamic response, peak error, stress redistribution')
# The indices in square brackets refer to the original bibliography until the final pass.
para('prior','邢国华等[113]对轮毂高度160 m的在役混塔研究了单风、单震及风震共同作用下的沿高响应。该文在混凝土塔段内识别出薄弱区，并以超高性能混凝土替换局部材料，比较位移、加速度、钢筋应力和混凝土损伤。其薄弱区位于钢转换段以下。本文考察112 m处钢壁、过渡法兰和混凝土顶节之间的传力，分别记录构件内的应力变化及邻接区域内的峰值迁移。')
B[1][44]['rows'].insert(-2,['邢国华等[113]','风震作用下的预应力混合塔筒','混凝土薄弱段识别与局部材料替换'])
B[1][38]['text']=B[1][38]['text'].replace('连续取值本身并非新问题。','Agarwal等[126]将满足给定相对损失的候选对象按方向分组，所选代表集须与每一组相交。混塔时程的复核还需考虑初始应力、风震分量的正负及不同采样间隔下的共同读取成本。')
replace(1,49,'（3）增加局部厚度既改变截面模量，也改变平衡内力和动力增量。各项变化在多大程度上抵消了增厚的作用？混凝土顶节受拉减轻时，相邻法兰的应力怎样沿周向和厚度重新分布？更换网格或单独施加风、地震时，哪些变化仍能观察到？')
replace(1,55,'（4）沿钢塔底节、法兰内外区、混凝土顶节和筋束比较不同构造与材料参数下的响应。在相同网格内配对计算顶节增厚前后的单风、单震与组合响应，以对应区均值、厚向分布和控制点应力张量解释局部变化。利用静力场和少数动力场估计改型后的应力，另以接触开距、压力与等效塑性应变讨论可能的失效形式。')
# Chapter 4, after the simultaneous selection results.
hdr('interval','4.6.5 地震响应倍率的离散取值与连续区间检验')
para('interval','在有限个倍率上分别寻找峰值，能否同样满足整个区间的精度要求？按文献[126]中代表集与覆盖条件的关系，对每项响应及给定倍率，将至少含有一个合格时刻的时段组成集合。合格时刻的响应幅值不低于该倍率下峰值的99%，故平方量的下限应取峰值平方的98.01%。每一集合至少选中一段，若同一段同时满足多项要求，读取时只计一次。本文以三个截面弯矩及法兰两区监测应力共同确定合格段，保留每段内的应力细帧。','以第4.6.4节的630组风震输入作对照。在地震响应倍率区间内等距取值，保留两个端点。第一种方法保留各倍率下五项响应首次达峰的时段，再合并重复段。第二种方法仅在这些离散倍率上求满足1%限值的最少段数。采用相同的连续倍率区间检验两种结果，见表4-24。')
z=[q for q in read('grid_summary') if q['wind']=='W'];assert len(z)==5 and all(q['num_cases']=='630' for q in z)
tbl('interval','4-24','不同倍率取值数下的复核段数与连续区间超限组数','Retained intervals and violations over the full multiplier range',
 [['倍率数','取峰段数','超限组数','离散最少段数','超限组数','段数不足组数']]+[[q['grid_size'],grouped(q['peak_blocks']),q['peak_failed'],grouped(q['grid_min_blocks']),q['grid_failed'],q['unavoidable']]for q in z],[15,23,21,31,23,30],
 '第3列对应保留各项峰值所在段，第5列对应仅在离散倍率上最小化所得的一组解。第6列统计离散最少段数低于连续区间下界的工况，改变段的位置也无法在相同段数下消除超限。')
para('interval','取33个倍率时，直接保留峰值段需2 289段，全部工况均符合限值。若只保证33点处满足限值，总用量可降至1 549段，但有6组的段数低于连续区间所需下界。图4-12给出其中一例。50 m/s停驻风采用第2号风场、偏航角−8°，记录R07按反向输入，风启动50 s后起震。按离散倍率选出的四段在相邻两点处均合格，两点之间却有一个局部峰值未被充分覆盖。')
fig('interval','4-12','两个相邻地震响应倍率之间混凝土顶节合弯矩增量的峰值低估率','Peak underestimation between adjacent multipliers in the uppermost concrete segment','interval_check')
para('interval','在倍率0.4517122处，完整存档的合弯矩增量于109.75 s达到47.316 MN·m，四段内最大值为46.805 MN·m，低估1.078%。补入从109.50 s开始的第238段后，读取值达到46.865 MN·m，低估率降为0.952%。满足读数精度并不要求所选时段包含每一处精确峰时。','进一步从17个等距倍率的2 274个峰值段出发，按时间顺序逐段试删。每次删除后，若五项响应在整个倍率区间均满足限值，则保持删除，否则恢复该段。从早到晚删至1 555段，达到第4.6.4节给出的下界。与联合求解相比，495组所选时段完全相同，另135组的段数相同而位置不同。反向删除需1 556段。若删除时仅检验17个离散倍率，按正、反顺序各有11组、10组在连续区间内超限。上述比较说明，在本批工况中，连续检验足以使简单的正序删除达到相同用量。逐组下界则给出了判别能否进一步减少时段的依据。')
B[4][285]['text']=B[4][285]['text'].replace('全板误差还需同帧端点极值等空间信息。','按时间顺序试删并在每一步检查连续区间，同样得到1 555段。两个强风组合算例虽能由监测点找准峰时，法兰外区峰值仍分别低估1.498%和2.532%。')
# Ch.5, maintain separate baselines for flange mesh and loading.
replace(5,207,'钢底加厚后，钢底等效应力由132.161降至130.198 MPa，法兰外区由152.922升至153.370 MPa。混顶增厚后，混顶最大主应力由26.369降至26.190 MPa，外区却升至153.465 MPa。这两项变化小于表5-6中不同网格所得绝对峰值之差。以下以混凝土顶节为例，分别在每一套网格上对原塔与改型作差。')
replace(5,210,'钢底壁厚、钢底屈服参数及混顶弹性模量的单项对照采用上述一组风震输入。以下对混顶增厚分别作单风、单震和风震组合的配对比较。')
k='wall'
hdr(k,'5.4.8 混凝土顶节增厚前后的单风、单震与组合响应')
para(k,'原塔受拉较大的部位在混凝土顶节外侧。为考察相邻塔壁的抗弯刚度对局部受拉的影响，选用保持承托面尺寸和外轮廓的增厚方式。在109.20、109.90、110.60、111.30、112.00 m五个标高上，内壁向塔轴方向分别移动0、7.5、10、7.5和0 mm。顶面壁厚仍为500 mm，底面仍为414 mm。若将中部截面近似为外半径为R、壁厚为t的圆环，其关于水平形心轴的惯性矩为')
eq(k,'5-22',r'I(t)=\frac{\pi}{4}\left[R^4-(R-t)^4\right]')
para(k,'式中，R为2.605 m。将t由457 mm增至467 mm，按式（5-22）计算的惯性矩由19.448增至19.757 m⁴。弹性模量不变时，名义抗弯刚度增加1.590%。该10 mm增量取作考察壁厚影响的试算步长，按单元参考体积和混凝土密度计算，顶节质量增加564.22 kg。圆环公式针对110.60 m截面，不能直接给出靠近承托面处的应力降幅。','取沿厚度三层的法兰，钢塔周向24等分，混凝土顶节周向48等分。分别从原塔及增厚塔各自的张拉与自重平衡末态出发，取前30阶模态，以0.005 s步长计算11.4 m/s正常湍流风、七度设防候选双水平地震记录D05及二者的同步组合。组合中第30 s起震。单风与组合取30.000～134.995 s，单震取0～104.995 s，三个观察窗各有421个场输出时刻。表5-18按同一网格和同一输入配对，差值取增厚减原塔。')
pk={(q['case'],q['part']):q for q in read('peak_comparison')}
labels=[('S01','钢塔底节等效应力'),('inner','法兰内区等效应力'),('outer','法兰外区等效应力'),('C31','混顶最大主应力'),('compression','混顶最小主应力'),('strand','单束最大轴向应力'),('PT','筋束合力 / MN')]
rr=[['部位与响应量','单风原值','变化','单震原值','变化','组合原值','变化']]
for p,lb in labels:
 row=[lb]
 for act in ['W','E','WE']:
  q=pk['G324_'+act,p]
  assert q['unit']==('MN' if p=='PT' else 'MPa')
  n=4 if p=='PT'else 3
  row.extend([f"{float(q['A']):.{n}f}".replace('-','−'),signed(q['peak_change'],n)])
 rr.append(row)
tbl(k,'5-18','混凝土顶节增厚前的响应峰值及增厚后的变化量','Original peaks and changes after thickening the uppermost concrete segment',rr,[37,20,15,20,15,20,15],
 '应力单位为MPa，筋束合力单位为MN。各项分别取峰。最小主应力保留负号，该行正差值表示受压幅值减小。合力先将同一时刻36根预应力筋的轴力相加，再取峰值。')
para(k,'三类荷载下混凝土主拉应力峰值均下降，受压幅值也减小。单风和组合下，钢塔底节的等效应力下降约0.044 MPa，法兰外区却上升约0.133 MPa。单震下，钢底增加0.036 MPa，法兰外区下降0.263 MPa。单束应力和筋束合力的变化均较小。','按组合时钟对齐三条时程，可核对组合峰值为何与同刻单风接近。原塔在组合时钟59.25 s达到钢底、法兰外区与混顶的各自峰值，此时地震动只持续了29.25 s。在组合外区控制点，同一时刻的单风应力为154.435 MPa，组合应力为154.520 MPa。单震自身的外区峰值出现在地震步63.50 s，折合组合时钟93.50 s，比组合峰时晚34.25 s。三类输入的峰值与出现位置须分别确定。')
hdr(k,'5.4.9 混凝土顶节受拉区的网格与取样范围')
para(k,'细化网格会同时改变积分点数量和距端面的距离。为了比较同一范围内的受拉变化，在111.30～112.00 m取壁厚外半部，沿周向划为48个等角区。加密时沿原单元边线划分子单元，将各子单元积分点的轴向正应力按参考体积加权，再取48个区均值中的最大值。每套网格内的原塔与增厚塔使用相同划分，按相同的相对壁厚位置配对。表5-19所列方案均采用六层法兰，钢塔周向48等分。')
va={(q['code'],q['model']):q for q in read('wall_controls')}
sg={q['case']:q for q in read('wall_signs') if q['window']=='all'}
rr=[['混凝土划分','单元','原塔','增厚后','差值','降低帧数']]
for tag,grid,element in [('G648','48×2×4','C3D8R'),('C96','96×2×4','C3D8R'),('R4','48×4×8','C3D8R'),('I4','48×4×8','C3D8I')]:
 a,c=[float(va[tag,u]['max_MPa'])for u in 'AB']
 assert all(float(va[tag,u]['max_time_s'])==59.25 and int(va[tag,u]['max_parent'])==162 for u in 'AB')
 rr.append([grid,element,f'{a:.3f}',f'{c:.3f}',signed(c-a),sg[tag]['down']+' / '+sg[tag]['n']])
tbl(k,'5-19','组合荷载下混凝土顶节外半壁的最大区均轴向拉应力','Maximum sector-averaged axial tension in the outer half of the concrete wall',rr,[29,25,22,21,19,25],
 '划分依次为周向、壁厚和高度方向的单元数。应力单位为MPa，差值按未舍入数据计算。前五列取59.25 s，末列逐帧比较原塔与改型各自最大的区均值。')
para(k,'四组的峰时均为59.25 s，控制区均与原网格第162号单元对应。增厚后，四种模型的区均峰值均降低0.151～0.184 MPa。细化壁厚和高度后，即使使用原塔归一化积分权重重算改型，减缩积分和非协调模式两组仍分别降低0.146、0.141 MPa。因此，仅改变积分权重不足以解释上述减幅。','原塔同一区域内的峰值由26.341降至19.701 MPa，绝对应力对厚度与高度划分及单元公式仍然敏感。图5-11显示混凝土顶节周向96等分时的最大主应力。原塔高拉应力集中在外侧上缘附近，增厚后降幅较大的带状区域却在其下方。图中为各积分点主应力及其差值的节点外推显示，表5-19则使用轴向分量的区均值。')
fig(k,'5-11','59.25 s时混凝土顶节最大主应力及其变化','Maximum principal stress and its change in the top concrete segment at 59.25 s','joint_field')
para(k,'以周向48等分、壁厚两层的混凝土顶节为例，在111.65 m高度用单元中面投影面积作权重，将轴向正应力拟合为常数项及两个水平坐标的一次项。常数项对应轴力，一次项对应双向弯矩。剩余应力在该截面的加权轴力和弯矩均为零。组合峰时，墙体截面面积由6.959增至7.007 m²，轴向压力约57.77 MN，合弯矩由80.878降至80.850 MN·m。','原塔最大主应力所在单元的平均应力项与线性弯曲项分别变化+0.056和−0.065 MPa，二者合计仅−0.008 MPa。轴向正应力余项变化−0.176 MPa，主应力与轴向应力之差变化+0.005 MPa，合计主应力变化−0.179 MPa。截面轴力和弯矩的变化只能解释很小一部分减幅。余项还受局部约束、截面变形和离散方式影响。')
hdr(k,'5.4.10 法兰外区峰值与体积均值的反向变化')
para(k,'在表5-18的三层法兰模型上，先将法兰沿厚度增至六层，再依次将钢塔周向由24增至48等分、混凝土顶节由48增至96等分。每次均比较相同网格内增厚前后的结果。法兰以单元形心半径2.35 m划分内外区。在组合时钟59.25 s，四套网格均给出混顶最大主应力下降0.178～0.182 MPa，法兰外区等效应力峰值上升0.133～0.552 MPa。外区积分点等效应力的体积均值却下降了0.315～0.328 MPa，见图5-12。')
fig(k,'5-12','59.25 s时法兰外区最大等效应力与体积均值的变化','Changes in peak and volume-averaged von Mises stress in the outer flange at 59.25 s','flange_zone')
para(k,'按等效应力增量大于0.0001 MPa统计，外区升高部分仅占其体积的7.31%～8.85%。以六层法兰、钢塔及混凝土周向均为48等分的原塔为准，取混顶受拉最强的22个时刻，约占观察窗的5%。在同一批时刻，四套网格的混顶主拉应力峰值均下降，外区最大等效应力均升高。若只计两项变化绝对值均超过0.1 MPa的时刻，按图5-12顺序分别剩18、22、22和21帧。此处0.1 MPa仅用于检验小差值对统计的影响。','在完整的421个时刻内，两项变化方向相反的帧数分别为205、222、56和66。混凝土周向96等分时，若在上述22帧分别固定原塔外区控制积分点，改型应力升高的时刻由22个减为20个。峰值所在位置的改变会影响比较结果。这些帧出自同一时程，帧数占比只描述该观察窗。','三套六层模型在59.25 s均由同一条厚向截线控制，其半径为2.414 m，方位角为99.90°。图5-13将该处12个积分点按距法兰底面的高度排列。三组中，下半部六个积分点的等效应力全部下降，上半部前五个点升高，最上一个点又有小幅下降。峰值位于距底面86.86 mm处。仅查看上表面或厚向均值，均难以判断该点的应力变化。')
fig(k,'5-13','法兰外区控制截线的等效应力及其沿厚度的变化','Through-thickness von Mises stress and its change at the critical outer flange location','joint_profile')
para(k,'在上述控制点，平衡应力与动力应力增量各自的等效值均有下降，合成后却出现了较高的等效应力。设重力平衡末应力及动力增量的偏应力张量分别为g和d，Q为Mises等效应力，双点积表示同一坐标系内两个张量的内积。由等效应力的定义有')
eq(k,'5-23',r'Q^2(g+d)=Q^2(g)+Q^2(d)+3g:d')
para(k,'以总等效应力Q的下标A、B分别表示原塔和增厚塔，Δ表示按增厚减原塔作差。用式（5-23）在同一积分点的差除以总等效应力之和，得到')
eq(k,'5-24',r'Q_B-Q_A=\frac{\Delta[Q^2(g)]+\Delta[Q^2(d)]+3\Delta(g:d)}{Q_A+Q_B}')
para(k,'在两项均非零时，以偏应力内积除以两张量的范数之积，可衡量二者方向的一致程度。该比值越大，在两项幅值给定的条件下，合成后的等效应力越大。表5-20将式（5-24）分子的三项分别除以同一分母。各行中，原塔和改型的外区峰值时刻与控制积分点均相同。')
rr=[['输入','网格划分','平衡项','动力项','交叉项','总变化']]
for u in read('interaction_peaks'):
 tag,act=u['case'].split('_')
 grid={'G324':'3 / 24 / 48','G624':'6 / 24 / 48','G648':'6 / 48 / 48','C96':'6 / 48 / 96'}[tag]
 rr.append([{'W':'单风','E':'单震','WE':'组合'}[act],grid]+[signed(u[l],4)for l in ['grav_term','dyn_term','cross_term','delta_total_fixed']])
 assert int(u['peak_moved'])==0 and float(u['delta_G'])<0 and float(u['delta_D'])<0
tbl(k,'5-20','混顶增厚引起的法兰外区控制点等效应力变化','Contributions to the change in von Mises stress at the critical outer flange point',rr,[16,30,23,23,23,23],
 '单位为MPa。网格依次为法兰厚向层数、钢塔周向等分数及混凝土顶节周向等分数。单风与组合取59.25 s，单震取地震步63.50 s。交叉项来自平衡态与动力增量的偏应力内积。')
para(k,'取表5-20末行。第13452号单元第4积分点的平衡应力等效值由60.156降至59.769 MPa，动力增量等效值由127.021降至126.925 MPa。两张量的归一化内积由0.239增至0.257，交叉项贡献+0.7826 MPa，超过两个平方项合计0.2303 MPa的降幅。总等效应力遂由152.991增至153.543 MPa。若每帧均跟踪该帧原塔控制点，在421个时刻中，只有14个时刻出现两项各自下降、总值反而增加的现象。','三层法兰单震下，外区控制点位于方位角159.90°处，两个平方项合计贡献−0.4459 MPa，交叉项仅贡献+0.1824 MPa。该记录的421个保存时刻中，法兰外区最大等效应力均降低，降幅为0.214～1.261 MPa。可见单独增加混凝土顶节壁厚，对相邻法兰的影响随荷载、位置与时刻而变。')
B[5][212]['text']=B[5][212]['text'].replace('上述比较未计入','混凝土顶节中部增厚10 mm后，三类荷载下该节受拉均有减轻，但组合时法兰外区局部峰值升高。上述比较未计入')
B[5][213]['text']=B[5][213]['text'].replace('邢国华等[113]亦从风震作用下的混塔动力响应出发讨论结构优化。具体材料等级仍须按本塔截面、局部应力及构造要求选定。','邢国华等[113]对混凝土薄弱段更换材料后比较了损伤与钢筋应力。本研究对顶节采用弹性混凝土，因此以对应区受拉变化评价壁厚效应，抗裂效果还需按配筋和材料非线性检验。')
for v in B[5]:
 if '[114,115]'in v['text']:v['text']=v['text'].replace('[114,115]','[114,115,127]')
B[5][237]['text']=B[5][237]['text'].replace('在恒厚加厚区，','钢底增厚、混顶增厚和顶节弹性模量调整三组中，全板修正的平均误差均低于联合修正。回到内悬臂算例，在恒厚加厚区，')
para('wallsummary','（5）将混凝土顶节中部由457 mm增厚至467 mm，三类输入下主拉应力峰值都减小。风震组合峰时，法兰外区最大等效应力增加，体积均值降低。在六层法兰相同的控制截线上，增幅最大处靠近钢塔一侧。平衡态与动力增量的偏应力内积增大，解释了两项各自等效值下降而总等效应力上升的现象。单震峰时交叉项较小，外区峰值下降。')
for i in [344,345]:B[5][i]['text']=re.sub('^（[56]）','（'+str(i-338)+'）',B[5][i]['text'])
# Ch.6 distinguishes the numerical results and the contribution of this thesis.
B[6][8]['text']=B[6][8]['text'].replace('独立增加钢底或混顶壁厚时，D05组合下各自的控制应力降低，法兰外区应力均略升。','分别加厚钢底和混顶时，D05组合下各自的控制应力降低，法兰外区应力均略升。混顶中部增厚10 mm后，单风、单震和组合下主拉应力峰值分别降低0.178、0.105和0.178 MPa，相邻法兰外区峰值分别变化+0.133、−0.263和+0.133 MPa。')
replace(6,11,'（1）建立了在连续风震组合比例下按多项响应的峰值误差共同选取复核时段的方法，给出了既定存档条件下所需段数的下界。')
replace(6,12,'利用同一时刻弯矩向量及应力张量的有符号分量，将截面合弯矩增量与法兰等效应力的平方表示为组合参数的二次函数。在一个截面弯矩的输出间隔内，同时检查该时刻的弯矩和段内各细帧的法兰应力。由响应达到允许精度的时段集合确定共同取时条件，利用必须在不同时段满足的要求，检验每组计算还能否少取一段。')
replace(6,13,'对630组停驻风与双水平地震响应组合，固定风输入及初始应力，地震响应倍率为0.3125～1。仅按0.25 s间隔选段后补读段内0.05 s应力，有191组低估峰值超过1%。联合选取1 555段后，三个截面弯矩和法兰两区监测应力的最大低估率为0.997%，各组段数均达到下界。按17个等距倍率先取峰值段，再逐段检查整个倍率区间并按时间正序删除冗余段，同样得到1 555段。反向删除需1 556段。')
replace(6,14,'选时精度与测点覆盖程度对局部判断的影响可以分别检验。两条强风组合时程中，法兰外区监测峰值与全区极值出现在同一时刻，数值仍分别低1.498%和2.532%。利用两个端点工况逐帧保存的全板极值，可以约束未监测处的峰值并确定还需调阅的时刻。')
replace(6,15,'（2）量化了预应力混合塔筒结合部局部增厚后截面内力的重分配，揭示了混凝土顶节减拉与法兰外区局部应力升高同时出现的条件。')
replace(6,16,'按改型前后位置对应的9 216条厚向截线，分离截面模量、平衡弯矩和动力弯矩对法兰环向弯曲应力的影响。保持筋端位置不变，将内悬臂从100 mm增厚至103.844 mm。在11.4 m/s风与D05组合下，若弯矩保持原值，59.25 s时截线5018的弯曲应力幅值可减小23.039 MPa。两项弯矩变化抵消其中的96.74%，实际仅减小0.750 MPa。恒厚加厚区内弯曲项幅值增加的面积占96.19%，厚向最大等效应力增加的面积占28.32%。')
replace(6,17,'另将混凝土顶节中部壁厚由457 mm增至467 mm。在组合峰时，四种混凝土离散方式下，顶节外半壁对应区的平均轴向拉应力均降低，降幅为0.151～0.184 MPa。在保有法兰全域输出的四对模型中，法兰外区最大等效应力增加0.133～0.552 MPa，体积均值却降低0.315～0.328 MPa。三套六层法兰模型在对应控制截线上的最大增幅均出现在距板底86.86 mm处。')
replace(6,18,'在本组组合荷载下的外区峰值时刻和控制点，平衡态与动力增量的等效应力各自减小，但两者偏应力内积的增加超过两项平方值减小的影响，总等效应力上升。三层法兰模型单震峰时，交叉项抵消的幅度较小，外区峰值反而降低。由此，在按受拉控制部位调整相邻塔壁时，需同时比较原控制点、改型后的区域极值及其厚向分布。')
replace(6,22,'（3）混凝土顶节减拉的方向在所检验的离散方式中一致，绝对应力仍受单元公式和网格影响。应结合配筋、锚具承压范围、有效预压力及实际支承构造，利用分区应变、筋端力和开距检查局部受力。混顶增厚的三类输入共用一个风场和一条地震记录，另需独立记录检验。钢底厚度单项调整仍需同条件单风、单震及配对网格对照。')
# Keep calibrations in 5.5 and 6.1, without treating the known algebraic identity as an invention.
para('calibration','静力一阶分量对法兰应力变化有一定的预测作用。内悬臂单独加厚算例的三个共同场中，沿用原动力增量、分量修正和联合修正的平均空间均方根误差分别为0.15692、0.02771和0.03187 MPa。三层联动改型下，重选三帧可达到600个候选时刻的最小最坏放大系数，但单震内区误差下降、两条风时程误差上升。方向覆盖程度不能代替实际应力误差的检验。')
for ch,i,nm in [(1,34,'prior'),(4,257,'interval'),(5,344,'wallsummary'),(5,211,'wall'),(6,9,'calibration')]:
 B[ch][i:i]=add[nm]
for n,t in [(126,'AGARWAL P K, KUMAR N, SINTOS S, et al. Efficient Algorithms for k-Regret Minimizing Sets[C]//16th International Symposium on Experimental Algorithms (SEA 2017). Dagstuhl: Schloss Dagstuhl – Leibniz-Zentrum für Informatik, 2017, 75: 7:1–7:23. DOI: 10.4230/LIPIcs.SEA.2017.7.'),(127,'DENNIS J E Jr, SCHNABEL R B. Least Change Secant Updates for Quasi-Newton Methods[J]. SIAM Review, 1979, 21(4): 443–459. DOI: 10.1137/1021091.')]:
 B[6].append(dict(id='v33-ref-'+str(n),kind='reference',text=f'[{n}] '+t,has_media=False,has_math=False))
# Dec 29. Editorial changes and checked FE21 output only. Retain bibliographical titles.
for v in B[1]+B[3]:
 v['text']=v.get('text','').replace('湖北嘉鱼区域资料','湖北某地区的区域风速资料').replace('根据嘉鱼区域','根据区域').replace('嘉鱼簰洲湾风电项目环评公示方案','湖北某风电项目的环评公示方案').replace('嘉鱼轮毂高度','区域参考点轮毂高度').replace('嘉鱼场址轮毂高度','区域参考点轮毂高度').replace('以嘉鱼地区城镇背景为参照','以区域参考点所在城镇为参照').replace('嘉鱼机位','研究区机位')
 if 'en'in v:v['en']=v['en'].replace('at Jiayu','at the regional reference point')
B[3][96]['text']='停驻风况按Ⅰ类机组取轮毂高度参考风速50 m/s。依据IEC 61400-1:2019第6.3.3.2条式（13）至式（16）[24,82]，在轮毂高度，湍流极端风速模型（EWM）的50年一遇10 min平均风速为50 m/s，1年一遇取其0.8倍，即40 m/s。稳态模型相应取1.4×50＝70 m/s与0.8×70＝56 m/s。这里的1.4用于确定稳态极端风速。四个取值分属两类时间特性不同的风模型，风与地震的组合另见第3.6节。'
# The paired study changed steel yield, plate profile and tendon endpoint together.
legend=read('p23_results')
assert len(legend)==20 and all((r['site_A']==r['site_B'])for r in legend if r['case']=='C19')
assert all(int(r['frames_higher_B'])==(250 if r['zone']=='outer'else 0)for r in legend)
assert max(abs(float(r['closure_error_MPa']))for r in legend)<1e-11
assert all(float(r['square_D_equiv_MPa'])<0 for r in legend)
B[5][130]['text']='表5-10的10对工况中，钢塔底节、法兰全板和混凝土顶节的应力峰值均下降，法兰外区峰值均上升。逐帧比较两种构造，在2 500个配对时刻，全板最大等效应力降低19.981～30.067 MPa，外区最大等效应力升高8.144～11.257 MPa。这里逐次搜索各区域的最大值，峰值所在的积分点可以随时间改变。'
k='p23'
para(k,'图5-8给出19.20214 m/s正常湍流风与EQ07组合的结果。126 s时，全板峰值在半径1.728 m、方位角239.90°的内区，外区峰值在半径2.414 m、方位角79.90°处。两处的单元号和积分点序号在改型前后一致。内区控制点随板厚变化抬高18.60 mm，外区对应点抬高约0.06 mm。钢塔底节等效应力由125.047降至124.376 MPa，混凝土顶节最大主应力由24.743降至24.166 MPa。')
fig(k,'5-8','19.20214 m/s风与EQ07组合下126 s的法兰等效应力','Flange von Mises stress at 126 s under 19.20214 m/s wind and EQ07','flange19')
para(k,'全板与外区分别采用0～450和0～180 MPa的色标。图下注明的数值取自积分点。外区控制点的平衡态等效应力由71.217增至79.508 MPa，动力应力增量的等效值由116.376减至115.958 MPa。将两者的偏应力张量相加再计算等效应力，外区峰值增加9.154 MPa。按式（5-23）和式（5-24）展开，平衡项、动力增量项与交叉项分别贡献4.098、−0.318和5.374 MPa。平衡项和交叉项的增加超过了动力增量项的减小。','在10对工况各自的外区峰值时刻，取原构造控制点作同编号对照，平衡项增加3.722～5.738 MPa，交叉项增加4.286～6.090 MPa，动力增量项减小0.201～0.636 MPa。只有单震的外区控制点发生变化。107 s时，原控制点的应力由117.559升至127.382 MPa，重新搜索外区后，峰值方位角由190.10°移至200.10°，应力进一步升至128.368 MPa。即使固定取样位置，该处应力仍升高。','全板峰值的单元号或积分点序号在3对工况中改变，换位产生的峰值差均不超过0.083 MPa。24 m/s与EQ07组合时，全板和外区分别在130和143 s达到峰值。另按0.05 s间隔复核共同监测点，外侧16点的包络峰值在10对中均上升，增幅4.66%～10.12%。计入屈服输入差异后，全板峰值与屈服强度之比也未降低。')
for seq in B:
 for v in seq:
  if v['kind']!='reference':v['text']=re.sub(r'图5-(\d+)',lambda m:'图5-'+str(int(m[1])+(int(m[1])>=8)),v['text'])
B[5][131:131]=add['p23']

# Extract the table from physical mass fractions and actual peak projections.
ht={int(t['mode']):t for t in read('modal_heights')}
sites=read('modal_sites')
assert len(sites)==42 and len(ht)==90
u=[r for r in sites if r['metric']=='U'];a=[r for r in sites if r['metric']=='Aabs']
assert len(u)==len(a)==21 and sum(int(r['mode'])<=2 for r in u)==19
assert sum(int(r['mode']) in [14,16,19] for r in a)==17 and sum(int(r['same_height']) for r in a)==10
leaders={int(t['mode']) for t in sites if int(t['mode'])>4}
for d in 'XZ':leaders.update(sorted(range(5,91),key=lambda i:-float(ht[i]['mass_'+d+'_pct']))[:2])
assert sorted(leaders)==[6,7,10,14,16,19,23,28]
def pct3(x):return '<0.001' if float(x)<.001 else f'{float(x):.3f}'
for seq in B:
 for v in seq:
  if v['kind']=='reference':continue
  for field in ['text','figure_caption_match']:
   if field in v:
    v[field]=re.sub(r'图4-(\d+)',lambda m:'图4-'+str(int(m[1])+int(int(m[1])>=9)),v[field].replace('表2-9','表2-10'))
k='contributors'
para(k,'前四阶的X、Z向累计有效质量比分别为51.48%和55.54%。其中第1、2阶的塔身水平振幅在158 m处最大。图2-9中，第6、7和10阶的最大振幅出现在混凝土塔段，第14、16和19阶则分别出现在135.00、123.50和112.10 m处。这三处均位于钢塔段，最高与最低位置相差22.90 m。')
fig(k,'2-9','原塔第6、7、10、14、16和19阶振型','Modes 6, 7, 10, 14, 16 and 19 of the original tower','modes90')
para(k,'表2-9列出第5至90阶中各水平方向有效质量比最高的两阶，以及第4.5.3节地震响应峰值时沿峰值方向贡献最大的其余高阶振型。有效质量比表征给定方向基底运动对该阶振型的激励程度。该阶在某一高程的响应还取决于振型在当地的幅值和广义坐标的时程。')
rows=[['阶次','频率 / Hz','周期 / s','X向占比 / %','Z向占比 / %','高程 / m']]
for i in sorted(leaders):
 r=ht[i];rows.append([str(i),f"{float(r['frequency_Hz']):.3f}",f"{float(r['period_s']):.3f}",pct3(r['mass_X_pct']),pct3(r['mass_Z_pct']),f"{float(r['height_m']):.2f}"])
tbl(k,'2-9','部分高阶振型的有效质量比及塔身振幅最大处的高程','Effective mass ratios and elevations of peak tower amplitudes for selected modes',rows,[14,23,23,29,29,28],'占比为单阶有效质量与整机总质量之比。高程按72个取样环的水平振型分量合量确定。')
B[2][86:86]=add[k]
k='peakhigh'
para(k,'在各阶振型中，取同一位置、同一时刻沿峰值方向正投影最大的一阶，比较21对地震记录的结果（图4-9）。位移峰值时，第1或第2阶在19对记录中贡献最大。绝对加速度峰值时，第16阶在9对记录中贡献最大，第14阶和第19阶各有4对。对给定振幅的简谐位移分量，加速度幅值与圆频率的平方成正比。因此，位移贡献较小的高频分量仍可能显著影响加速度。')
fig(k,'4-9','21对地震记录下的峰时主导振型与加速度峰值高程','Leading modes and peak acceleration heights for 21 pairs of records','mode_compare')
para(k,'以七度设防输入D05为例，63.440 s时，158 m处相对位移达到0.682 m，前两阶的投影之和占98.93%。48.675 s时，123.5 m处的绝对加速度达到2.734 m/s²，第16阶占55.70%，前两阶合计占3.54%，地面加速度项为−7.46%。按同一模型四个位置的双水平分量核对21 000个时刻，脉冲重建与原单震时程之间的相对二范数误差在相对位移和相对加速度中分别为2.73×10⁻⁸和1.88×10⁻⁸。计算绝对加速度时，地面项只计一次。','将各记录的加速度峰值高程与峰时主导振型的最大振幅高程逐一对照，21对记录中仅有10对一致。第19阶的塔身水平振幅在112.10 m处最大，但该阶贡献居首的F03、F04、R02和R07四对记录均在123.50 m处出现最大绝对加速度。各阶分量随高度改变幅值与方向，叠加后最大值所在的截面也会改变。')
B[4][196:196]=add[k]
B[6][3]['text']+='在21对地震记录中，塔身位移峰值时有19对以第1或第2阶的贡献最大，绝对加速度峰值时则有17对以第14、16或19阶的贡献最大。'

for v in B[4]:
 if v['text'].startswith('表4-19　'):v['en']='Sampling effects on peak absolute acceleration and its timing at 123.5 m'
d5={r['metric']:r for r in read('modal_control')if r['case_id']=='NEW21_I7D_D05'}
assert all(math.isclose(float(d5[y][q]),a,abs_tol=1e-5) for y,q,a in [('U','time_s',63.440),('U','height_m',158),('U','peak',.681988),('Aabs','time_s',48.675),('Aabs','height_m',123.50),('Aabs','peak',2.734147)])
d5p={r['metric']:r for r in read('modal_summary') if r['record']=='D05'}
assert all(f"{float(d5p[y][q]):.2f}"==r for y,q,r in [('U','mode_1_2_pct','98.93'),('Aabs','ground_pct','-7.46'),('Aabs','mode_1_2_pct','3.54'),('Aabs','projection_1_pct','55.70')])

# Enforce sequential numbering at first use. Expand ranges before mapping to preserve their membership.
pat=re.compile(r'\[(\d+(?:[,\-–]\d+)*)\]')
def ids(statement):
 out=[]
 for part in statement.split(','):
  dig=list(map(int,re.split('[-–]',part)))
  assert dig[-1]>=dig[0] and 1<=dig[0]<=127 and dig[-1]<=127
  out.extend(range(dig[0],dig[-1]+1))
 return out
def brackets(numbers):
 seq=sorted(set(numbers));out=[]
 while seq:
  a=c=seq.pop(0)
  while seq and seq[0]==c+1:c=seq.pop(0)
  out.append(str(a) if a==c else str(a)+(',' if c==a+1 else '–')+str(c))
 return '['+','.join(out)+']'
index={};papers={refno(v['text']):v for v in B[6] if v['kind']=='reference'}
def change(q):
 ns=ids(q[1]);[index.setdefault(x,len(index)+1)for x in ns]
 if all(x==index[x]for x in ns):return q[0]
 return brackets(index[x]for x in ns)
for seq in B:
 for v in seq:
  if v['kind']=='reference':continue
  v['text']=pat.sub(change,v['text'])
  if v['kind']=='figure':v['figure_caption_match']=v['text']
  if 'rows'in v:v['rows']=[[pat.sub(change,x)for x in r]for r in v['rows']]
assert len(index)==len(papers)==127,(len(index),set(papers)-set(index))
for old,v in papers.items():v['text']=re.sub(r'^\[\d+\]',f'[{index[old]}]',v['text'])
B[6][:]=[v for v in B[6] if v['kind']!='reference']+[papers[n]for n in index]
save('renumbered_references',['V32','V33','id','title'],[(old if old<=125 else '',new,papers[old]['id'],papers[old]['text'])for old,new in index.items()])
allb=[v for seq in B for v in seq];keys=[v['id']for v in allb];assert len(keys)==len(set(keys))
nums={}
for c in range(1,7):
 for kind,lab in [('caption','表'),('figure','图'),('equation','式')]:
  labels=[v['text'].split('　')[0][1:] for v in B[c] if v['kind']==kind] if kind!='equation'else[v['equation_label']for v in B[c]if 'equation_label'in v]
  assert labels==[str(c)+'-'+str(i+1)for i in range(len(labels))],(kind,c,labels)
  nums[lab+str(c)]=labels
  for i,v in enumerate(B[c]):
   if v['kind']=='caption':assert B[c][i+1]['kind']=='table'
   if v.get('equation_label'):assert v['text']=='（'+v['equation_label']+'）'
for v in allb:
 if v['kind']=='reference':continue
 for x,c,n in re.findall(r'(表|图|式)（?(\d+)-(\d+)',v['text']):
  if x+c+'-'+n=='表7-1' and '原表7-1'in v['text']:continue
  assert c+'-'+n in nums[x+c],(v['id'],x,c,n)
assert sum(1 for v in allb if v['kind']=='table')==77
assert sum(1 for v in allb if v['kind']=='figure')==61
assert sum(1 for v in allb if v.get('equation_label'))==107
dump(src/'manuscript.json',m)
print(m['online_revision'],len(allb),len(index),'Cross-references, table, figure and equation sequences verified.')
