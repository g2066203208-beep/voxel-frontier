"""Rebuild V34 from the preserved V33.1 document and numerical evidence.
Arguments: base V33.1 folder, paired numerical study folder. No simulation call.
"""
from pathlib import Path as P
import csv,json,re,sys,hashlib,collections,math,copy,statistics as st
base=P(sys.argv[1]).resolve();lab=P(sys.argv[2]).resolve()
root=P(__file__).resolve().parents[2];src=root/'source'
get=lambda p:json.loads(P(p).read_text(encoding='utf8'))
def write(p,y):P(p).write_text(json.dumps(y,indent=1,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
def save(p,data):
 assert data
 with P(p).open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.DictWriter(f,list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
file=base/'source/manuscript.json'
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
assert sha(file)=='b6cf805010497f651fa03b6fb3fdcdab940e9b149129231fc4e7c67ec239a56e'
m=get(file);m['online_revision']='v34-20270101';m['publication_state']='review_only'
B=[c['blocks']for c in m['chapters']]
orig=copy.deepcopy(B)
marks=lambda A:[(c['id'],c['kind'],c['text'])for z in A for c in z if c['kind']in ('h1','h2','h3')]
assert len(marks(B))>=126
tags={};pathdb={};extra=collections.defaultdict(list);reason={};tied={}
def path(name):
 r=lab/name;assert r.is_file(),r
 if name not in pathdb:pathdb[name]=dict(file=name,sha256=sha(r),bytes=r.stat().st_size)
 return r
def read(p):
 with path(p+'.csv').open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def subset(A,**kw):return [r for r in A if all(str(r[n])==str(v)for n,v in kw.items())]
def only(A,**kw):
 Q=subset(A,**kw);assert len(Q)==1,(kw,len(Q));return Q[0]
def num(x,n=3,signed=False):
 x=float(x);assert math.isfinite(x)
 if abs(x)<.5*10**-n:return f'{0:.{n}f}'
 return (f'{x:+.{n}f}'if signed else f'{x:.{n}f}').replace('-','−')
def inc(x,n=3):return num(x,n,True)
def edit(c,i,s):
 assert B[c][i]['kind']=='text'
 B[c][i]['text']=s
def at(c,k,group,files):
 assert 0<=k<=len(B[c])
 global dest,stage
 stage=group;dest=extra[(c,k)]
 for name in files:path(name)
 reason[stage]=list(files)
def paragraph(s,kind='text',**other):
 key='v34-'+stage+'-'+str(len(dest)+1).zfill(3)
 z=dict(kind=kind,text=s,id=key,has_media=kind=='figure',has_math=bool(other.get('equation_latex')),**other)
 dest.append(z);tied[key]=stage
 return z
def tab(key,zh,en,row,width,note=None):
 assert all(len(x)==len(width)for x in row)and all(isinstance(y,str)for x in row for y in x)
 paragraph('表@'+key+'@　'+zh,'caption',en=en)
 paragraph('','table',rows=row,widths=width)
 if note:paragraph('注　'+note,role='note')
def fig(key,zh,en,image):
 fname='figures/'+image
 assert (src/fname).is_file(),fname
 paragraph('图@'+key+'@　'+zh,'figure',en=en,figure_asset=fname,figure_caption_match='图@'+key+'@　'+zh)
def eq(key,tx):
 paragraph('（@'+key+'@）',equation_latex=tx,equation_label='@'+key+'@')
def addref(n,txt):
 B[6].append(dict(id='v34-reference-'+str(n),text=f'[{n}] '+txt,kind='reference',has_media=False,has_math=False))
def update(z):
 # Generate labels after insertion. Existing labels and symbolic keys remain distinct.
 counter=collections.Counter();numbers={};evidence=[]
 for i,sec in enumerate(z):
  for q in sec:
   k=q['kind']
   if k not in ('figure','caption')and 'equation_label'not in q:continue
   tag={'figure':'图','caption':'表','text':'（'}[k]
   num=q['equation_label']if tag=='（'else q['text'].split('　')[0][1:]
   counter[i,tag]+=1
   assert (tag,num)not in numbers
   numbers[tag,num]=str(i)+'-'+str(counter[i,tag])
   evidence.append(dict(id=q['id'],kind=tag,old=num,new=numbers[tag,num]))
 def rewrite(t):
  def label(g):
   tag,n=g.groups()
   if (tag,n)not in numbers:
    if n.startswith('@'):raise KeyError(n)
    return g[0]
   return tag+numbers[tag,n]
  return re.sub(r'(图|表|（)(@\w+@|[1-6]-\d+)',label,t)
 for chapter in z:
  for v in chapter:
   if v['kind']=='reference':continue
   v['text']=rewrite(v['text'])
   if 'rows'in v:v['rows']=[[rewrite(a)for a in row]for row in v['rows']]
   if v['kind']=='figure':v['figure_caption_match']=v['text']
   if v.get('equation_label'):v['equation_label']=v['text'][1:-1]
   assert not re.search(r'@\w+@',v['text']),v['text']
 save(src/'evidence/float_labels.csv',evidence)
 return counter
A=read('A90_all_cases')
wcase=read('A90_wind_eq_vectors')
comp=only(wcase,key='W25_30_7D07')
xt=only(A,key='E_8R02')
windkeys=['W11','W25','W50'];winds=['11.4','25','50']
# Fixed chapter and section structure of the studio edition.

addref(128,'PACHECO J, GUIMARÃES S, MOUTINHO C, et al. New strategies for optimized structural monitoring of wind farms: experimental campaign[J]. Wind Energy Science, 2020, 5(3): 983-996. DOI: 10.5194/wes-5-983-2020.')
addref(129,'REN W, DENG R, ZHOU X H, et al. Compressive behavior of the steel–concrete composite adapter for wind turbine hybrid towers[J]. Engineering Structures, 2023, 280: 115703. DOI: 10.1016/j.engstruct.2023.115703.')
addref(130,'FLANDERS H. Differentiation under the integral sign[J]. The American Mathematical Monthly, 1973, 80(6): 615-627. DOI: 10.1080/00029890.1973.11993339.')
addref(131,'LI Z Y, CHEN H B, XU B, et al. Hybrid wind turbine towers optimization with a parallel updated particle swarm algorithm[J]. Applied Sciences, 2021, 11(18): 8683. DOI: 10.3390/app11188683.')
at(1,19,'measure',[])
paragraph('Pacheco等[128]在陆上风场布设倾角仪、应变计和加速度计，利用倾角测量间接估计塔底弯矩。对于钢塔与混凝土塔相连的部位，测量标距可能跨越不同材料和不同截面。即使两端转角差与某一截面弯矩同步，标距内各层对总转角的贡献仍取决于其弯曲刚度和弯矩分布。还需区分外壁一圈测点表征的倾角与整个环形截面的平均倾角。')
addref(132,'KLEIN F, FÜRLL F, BETZ T, et al. Experimental study on the joint bearing behavior of segmented tower structures subjected to normal and bending shear loads[J]. Structural Concrete, 2022, 23(3): 1370-1384. DOI: 10.1002/suco.202100710.')
addref(133,'REN W, DENG R, ZHOU X H, et al. Steel-concrete composite adapter for wind turbine hybrid towers: Mechanism and ultimate capacity prediction under compression[J]. Structures, 2023, 56: 104922. DOI: 10.1016/j.istruc.2023.104922.')
at(1,34,'jointstudies',[])
paragraph('Klein等[132]在塔筒节段的大型试验中发现，预应力和弯剪作用下的水平接缝传力沿周向分布不均。因此，环形截面的平均压应力不能直接代表局部接缝的压紧程度。试验针对预压混凝土干接缝，钢混交界处还涉及钢板弯曲及承托范围，二者的局部应力和开缝条件应分别研究。')
paragraph('Ren等[129]对六个钢混组合转换构件和一个钢筋混凝土转换构件进行轴压试验，考察栓钉间距、加劲板厚度和底部环向配筋等参数。其后，以试验校验的模型研究钢筒与夹层混凝土之间的接触应力，提出轴压承载力计算方法[133]。本文塔筒的筋束端部拉力施加在过渡法兰上，钢壁、法兰和混凝土壁共同传力。相邻塔壁增厚既影响截面抗弯刚度，也可能在张拉阶段就改变法兰两侧的应力分布。')
at(1,43,'design',[])
paragraph('Li等[131]以塔筒几何尺寸为变量，在规定约束下对2 MW机组的混合塔筒进行优化。以材料用量和造价评价整塔方案时，还需给出达到承载力及正常使用要求的约束。本研究固定机组和荷载，比较几种局部改动的材料增量与相邻构件应力。其目的在于判明改动对何处有利、对何处不利，构造取舍还受实际连接形式和施工条件影响。')
edit(1,49,'（2）风和地震共同作用时，哪些振型使塔顶位移与过渡段弯矩错开？钢塔底节、法兰内外区和混凝土顶节的应力能否由同一时刻代表？需要从连续时程中分别确定各区的控制位置和时刻，并检查有限测点与有限读数间隔可能漏掉的峰值。')
edit(1,55,'（3）沿塔高比较单风、单震及组合作用下的位移、绝对加速度和截面内力，分解各阶振型在位移与弯矩峰值方向上的贡献。直接搜索结合部四个区域的应力峰值，检验塔顶位移、塔段转角差或局部弯矩最大时能同时反映哪些区域的需求，计算峰值误差受限时所需的复核时段。')
edit(1,56,'（4）分析预应力、材料和传力条件对钢混结合部应力的影响。比较钢塔底节、混凝土顶节分别加厚及同时加厚的效果，从张拉平衡、重力加载和动力增量三个阶段追踪应力变化。对照原控制位置与全区峰值，识别峰值转移的原因，并结合接触开距、承压及局部塑性分析可能的损伤部位。')
B[1][61]['rows'][-2]=['第四章','整体和局部峰值为何错开','固定构造，逐项搜峰，再比较沿高分布和振型贡献','位移、加速度、弯矩及峰时']
B[1][61]['rows'][-1]=['第五章','塔壁加厚后应力如何重分布','固定荷载，比较各自峰值与同点同刻的张量分量','区域应力、峰位、束力及开距']

# Model description and load-selection logic
edit(2,96,'注　三层、六层指法兰板厚方向单元层数。先用30阶和90阶响应作截断对照，再对两侧塔壁加厚的成组比较统一保留90阶。非线性接触计算见第5.6节。')
at(2,97,'family',['PROTOCOL.md','EXTENSION.md','A90_input.json','B90_input.json','S90_input.json','T90_input.json','WIND_RECOVERY.md'])
paragraph('钢塔底节与混凝土顶节壁厚对照采用相同的法兰几何和六层网格。钢塔底节和混凝土顶节沿周向均为48等分。钢塔底节共有1 536个应力积分点，混凝土顶节的基准网格沿壁厚2层、沿高度4层。按法兰单元中心半径2.35 m分区，内、外区分别含89 856和20 736个积分点。每个构造重新计算预应力平衡、自重平衡及对应切线刚度下的振型。各工况都从本构造相同的平衡状态开始，前一条记录结束时的振动不传递到后一条记录。')
paragraph('原塔单风和单震使用同一有限元模型的两次计算。因近重频振型的基向量可以在相应子空间内转动，逐阶改变符号未必能对齐两组振型。由42 765个节点的平移分量识别第61、62阶，第70、71阶及第89、90阶对应的子空间。对每一组取正交变换，使两次计算的节点振型矩阵在该子空间内的差的平方和最小。将风致广义坐标变换至地震计算的基底后再合成。以25 m/s风与七度设防第7对的直接输入为对照，复查保存时刻的应力张量及峰位。')
# Assignment to rows precedes automatic renumbering of references.
B[3][165]['rows'].insert(-1,['GB 50135—2019第3.0.8条[72]','风力发电塔抗震基本组合中的内力效应','风荷载分项系数1.4，组合值系数0.7。仅有水平地震作用时相应分项系数1.3'])
at(3,185,'choice',['PROTOCOL.md','A90_wind_eq_vectors.csv','A90_all_cases.csv'])
paragraph('为比较构造对控制时刻的影响，从前述风样中取三段各599.95 s的时程。11.4 m/s正常湍流风与前期材料比较使用相同风样。25 m/s采用既有法兰截面弯矩较大的第5号极端湍流风样。50 m/s采用停驻状态下偏航−8°的第2号湍流极端风样。对每段风分别在30 s和300 s引入同一组双水平地震动，以便在风样、地震波形和输入强度相同的条件下考察起震时刻。机组状态与湍流模型随风样而变，三段风之间的差别不能单独归因于风速。')
paragraph('每个构造对应63组单震输入、3段单风及378个风震同步时段。后者由三段风、两个起震时刻和九类地震各七对输入交叉组成。地震记录来自14个事件，同一记录的三档调幅及同一风样内的两个起震时刻相互关联。下文给出指定条件下的次数，概率解释限于第3.6节所述的统计模型。先以地震动持续时间为比较时段，再检查起震前的单风段是否已出现更大响应。50 m/s与地震同步输入用于考察两类水平效应相位及方向的影响。')
paragraph('对于动力时程，按式（3-32）将两个水平方向的响应增量分别同步相加。对于抗震设计内力，GB 50135—2019第3.0.8条及表3.0.8[72]给出了风力发电塔的取值。为考察分项系数对控制时刻的影响，取法兰中面风致弯矩增量向量与地震弯矩增量向量，逐时分别乘以0.98和1.30后相加，再求合量峰值。这里0.98为风荷载分项系数1.4与组合值系数0.7的乘积。该对照只改变水平效应的相对权重，完整设计验算还需重力荷载代表值及构件抗力等条件。')

B[4][5]['rows'].append(['四种塔壁构造','3段单风、63组单震和378个同步时段','各构造90阶模态，区域峰值按0.005 s时间网格复查'])
at(4,189,'height',['A90_all_cases.csv','A90_wind_eq_vectors.csv','A90_E_vector_split.csv','A90_W11_vector_split.csv','A90_W25_vector_split.csv','A90_W50_vector_split.csv','A90_wind_eq_curves.csv.gz'])
paragraph('在前述控制样本基础上，用第2.5节六层法兰模型统一比较三类荷载。塔顶位移取塔顶环水平位移模，沿高加速度取各环水平绝对加速度模，弯矩取相对平衡状态的水平合弯矩增量模。计入钢塔底节、混凝土顶节和过渡法兰分层截面，沿高共取146个实体中间截面。在法兰厚度中心另以相邻两层的截面结果取平均，计入穿过截面的预应力筋作用。表@height@以塔顶环位移、各环加速度的沿高包络极值及其所在高程与两个截面弯矩作对照。')
hdr=['输入','位移/m','加速度','高程/m','下部弯矩','法兰弯矩']
keys=windkeys+['E_8R02','W25_30_7D07'];rows=[hdr]
for key,label in zip(keys,['11.4 m/s','25 m/s','50 m/s','八度罕遇第2对','25 m/s与七度设防第7对']):
 z=only(A,key=key)
 assert abs(float(z['Mmax_MNm_h'])-.455)<.0001
 rows.append([label]+[num(z[k],1 if k.endswith('_h')else 3)for k in ['top_U_m','Amax_mps2','Amax_mps2_h','M_0455','M_F']])
tab('height','原塔三类荷载下水平响应峰值与控制高程','Horizontal response peaks and elevations in the original tower',rows,[38,19,19,19,25,25],
 '加速度单位为m/s²，弯矩单位为MN·m。下部弯矩取距固定端0.455 m处，法兰中面高程112.050 m。单风计算全长599.95 s，组合行取30.000～119.895 s。')
paragraph('上表五种输入均以最下部取样截面弯矩最大、塔顶位移最大，绝对加速度最大值则分布在112.1～135.0 m。八度罕遇第2对输入时，123.5 m处加速度为塔顶2.925 m/s²的3.97倍。25 m/s单风下，塔顶水平位移达到2.427 m，塔顶加速度峰值为1.842 m/s²，仅为135 m处的27.0%。若仅取塔顶加速度，将遗漏钢塔中间节段较大的惯性响应。切出风速样本的下部弯矩大于所列停驻风样本。比较这两段风时，机组推力与湍流特征均有差别。')
at(4,134,'addition',['A90_wind_eq_vectors.csv','A90_wind_eq_curves.csv.gz','AW90_W25D07_exhaustive.csv'])
assert max(abs(float(comp[k])-v)for k,v in [('W',101.127),('E',92.205),('WE',132.425),('W098_E130',156.048)])<.00051
paragraph('比较组合响应需要统一时间窗。在六层法兰原塔模型中，25 m/s风与七度设防第7对在第30 s开始共同作用。单独取这段风，法兰中面弯矩增量峰值为101.127 MN·m，小于599.95 s全时程的116.496 MN·m。以风开始时刻为时间原点，单风和地震分量分别在91.870 s和62.995 s达到101.127和92.205 MN·m。两者同步作用时的峰值为132.425 MN·m，出现在95.690 s。')
paragraph('记同一时间窗内风、震水平弯矩向量的模为W(t)、E(t)，向量之和的模为R(t)。以星号表示各自峰值，tᵣ为R的峰值时刻。按式（@separate@）分别计算取峰时刻不同和弯矩方向不同产生的差值。')
eq('separate',r'W^*+E^*-R^*=\left[W^*-W(t_r)+E^*-E(t_r)\right]+\left[W(t_r)+E(t_r)-R^*\right]')
paragraph('在95.690 s，风、震两项的模分别为54.853和83.113 MN·m，夹角余弦为0.836。两项峰值之和比同步峰值高60.907 MN·m。按未舍入值计算，时刻差造成55.365 MN·m，方向差造成5.541 MN·m。若按第3.6节对两个方向的风效应取0.98、水平地震效应取1.30，重新搜索所得峰值为156.048 MN·m，时刻移至95.710 s。两种峰值的比值取决于各分量随时间的变化。')
fig('moment','25 m/s风与七度设防第7对同步加载时法兰弯矩的合成','Wind and seismic contributions to the flange moment for record D07 at 25 m/s','v34_moment.png')
at(4,200,'bending',['A90_E_vector_split.csv','A90_W11_vector_split.csv','A90_W25_vector_split.csv','A90_W50_vector_split.csv','A90_E_single_modes.csv'])
paragraph('为考察塔顶位移能否反映法兰的弯曲程度，分别确定两项响应达到峰值时的合量方向。将同一时刻的各阶响应分量投影到相应合量方向，再除以合量峰值。前两阶占比为两项有符号投影之和与峰值之比。若高阶贡献与峰值方向相反，前两阶占比可以高于100%。')
vrows=sum((read('A90_'+gp+'_vector_split')for gp in ('E',*windkeys)),[])
rows=[['输入','比较数','位移占比/%','弯矩占比/%','位移占比较大的次数']]
for kind,label in [('E','八度三水准单震'),('W','单风'),('WE','同步风震')]:
 D=[{r['key']:float(r['fraction_bending'])*100 for r in vrows if r['category']==kind and r['metric']==metric and (kind!='E'or r['deg']=='8')}for metric in ('topU','MF')]
 assert D[0].keys()==D[1].keys() and all(D[0][key]>D[1][key]for key in D[0])
 rows.append([label,str(len(D[0]))]+[num(st.median(u.values()),2)for u in D]+[str(sum(D[0][k]>D[1][k]for k in D[0]))])
tab('proj','原塔前两阶振型在两项响应峰时的投影占比中位数','Median signed contributions of modes 1 and 2 at the respective response peaks',rows,[33,15,24,24,43],
 '两项占比分别取中位数，最后一列逐项配对比较。八度单震按原始双水平分量输入。')
paragraph('同一振型在塔顶的平移量与其在过渡段的曲率是两个不同的量。塔顶位移由各段弯曲后沿高度累积，截面弯矩则与局部曲率相关。在分段梁近似下，单位广义坐标对位移的贡献由振型幅值决定，对弯矩的贡献还取决于振型的二阶空间导数与该段抗弯刚度。实际截面弯矩按实体应力积分求得。表@proj@显示，全部所列时程中，前两阶对位移峰值的投影占比都高于对法兰弯矩峰值的占比。')
paragraph('以八度罕遇第2对单震为例，法兰弯矩增量在64.040 s达到65.911 MN·m。前两阶沿峰值方向贡献3.540 MN·m，第3～30阶贡献63.907 MN·m，第31～90阶合计为−1.536 MN·m。此时塔顶位移只有0.241 m。其后2.850 s，塔顶位移达到0.408 m，前两阶贡献93.91%，法兰弯矩却已降到50.652 MN·m。图@modeproj@列出每对记录的投影结果。')
fig('modeproj','八度21对记录下前两阶对塔顶位移和法兰弯矩的贡献','First two modal contributions to tower-top displacement and flange moment for 21 pairs of records','v34_modes.png')

at(4,203,'simultaneous',['A90_outcomes.csv','A90_time_groups.csv','A90_time_choices.csv','A90_four_readings.csv','A90_phase_loss.csv','A90_W25_30_8R02_whole.json','A90_W25_30_8R02_whole_ticks.csv','A90_W25_30_8R02_whole.csv.gz'])
paragraph('结合部的四项应力分别为钢塔底节及法兰内外区的等效应力和混凝土顶节最大主应力。在每个时刻搜索每一区的全部积分点，记第k区的区域最大值为pₖ(t)，其时程峰值为Pₖ。为判断同一时刻能否代表四区，定义一组保留时刻T的最大相对低估率。')
eq('preserve',r'\varepsilon(T)=100\,\max_{1\leq k\leq 4}\left[1-\frac{\max_{t\in T}p_k(t)}{P_k}\right]')
paragraph('逐区求取不低于各自峰值99%的全部时刻。四个集合的交集非空时，从中选一时刻即可满足1%的读数要求。若交集为空，再将四个局部峰时两两组合，按式（@preserve@）检验。若有一对合格，则在当前离散记录上恰需两个时刻。该判据用于决定已算得的应力时程应配哪些场图。另以塔顶位移、法兰中面弯矩增量或混凝土顶节外壁两端转角差的峰时为单一取值时刻，对照四区实际需求。转角差取高程109.20和112.00 m两圈节点的竖向位移分别拟合的平面倾角之差，力学含义见第5.1.3节。')
outcomes=read('A90_outcomes');best=read('A90_time_groups')
rows=[['输入','时段数','同刻达峰','一帧满足','需两帧','位移峰时','弯矩峰时','转角差峰时']]
for k,label in [('W','单风'),('8E','八度单震'),('W11','11.4 m/s与地震'),('W25','25 m/s与地震'),('W50','50 m/s与地震'),('WE','全部组合')]:
 v=only(outcomes,group=k,basis='total',percent=1)
 u=only(best,subset='E' if k=='8E'else k)
 assert u['unresolved']=='0'and u['all_near_one_time']==v['possible']
 rows.append([label,v['n'],v['exact_tick'],v['possible'],u['min_two'],v['topU'],v['MF'],v['C31_rotation']])
tab('times','四区应力的共同峰时及不同取时方法满足1%读数要求的次数','Simultaneous peaks and number of windows within 1% of all four regional maxima',rows,[32,13,16,15,14,17,17,19],
 '同刻达峰指四区实际峰值出现在同一数值步，一帧满足包括同刻达峰。后三列分别对同一批时段计数，彼此可重复。转角差为混凝土顶节2.8 m标距上的读数。')
paragraph('原塔378个风震同步时段中，四处应力有2个时段同一步达峰，352个时段存在共同读数时刻，另26个须取两个时刻。用塔顶位移峰时与用顶节转角差峰时均能满足要求的有17个，仅前者满足1个，仅后者满足302个。两者均未选中而存在其他共同读数时刻的有32个。若仅检验法兰弯矩，转角差峰时读数最大低估0.293%，但按该时刻读取四处应力，最大低估达到11.248%。')
paragraph('若把共同读数允许误差从1%收紧至0.5%和0.1%，满足条件的组合时段分别减少至316个和265个。预压应力较高的部位还需区分总值和增量。将允许差改为各区峰值相对重力平衡末区域峰值上升量的1%，可用一帧代表的时段由352个减少至296个。此处的上升量由两次区域极值相减，控制点可能不同。')
Wcase='W25_30_8R02'
tt=read('A90_W25_30_8R02_whole_ticks');pr=get(path('A90_W25_30_8R02_whole.json'))
assert pr['ticks']==29767 and pr['n_four_within_one_pct']==0 and abs(pr['minimum_worst_loss_pct']-2.948564)<1e-6
paragraph('为解释同一时刻不能代表四区的原因，取25 m/s极端湍流风与八度罕遇第2对在30 s起震的组合。对地震持续时段全部29 767个时刻、112 512个积分点逐一复算。法兰外区和混凝土顶节在96.775 s达峰。钢塔底节比两者晚0.005 s达峰，法兰内区则在143.870 s达峰。图@trace@中同一曲线在相邻时刻的控制方位可以不同。')
fig('trace','25 m/s风与八度罕遇第2对组合下四区应力峰值的时差','Time separation of the four regional peaks under the 25 m/s wind and record R02','v34_trace.png')
zones=['S','Fi','Fo','Ct']
rows=[['取值条件','钢塔底节','法兰内区','法兰外区','混凝土顶节']]
for h,name in [('S','96.780 s'),('Fi','143.870 s'),('peak','各区分别取峰')]:
 rows.append([name]+[num(only(tt,region=x,at='S' if h=='peak'else h)['peak' if h=='peak'else 'same_time'])for x in zones])
tab('share','钢塔底节与法兰内区峰时的四区应力　单位为MPa','Regional stresses at the instants of peak stress in the bottom steel segment and inner flange (MPa)',rows,[33,28,26,26,31],
 '钢塔和法兰取等效应力，混凝土取最大主应力。后两项各自峰值均在96.775 s。')
paragraph('在全部离散时刻中，只允许取一帧时，式（@preserve@）的最小值为2.949%，对应143.870 s。此时法兰外区应力为189.178 MPa，低于其自身峰值194.926 MPa。再取96.780 s一帧，各区分别取两次读数的较大者，最大相对低估仅为0.0126%。')
phase=read('A90_phase_loss')
for reg,other,qw,qe in [('S','Fi',-46.527,70.711),('Fi','S',26.540,-9.140)]:
 r=only(phase,key=Wcase,peak_region=reg,other=other)
 assert abs(float(r['wind_part'])-qw)<.00051 and abs(float(r['earthquake_part'])-qe)<.00051
paragraph('比较两时刻的原因时，先固定本区峰值所在的积分点。记两个时刻的总应力张量为σ₁和σ₂，相应等效应力为q₁和q₂。平衡场在两时刻保持不变，将等效应力的平方差除以两者之和，即得式（@work@）。')
eq('work',r'q_1-q_2=\sum_{j=W,E}\frac{3\,\mathrm{dev}(\boldsymbol{\sigma}_1+\boldsymbol{\sigma}_2):\mathrm{dev}(\Delta\boldsymbol{\sigma}_{j,1}-\Delta\boldsymbol{\sigma}_{j,2})}{2(q_1+q_2)}')
paragraph('式中，W和E分别表示风和地震引起的应力增量，dev表示偏应力，冒号表示两张量的双点积。按本区峰时减另一时刻取值。对钢塔底节，在115.483 m、方位133.428°处，较早时刻的地震项比另一时刻大70.711 MPa，风项小46.527 MPa。同一积分点的差值为24.184 MPa。若改在较晚时刻搜索整个钢塔底节，方位103.428°处的应力比原点高19.075 MPa，因而两个时刻的区域峰值仅相差5.108 MPa。')
paragraph('对法兰内区，在112.096 m、方位280.104°处，较晚时刻的风项增加26.540 MPa，地震项减少9.140 MPa。较早时刻的区域峰值出现在309.896°，比固定位置高6.067 MPa，故内区两时刻实际相差11.332 MPa。在这条记录中，钢塔底节较早达峰主要由地震项决定，内区较晚达峰主要由风项决定，控制方位的变化又缩小了各区的读数差。')
at(4,300,'summ4',['A90_time_groups.csv'])
paragraph('（5）从位移峰时改为混凝土顶节外圈转角差峰时读取法兰弯矩，378个组合时段中低估不超过1%的时段由24个增至378个。按四区应力同时检验则从18个增至319个。另有26个时段即使搜索整个时程，也不存在使四处总应力都接近各自峰值的同一时刻，保留两个局部峰时可以满足1%的要求。')

at(5,51,'angle',['A90_compatibility.csv','COMPATIBILITY.md','ROTATION_METHOD.md']+[code+'_'+gp+'_angle.csv'for code in ('A90','B90','S90','T90')for gp in ('E','W11','W25','W50')])
paragraph('这里进一步区分顶节外壁的转角与整个环形截面的转角。取与第4章一致的原塔模型，固定109.20～112.00 m标距，分别用两端的外圈、壁厚中间圈、内圈及整个环形截面的位移拟合平面。对于同一组位移，四种拟合给出的转角一般不相等。原塔八度罕遇第2对地震动下，取64.040 s法兰中面合弯矩方向的投影，前三种转角差依次为360.647、258.461和113.381 μrad，按全截面面积拟合则为263.418 μrad。')
paragraph('以y为高程，在混凝土截面A(y)内用基函数列向量r=(1,−z,x)ᵀ拟合竖向位移增量u。系数列向量b的第一项为截面竖向平移，其余两项为绕两个水平轴的微小转角。由面积加权最小二乘条件可得')
eq('fitmat',r'\mathbf{G}(y)=\int_{A(y)}\mathbf{r}\mathbf{r}^{\mathsf{T}}\,\mathrm{d}A,\quad \mathbf{G}(y)\mathbf{b}(y)=\int_{A(y)}\mathbf{r}u\,\mathrm{d}A')
paragraph('内、外半径随高程变化。按变积分域的求导公式[130]，对式（@fitmat@）两端同时求导，将矩阵G的导数移入右侧，可得')
eq('fitted',r'\frac{\mathrm{d}\mathbf{b}}{\mathrm{d}y}=\mathbf{G}^{-1}\left[\int_{A(y)}\mathbf{r}\frac{\partial u}{\partial y}\,\mathrm{d}A+\oint_{\partial A(y)}\mathbf{r}(u-\mathbf{r}^{\mathsf{T}}\mathbf{b})v_n\,\mathrm{d}s\right]')
paragraph('式中，vₙ为截面边界随单位高程沿截面外法线的移动量，内边界法线指向空腔。第一项对轴向应变作截面投影，第二项由轮廓斜率与边界竖向位移偏离拟合平面的程度共同决定。等截面或端面竖向位移严格服从平面假定时，第二项为零。')
paragraph('在每一层混凝土实体内，以实际节点坐标及八节点等参形函数计算位移梯度。截面内每个四边形采用2×2个积分点，每层沿高度采用5点高斯积分。另用3×3个截面积分点和7个高度积分点复核。作为梁式对照，从分层截面弯矩中扣除预应力筋的贡献，以各层中面截面二次矩I与混凝土弹性模量E求各层弯矩除以EI的积分。再由三维线弹性关系计入横向正应力。表@bendq@比较同一时刻的五项读数。')
mm=subset(read('A90_compatibility'),record='R02')
assert len(mm)==5 and max(abs(float(r['residual']))for r in mm)<1e-7
rows=[['层中心高程/m','梁式积分','横向应力项','层内积分差','轮廓项','截面拟合']]
for r in mm:
 rows.append([num(r['mid_m'],2)if r['mid_m'] else '合计',num(r['beam']),inc(r['transverse']),inc(r['interpolation']),inc(r['taper']),num(r['area_fit'])])
tab('bendq','八度罕遇第2对输入下混凝土顶节转角差的分层计算','Layer contributions to rotation over the top concrete segment under record R02',rows,[28,23,25,25,22,23],
 '取64.040 s合弯矩方向投影，转角单位为μrad。层内积分差为按节点位移梯度积分与按层中应力换算均匀应变所得投影之差。')
paragraph('表@bendq@中，梁式积分与全截面拟合的转角差只相差2.211 μrad。外圈与梁式相差95.018 μrad，内圈与梁式则相差152.248 μrad。横向应力修正使梁式结果减小，轮廓项沿高程变号，两者均不足以单独解释仅取外圈时的差异。')
rows=[['构造','输入','时段数','以外圈为参照/%','以全截面为参照/%']]
for code,nm in [('A90','原塔'),('S90','钢塔底节加厚'),('B90','混凝土顶节加厚'),('T90','两侧同时加厚')]:
 d=sum([read(code+'_'+gp+'_angle')for gp in ('E',*windkeys)],[])
 for category,label,n in [('W','单风',3),('E','八度单震',21),('WE','风震组合',378)]:
  subsetd=subset(d,category=category);assert len(subsetd)==n
  rows.append([nm,label,str(n)]+[num(100*st.median(float(x[v+'_beam_relative_L2'])for x in subsetd),2)for v in ('outer','area')])
tab('angrel','不同荷载下梁式与位移拟合转角差的时程相对偏差中位数','Median relative discrepancies between beam estimates and fitted rotations',rows,[32,24,16,34,38],
 '相对偏差为两组向量时程之差的二范数除以相应拟合转角差时程的二范数。统计量取各条时程相对偏差的中位数。')
paragraph('采用全截面拟合后，原塔单风、八度单震和风震组合三类时程的相对偏差中位数分别为2.04%、1.92%和2.06%，明显低于外圈读数的相应偏差。外圈转角差能反映弯矩峰值发生的时刻，其数值仍包含局部变形的贡献。若以外壁测得的转角差直接反推抗弯刚度，会把局部变形计入整体柔度。')

fig('rotationmap','混凝土顶节不同测点范围的分层转角差','Layer rotations from inner, outer and full-section measurements at 64.040 s','v34_wall.png')
paragraph('如图@rotationmap@所示，在原塔八度罕遇第2对的合弯矩峰时，最接近法兰的111.30～112.00 m段外、内壁转角增量沿弯矩方向的投影分别为208.156和−34.369 μrad，差为242.525 μrad。其下三段的差部分抵消，全长两壁差为247.266 μrad。若按四段外内壁转角差的绝对值之和归一化，顶段占比小于按全长净差归一化的结果。')

at(5,51,'rotationgrid',['grid_summary.csv','grid_pairs.csv','grid_comparison.csv','strips_final_summary.csv','strips_final_records.csv','rotation_strip.py','mesh90.py','grid_pairs.py','compatibility90.py','rotation_deck.py','ROTATION_METHOD.md','ROTATION_STRIP.md']+[t+'_'+j1 for t in ('RA9','RB9','IA9','IB9') for j1 in ['quality.json','run.json','mesh_check.csv','compatibility.csv']])
gs=read('grid_summary');gp=read('grid_pairs');ss=read('strips_final_summary')
assert len(gp)==63 and len(ss)==8
meshes=[('AB90','A90','B90','原网格'),('R90','RA9','RB9','细网格R'),('I90','IA9','IB9','细网格I')]
def gsm(tag,v,col='median'):return float(only(gs,pair=tag,quantity=v)[col])
paragraph('顶节转角差随取样范围变化，也可能受到单元类型和壁厚方向离散的影响。将原塔和混凝土顶节加厚塔的顶节周向均保持48等分，径向由2层增至4层，高度方向由4层增至8层。细网格分别采用八节点减缩积分单元C3D8R和八节点非协调单元C3D8I。其余塔段、法兰、预应力筋、边界、平衡步骤及荷载输入保持一致。以下用R、I区分两类细网格，原网格采用C3D8R。')
paragraph('各构造在平衡后保留90阶振型，以0.005 s为步长，复核八度多遇、设防和罕遇各7对输入，均用八度罕遇第2对直接输入的时程核对重建结果。顶节全截面转角由节点位移拟合。非协调单元的附加变形模式保留在有限元计算中，不将其内部位移当作外部测点。各构造分别取法兰中面弯矩峰时，用该时刻弯矩方向作投影。')
rows=[['网格','混凝土顶节','外圈偏差/%','截面偏差/%','顶段占比/%','增量反向数']]
for tag,a0,b0,lab0 in meshes:
 for j1,k in enumerate((a0,b0)):
  s0=only(ss,model=k)
  assert int(s0['n'])==21
  rows.append([lab0,['原厚度','中部加厚'][j1]]+[num(gsm(tag,a1+'_L2_pct_'+str(j1)),2)for a1 in ('outer','area')]+[num(s0['absolute_pct_median'],2),s0['opposed']])
tab('rotationfine','顶节网格对转角差拟合与近法兰段变形的影响','Influence of concrete discretization on fitted rotations and local deformation',rows,[24,26,24,25,23,24],
 '偏差定义与表@angrel@相同。顶段占比为上端0.70 m外、内壁转角增量差的绝对值除以四段该量绝对值之和。百分数均取21组中位数。反向数为该段内、外壁投影异号的记录数。')
assert all(int(only(ss,model=name0)['opposed'])==21 for _,v0,v1,_ in meshes for name0 in (v0,v1))
paragraph('表@rotationfine@中，三种离散下原塔按外圈拟合的偏差中位数为25.56%～27.08%，改为全截面拟合后为1.92%～2.60%。尽管细网格减小了外圈与内圈之间转角的差别，靠近法兰的0.70 m内，两壁转角增量沿峰值弯矩方向的投影仍在21组输入下逐条异号。该段仅占顶节高度的四分之一，外、内壁转角增量差的绝对值占四段绝对值之和的中位数为68.38%～74.13%。由此，外圈读数作为局部弯曲出现时刻的指示量，与用整截面位移估计混凝土截面曲率，是两个不同的用途。')
at(5,61,'match',['MATCHED_STRESS.md','matched_parts.csv','paired_window_check.csv','paired_window_check.json','quick_match_windows.csv','quick_match_counts.csv','A90_W50_30_8F03_whole.csv.gz','S90_W50_30_8F03_whole.csv.gz'])
paragraph('选取同一时刻比较改前改后应力时，还应检验两处读数误差之差。对同一构件，令P₀、P₁为两个构造各自的时程峰值，L₀、L₁为共同取值时刻的区域最大值，dᵢ=Pᵢ−Lᵢ。设各读数的漏峰率均不超过ε，且0≤ε<1。由Lᵢ≤Pᵢ≤Lᵢ/(1−ε)可得')
eq('uncertain',r'L_1-\frac{L_0}{1-\varepsilon}\leq P_1-P_0\leq\frac{L_1}{1-\varepsilon}-L_0')
paragraph('式（@uncertain@）中，若区间包含零，仅由允许漏峰率便无法判别差值方向。实际读数差为L₁−L₀=P₁−P₀+d₀−d₁。两构造漏峰程度不同，且误差之差大于原峰值差绝对值时，读数差与峰值差可能异号。')
u=only(read('quick_match_counts'),designs='A90+S90',component='Fo')
assert u['n']=='337'and u['small_opposite']=='4'and u['tenth_opposite']=='1'
paragraph('以原塔和钢塔底节下缘增至40 mm的模型为例。对两构造分别构造式（@preserve@）的四区时刻交集，再将两交集取交。378个组合时段中，339个时段的两构造各自有满足1%要求的时刻，其中337个时段能找到满足两构造全部八项读数要求的共同时间。对每一时段，选择八个相对低估率中最大值最小的时刻。以0.0001 MPa为方向辨别下限，337个时段中法兰外区的读数差与实际峰值差有4个异号。若要求两个差值的绝对值均大于0.1 MPa，仍有1个异号。')
part=read('matched_parts');receipt=get(path('paired_window_check.json'))
assert receipt['two_peaks_same_tick']and len(receipt['common_time_s'])==6 and receipt['ticks']==21278
rows=[['时刻/s','原塔','钢底加厚','平衡项','风效应项','地震项','改变量']]
for r in part:
 rows.append([num(r['time']),num(r['base'],4),num(r['after'],4)]+[inc(r[k],4)for k in ('gravity','wind','seismic','diff')])
tab('errsign','同一积分点的法兰外区等效应力和改变量分解','Outer flange stress at one integration point and contributions to its change',rows,[16,22,24,20,21,19,19],
 '单位为MPa。50 m/s停驻风，30 s开始输入八度多遇第3对。平衡项包含初始张拉和重力。三项按同一时刻两构造的总偏应力张量之和投影，采用式（@work@）的偏应力内积。')
paragraph('表@errsign@中，两个构造均在62.685 s达到外区峰值。此时加厚构造混凝土顶节的应力低于其自身峰值1.138%，使该时刻不在交集内。共同取值的6个时刻中，最大低估率最小者为108.375 s，最大低估率为0.867%。此时原塔读数偏低0.8217 MPa，钢底加厚后偏低0.4641 MPa。两项相差0.3575 MPa，使峰值降低0.1274 MPa被误判为升高0.2301 MPa。其余5个共同取值时刻的差值也均为正。')
paragraph('为排除空间位置变化的影响，逐一复核两构造地震时段内21 278个时刻、112 512个积分点。表@errsign@的两个时刻均由高程112.096 m、方位10.104°的同一积分点控制。比较两构造该点六个应力分量，风效应项由−0.3047增至+0.0406 MPa，解释了两时刻差值变化的主要部分。由此，选图所需的相对误差与区分构造效果所需的精度应分别控制。构造取舍依据各自全时段峰值，共同时刻用于解释荷载与平衡应力的作用。')

at(5,61,'limit',['PEAK_BOUND.md','quick_bound_summary.csv','quick_bounds.csv','peak_bound.py'])
paragraph('由式（@uncertain@）两端分别大于零或小于零可知，在仅已知两项读数均符合给定低估率上界的条件下，峰值改变量能确定为同一增减方向的充要条件为')
eq('limitloss',r'\varepsilon<\varepsilon_{\mathrm{cr}}=\frac{|L_1-L_0|}{\max(L_0,L_1)}')
paragraph('式中，εcr为按读数差得到的临界低估率。取等号时，峰值差仍有可能为零。两个读数越接近，允许的低估率越小。实际分析须先根据完整时程核实读数误差。该条件用于考察已有时程截取成云图之后丢失的信息，不能从任意一帧直接推得峰值差。')
t0=subset(read('quick_bound_summary'),designs='A90+S90')
rows=[['部位','可判降低','可判升高','区间含零','读数差反向','临界值中位数/%']]
for k,ttl in [('S','钢塔底节'),('Fi','法兰内区'),('Fo','法兰外区'),('Ct','混凝土顶节')]:
 q=only(t0,component=k)
 assert sum(int(q[v]) for v in ['lower','higher','includes_zero'])==337
 rows.append([ttl]+[q[w] for w in ['lower','higher','includes_zero','raw_opposite']]+[num(q['critical_median_pct'])])
tab('boundcounts','原塔与钢塔底节加厚模型在共同取值时刻的峰值差判别','Signs of peak changes inferred from common times for the original and the thicker steel wall',rows,[26,20,20,21,25,34],
 '各行为相同的337个时段。区间按1%低估率计算。反向指读数差与峰值差异号且绝对值均超过0.0001 MPa。')
q=only(read('quick_bounds'),designs='A90+S90',component='Fo',key='W50_30_8F03')
assert float(q['lower_MPa'])<float(q['correct_delta'])<float(q['upper_MPa']) and q['sign']=='0'
paragraph('表@boundcounts@中，同一批取值时刻足以判定333个时段的钢塔底节应力峰值降低。法兰外区有310个时段的差值区间包含零，其中4个时段直接用读数差会判断反向。表@errsign@中108.375 s对应的临界低估率为0.205%，若只知两项读数低估率不超过1%，峰值差的取值范围为−0.900～+1.362 MPa。即使图中每个构件都接近峰值，也可能看不出相邻构件较小的应力变化。')
at(5,61,'common4',['FOUR_ARCHIVE.md','final_match_groups.csv','final_match_counts.csv','final_bound_summary.csv','stored/common_time_4.json','matched_times.py','peak_bound.py'])
times4=only(read('final_match_groups'),designs='A90+S90+B90+T90',wind='WE')
assert [int(times4[k])for k in ('one_each','common','disjoint','one_insufficient')]==[339,336,3,39]
assert sum(int(times4[k]) for k in ('common','disjoint','one_insufficient'))==378
paragraph('若需在同一时刻比较原塔、仅钢侧加厚、仅混凝土侧加厚和两侧同时加厚四种构造，每个时段都要核对16项应力。在相同的1%低估率要求下，336个时段可取同一时刻。另有3个时段在各构造内都可取一个时刻，但四个时刻集合没有交集。其余39个时段至少有一种构造需要取两个时刻。因而选取对照云图还须区分单个构造内部的不同步与构造之间的不同步。')
at(5,92,'tendons',['original_tendon_ring.csv','original_tendon_groups.csv','tendon_AW90_native.csv','tendon_AW90_points.csv','tendon_ring_checks.json','tendon90.py'])
r=only(read('tendon_AW90_native'),at='Fi')
assert abs(float(r['time_s'])-77.635)<1.e-6 and abs(float(r['total_MN'])-48.913429)<1e-6
paragraph('预应力筋总拉力的变化较小时，还需检查各束的应力差。以六层法兰原塔模型为例，36束筋沿半径1.75 m的圆周以10°间隔布置，每束等效面积为1 120 mm²。以x轴正向为零度，朝z轴正向计角。对同一时刻的36个轴向应力值作周向分解，保留均值和一阶谐波，其余记为余项。')
eq('ptcos',r'\sigma_j=\bar{\sigma}+a\cos\theta_j+b\sin\theta_j+e_j')
paragraph('按等权最小二乘求得系数a和b，余项与常数、正弦及余弦三列正交。设每束面积为Aₚ，布置半径为Rₚ，则36束筋的轴向合力Nₚ及其对塔轴所在截面中心的水平合弯矩模Mₚ为')
eq('pttorque',r'N_p=36A_p\bar{\sigma},\qquad M_p=18A_pR_p\sqrt{a^2+b^2}')
paragraph('式（@pttorque@）利用均匀布束的离散正交性。总拉力只与均值有关，绕截面中心的弯矩只与应力的一阶周向分量有关。这里的周向阶次描述同一截面各束的应力分布，与塔筒的自振阶次无关。')
fig('ptring','法兰内区峰值时刻与合力峰值时刻的36束筋应力增量','Changes in tendon stress at the peaks of inner flange stress and total tendon force','v34_tendon.png')
paragraph('25 m/s风与七度设防第7对组合下，法兰内区等效应力与单束最大应力均在77.635 s达到峰值。36束合力由重力平衡末的48.901 MN增至48.913 MN，仅增12.152 kN。此时方位330°处的应力比平衡末增加85.572 MPa，直径另一端150°处的应力减少84.969 MPa。两束的总应力分别为1 297.284和1 128.969 MPa。各束的水平合弯矩模为2.975 MN·m。到106.675 s，36束合力达到峰值48.934 MN，合弯矩模却降至1.401 MN·m。')
s=only(read('original_tendon_groups'),category='WE')
assert int(s['n'])==378 and abs(float(s['diff_MPa_median'])-97.79436)<1.e-5
paragraph('原塔378个风震时段逐一取法兰内区峰时，筋束总拉力相对于重力平衡状态的变化介于−17.341和+45.186 kN之间。每一时刻36束筋轴向应力的极差为11.248～468.301 MPa，中位数97.794 MPa。由此可见，总拉力的变化较小仍可伴随较大的周向差异。该结果对应直线等效筋模型，未计筋束沿程摩擦和锚具滑移。')

at(5,236,'wall_term',['WALL_MECHANICS.md','wall_single_rows.csv','wall_single_means.csv','wall_single_check.json','wall90.py','wall_check.py','EXTENSION.md'])
paragraph('钢塔底节与混凝土顶节分别加厚后，两处的应力峰值都下降。为考察降幅能否由截面系数变化解释，在90阶模型上分别取两处原塔峰值所在时刻。将钢塔底节下缘由约39 mm加厚至40 mm，增量向上缘递减为零。另一构造将混凝土顶节中部由457 mm加厚至467 mm，上下缘保持原厚度。改前改后取相同单元、相同自然坐标的积分点。外轮廓不变，点的实际半径随内轮廓调整。')
paragraph('在每一水平截面上，沿用式（@fitmat@）的基函数r和矩阵G，将竖向位移换为塔壁轴向应力。以截面上轴向应力的面积积分及其一阶矩构成内力向量f。分别对钢塔壁和混凝土壁积分，均不计筋束自身所受轴力。截面名义应力在积分点P处为')
eq('walln',r'\sigma_{\mathrm{n}}=\mathbf{l}\mathbf{f},\quad \mathbf{l}=\mathbf{r}_P^{\mathsf{T}}\mathbf{G}^{-1},\quad\mathbf{f}=\int_A\mathbf{r}\sigma_{yy}\,\mathrm{d}A')
paragraph('钢塔在相同高程按高斯点积分，原网格的混凝土在各单元中面按面积积分。以Δ表示加厚后减原塔，上横线表示两构造的算术平均。将两构造的名义应力之差分为几何项与内力项，可避免先改截面、后改内力或相反次序导致分量不同。')
eq('walln2',r'\Delta\sigma_{\mathrm{n}}=\Delta\mathbf{l}\,\overline{\mathbf{f}}+\overline{\mathbf{l}}\,\Delta\mathbf{f}')
paragraph('令p为钢塔等效应力或混凝土最大主应力。取混凝土的符号因子s=1，钢塔取原峰值点轴向应力的符号。钢塔底节在378个风震时段的对应点均受压，因而s=−1。在改前改后各自峰值之差ΔP中，另记改后峰值减去改后对应点在原峰时的读数为δ。则')
eq('wallall',r'\Delta P=s\Delta\sigma_{\mathrm{n}}+s\Delta(\sigma_{yy}-\sigma_{\mathrm{n}})+\Delta(p-s\sigma_{yy})+\delta')
paragraph('式（@wallall@）右侧第二项为截面轴力和双向弯矩不能解释的局部轴向应力变化，第三项反映从轴向应力换算到所用应力指标的差别，末项反映控制点及峰时改变的影响。为使各分项之和等于总变化，表@wallparts@列出配对差的算术平均。')
q=read('wall_single_means')
rows=[['加厚部位','荷载','几何项','内力项','局部项','其他分量','峰位及时刻','峰值差']]
for code,name in [('S90','钢侧'),('B90','混凝土侧')]:
 for cat,gname in [('W','风'),('E','地震'),('WE','组合')]:
  r=only(q,design=code,category=cat)
  vals=[float(r[k])for k in ['geometry','section_loads','residual_axial','other_components','migration','change']]
  assert abs(sum(vals[:-1])-vals[-1])<1.e-7
  rows.append([name,gname]+[inc(v)for v in vals])
tab('wallparts','两项局部加厚方案中本侧应力峰值变化的分项均值','Mean contributions to the change in peak stress on the thickened side',rows,[21,14,17,17,17,19,22,17],
 '单位为MPa。风、地震和组合分别为3段、63组和378个时段。几何项与内力项分别取式（@walln2@）右侧两项乘以s。')
u=only(q,design='S90',category='WE');v=only(q,design='B90',category='WE')
assert u['nominal_up']=='0' and v['nominal_up']=='155'and v['fit0_negative']=='91'
paragraph('组合荷载下，钢塔底节几何项中由弯曲和轴力产生的应力变化分别为−2.114和−0.238 MPa。弯曲项占主要部分。图@stressfit@中，钢塔截面名义应力按受压为正取值，378个时段的名义值与等效应力峰值均随加厚而降低。混凝土顶节的弯曲几何项为−0.069 MPa，轴力几何项为+0.056 MPa。面积增加使名义压应力的绝对值减小，抵消了大部分由截面惯性矩增加引起的名义弯曲应力降幅。')
fig('stressfit','单侧加厚前后名义应力与全时程峰值的配对差','Paired changes in nominal stress and maximum stress following one-sided thickening','v34_stress_fit.png')
paragraph('图中虚线为两种差值相等。混凝土顶节的名义应力在155个时段上升超过0.0001 MPa，局部主拉应力峰值却全部下降。原塔主拉应力峰值在111.65 m高程外半壁，其中91个时段对应点的名义轴向应力为压应力。以50 m/s停驻风、第30 s输入六度罕遇第1对地震动为例，原塔在62.775 s达到峰值。该点名义应力由−2.091变为−2.059 MPa，积分点实际轴向应力由18.350降至18.235 MPa，整个顶节的主拉应力峰值由18.371降至18.260 MPa。')
paragraph('对上述混凝土顶节外半壁的局部项按加载阶段分解。378个时段的配对差均值为−0.178 MPa，张拉、后续重力及风震增量分别贡献−0.134、+0.009、−0.053 MPa。张拉与重力的贡献取自反复使用的同一平衡场。由此可见，混凝土侧的局部应力差在施加风震荷载以前已经形成，单用弯矩除以截面系数会遗漏这一影响。')

at(5,236,'scale',['peak_sector.py','grid_pairs.py','grid_pairs.csv','grid_comparison.csv','grid_summary.csv','zone90.py','AB90_zone.csv','R90_zone.csv','I90_zone.csv']+[k+lt+'.csv' for k in ('A90','B90','RA9','IA9','RB9','IB9')for lt in ('_point_terms','_parent_points')])
paragraph('为区分应力沿厚度的变化和网格改变引起的取样差异，在法兰下方111.30～112.00 m内固定周向48个区间，每个区间覆盖7.5°和混凝土壁厚的外半侧。按各构造实际的积分体积作轴向应力加权平均。原网格每区只有一个积分点，两类细网格在相应位置分别有4和32个积分点。每个时刻先在各区内部求平均，再取各区各时刻的最大值。三种网格按同一组八度地震动逐条配对。')
rows=[['网格','弯矩变化/%','主拉峰值变化/%','分区均值变化/%','外区峰值变化/%']]
for tag,_,_,lab0 in meshes[1:]:
 rows.append([lab0]+[inc(gsm(tag,what+'_0_relative_pct'),2)for what in ('MF_magnitude','Ct','C22avg','Fo')])
tab('gridsizes','原塔顶节网格改变后的响应差异','Sensitivity of the original tower response to the concrete mesh',rows,[24,26,32,33,31],
 '分母取每条地震动在原网格下的相应结果。各列为21个配对变化率的中位数。主拉峰值取顶节积分点最大主应力，分区均值指外半壁轴向应力区均值的峰值。')
paragraph('从原网格改为细网格R，21组输入的法兰中面弯矩峰值变化为−0.865%～+0.618%，顶节积分点最大主应力峰值却升高4.550%～32.063%。主拉峰值和分区轴向应力均值的变化方向相反。两者的应力分量与空间范围均不相同，需要在同一峰时、同一位置逐项核对。')
rows=[['网格','高程/m','主拉峰值','同点轴向','同区平均','张拉','重力','地震']]
for _,m0,_,name0 in meshes:
 rec=only(read(m0+'_point_terms'),record='R02')
 assert rec['top_outer']=='1'
 rows.append([name0,num(rec['y'])]+[num(rec[k]) for k in ('principal','axial','sector_at_peak')]+[inc(rec[k])for k in ('prestressing','gravity','dynamic')])
tab('zonept','原塔八度罕遇第2对下的积分点拉应力与同区平均值','Local tensile stress and sector average under intensity VIII rare motion R02',rows,[19,18,19,19,19,17,17,17],
 '应力单位为MPa。每行以该网格的主拉峰时和所在分区为准。后三项依次为初始张拉、随后加载重力和地震输入引起的同点轴向应力与同区平均值之差。')
paragraph('表@zonept@中，原网格的一个积分点位于111.650 m，细网格R的峰值点位于111.825 m。后者在同一时刻的最大主应力为28.237 MPa，轴向应力为28.066 MPa，两者相差0.171 MPa。该点轴向应力比同区平均值高9.741 MPa，张拉、重力和地震分别贡献+3.405、−0.593和+6.929 MPa。因此在此例中，两项读数之差主要来自分区内的轴向应力梯度。原网格在该分区只有一个取值点，无法反映此项差别。')
rows=[['网格','主拉峰值差','分区峰值差','名义项','局部项','张拉贡献','下降数']]
for tag,_,_,lab0 in meshes:
 rows.append([lab0]+[inc(gsm(tag,k,'mean'))for k in ('Ct_diff','C22avg_diff','zone_outer_fit_total','zone_outer_loc_total','zone_outer_loc_PT')]+[str(round(gsm(tag,'C22avg_diff','down')))])
tab('zonecheck','混凝土顶节加厚对上缘应力的影响随网格的变化','Effect of concrete thickening on stress near the upper edge across meshes',rows,[19,22,23,20,20,22,18],
 '应力为改后减原塔，单位为MPa，表列21个配对差的算术平均值。名义项和局部项取原塔分区峰时及其分区。张拉贡献为局部项的一部分。下降数按分区峰值下降超过0.0001 MPa统计。')
fig('meshvol','混凝土顶节加厚后三种网格的逐条应力变化','Changes in stress for each input and mesh after thickening the top concrete segment','v34_grid.png')
assert all(gsm(tag1,'C22avg_diff','down')==21 and gsm(tag1,'Ct_diff','down')==21 for tag1,_,_,_ in meshes)
paragraph('表@zonecheck@与图@meshvol@表明，虽然混凝土顶节局部应力的绝对值受积分点位置影响较大，同一网格下将顶节中部加厚10 mm，三套网格中21组地震动的主拉峰值及外半壁分区轴向应力峰值均下降。两种细网格分区峰值降幅的中位数分别为0.083和0.080 MPa，21组中分别有9组超过0.1 MPa。')
paragraph('对外半壁分区的轴向应力，在各轴向积分层按面积权重拟合常量与两个水平坐标的一次项，所拟应力与原场有相同的轴力和双向弯矩。用原场减去拟合值，得到与这三种截面内力正交的局部项。在原塔分区峰时，细网格R和I拟合项的改变量平均约为+0.004 MPa，而局部项平均分别为−0.137和−0.134 MPa。仅张拉阶段的局部项就分别改变−0.107和−0.105 MPa。两种单元对这组输入的解释一致，即顶节加厚的主要作用是改变边缘的预压分布，其减拉幅度不能仅由名义抗弯截面系数的变化说明。')
paragraph('法兰外区的最大等效应力则不同。原网格中7组升高、14组降低。细网格R和I下21组均降低，降幅中位数分别为1.946和1.695 MPa。与之相邻的法兰内区在两套细网格下均有21组升高，升幅中位数为0.027和0.027 MPa，其中分别有6组和5组超过0.1 MPa。两侧的升降幅度和原有应力水平都要分别比较，不能以一处减小代替整块法兰受力改善。')
at(5,253,'opposite',['AB90_explain.csv','AB90_points.csv','AB90_angle.csv','AB90_gap.csv','B90_E_terms.csv','B90_all_rivals.csv','B90_all_effects.csv','OPPOSITE.md','solver_images/ring/8D07_change_outer.png'])
paragraph('同一积分点的等效应力变化不能直接给出整个外区的峰值变化。以下用原塔八度三水准各7对输入，将混凝土顶节中部的壁厚增加10 mm，其他参数不变。先比较原塔外区峰值所在的同一时刻、同一积分点，再放开位置限制，最后分别搜索两种构造的全部时刻。顶节在周向、径向、竖向分别划分48、2、4个单元。')
g=read('AB90_gap');v=read('AB90_explain')
assert set(r['case']for r in g if int(r['opposite_leads']))=={'8D07','8R04'}
rows=[['记录','时刻/s','构造','原峰值点','直径对侧','前者减后者']]
for case,rname in [('8D07','设防第7对'),('8R04','罕遇第4对'),('8R03','罕遇第3对')]:
 for code,lbl in [('A90','原塔'),('B90','加厚')]:
  q=only(g,case=case,model=code)
  rows.append([rname,num(q['t_s']),lbl,num(q['reference_MPa']),num(q['opposite_MPa']),inc(q['gap_MPa'])])
tab('opp','混凝土顶节加厚前后法兰外区直径两端的等效应力','Equivalent stress at diametrically opposite points of the outer flange before and after wall thickening',rows,[28,18,16,26,25,28],
 '单位为MPa。各记录取原塔全时段峰值时刻。原峰值点为原塔外区最大等效应力所在的积分点，对侧与其半径、高程相同。')
paragraph('在设防第7对输入下，法兰外区原峰值点位于109.896°，高程112.096 m，半径2.445 m。加厚后，原点应力降低1.129 MPa，直径对侧289.896°处则升高1.027 MPa。对同一时刻重新搜索整圈，外区最大值由315.630增至316.179 MPa，体积加权均值却减小0.140 MPa。罕遇第4对在原峰时也出现这一位置交换，改后全时段峰值较该时刻晚0.005 s。另19对在相同时刻未出现上述直径两端的次序交换。')
fig('circle','八度设防第7对原峰时法兰外区沿圆周的等效应力变化','Circumferential stress changes in the outer flange at the original peak time of record D07','v34_circle.png')
paragraph('图@circle@的横坐标由整体坐标系的正X向正Z量取。两构造同一方位的局部最大值可对应不同的积分点。为解释直径两端应力的变化，另按两端各自固定的积分点计算张量分量。在两点各自的圆柱坐标系中，原塔张拉后径向正应力均为−22.628 MPa，加厚后均为−21.732 MPa。原塔地震弯曲引起的竖向应力增量却分别为+178.311和−177.838 MPa。相同方向的预压变化作用于两组方向相反的弯曲应力，因而对两侧等效应力的影响不同。')
paragraph('记下标0和1分别表示原塔及加厚塔。在固定积分点处，将总应力张量写为张拉末态P、张拉后施加重力引起的变化H以及动力增量D之和。按式（@work@）相同的平方差展开，将改前、改后的等效应力差分为三个加载阶段的贡献。')
eq('forced',r'q_1-q_0=\sum_{X\in\{P,H,D\}}\frac{3\,\mathrm{dev}(\boldsymbol{\sigma}_1+\boldsymbol{\sigma}_0):\mathrm{dev}(\mathbf{X}_1-\mathbf{X}_0)}{2(q_1+q_0)}')
rows=[['记录及位置','张拉项','重力项','地震项','合计']]
for case,name,pt in [('8D07','设防第7对原点','reference'),('8D07','设防第7对对侧','opposite'),('8D07','设防第7对两点差','contrast'),('8R04','罕遇第4对两点差','contrast'),('8R03','罕遇第3对原点','reference')]:
 q=only(v,case=case,point=pt);vals=[float(q[a])for a in ['change_tension','change_gravity_after_tension','change_D','diff']]
 assert abs(sum(vals[:3])-vals[3])<1e-7
 rows.append([name]+[inc(x,4)for x in vals])
tab('steps','混凝土顶节增厚对外区等效应力的分步影响','Contributions of prestressing, gravity and ground motion to changes in equivalent stress',rows,[44,24,24,24,24],
 '单位为MPa。两点差先按原峰值点减直径对侧，再按加厚后减加厚前。各项按同一总应力状态作投影。')
paragraph('设防第7对输入下，两点的应力差由+0.479变为−1.677 MPa。张拉项对差值变化的贡献为−2.217 MPa，重力与动力两项合计+0.061 MPa。原峰值点比对侧仅高0.479 MPa，张拉项的改变已足以使两点排序交换。直接采用两点的应力差可以区分初始优势很小的位置交换与原控制点始终占优的情形。')
q=only(read('B90_E_terms'),key='E_8R03',metric='Fo')
assert abs(float(q['delta_total_fixed'])-.672552)<.000002
paragraph('罕遇第3对在54.550 s的原峰值点比对侧高43.162 MPa。加厚后仍由这一点控制。在该点，平衡场和动力增量各自的等效应力分别由64.903、142.989 MPa降至64.764、142.938 MPa，两组偏应力张量的夹角余弦却由0.442增至0.458。将等效应力平方中的交叉项按幅值乘积与夹角余弦作对称差分，方向变化贡献+0.820 MPa，幅值有关各项合计−0.147 MPa。总等效应力由181.300升至181.973 MPa。该分解与表@steps@分别按方向与加载阶段描述同一改变量，二者不可重复相加。')

at(5,253,'spin',['grid_pairs.csv','grid_summary.csv','R90_explain.csv','I90_explain.csv','R90_gap.csv','I90_gap.csv','diameter90.py','read_ring.py'])
rows=[['输入','网格','峰时/s','原塔差值','改后差值','张拉项','重力项','地震项']]
for rkey,ttl in [('D07','设防7'),('R04','罕遇4')]:
 for tag,_,_,lab0 in meshes:
  r=only(gp,pair=tag,record=rkey)
  assert abs(float(r['gap1'])-float(r['gap0'])-sum(float(r[t]) for t in ('delta_PT','delta_G','delta_dyn')))<1.e-6
  rows.append([ttl,lab0,num(r['Fo_t0'])]+[inc(r[t]) for t in ('gap0','gap1','delta_PT','delta_G','delta_dyn')])
tab('swing','顶节网格改变对法兰外区两点应力差的影响','Difference between diametrically opposite stresses across concrete meshes',rows,[16,19,18,19,19,18,18,18],
 '单位为MPa。每行固定相应网格原塔外区的峰值积分点和时刻，按原点减对侧计算应力差。后三项之和等于改后差值减原塔差值。')
at(5,253,'motioncheck',['grid_surfaces.csv','TIE_CONTRAST.md','GRID_R.md','common_grid_contrast.csv','common_grid_states.csv','common_grid_check.json','common_grid_pairs.csv','common_grid_summary.csv','common_grid_tensors.csv','common_grid.py','check_common_grid.py'])
assert get(path('common_grid_check.json'))['passed']
surf=subset(read('grid_surfaces'),face='top')
assert len(surf)==6 and len({r['tie_keyword_sha256']for r in surf})==1
paragraph('表@swing@的两种细网格中，原塔两点应力差在八度设防第7对下均大于47 MPa，罕遇第4对也有相近差距。顶节加厚后，张拉引起的变化仍使两点差值减小，但其量级已不足以使对侧超出原峰值点。两次转至直径对侧的现象只在原网格复现，不能据此将位置交换视作本构造在地震下必然发生的现象。')
paragraph('为了区分每套模型自行取峰与同点同刻的差别，将三套网格的原塔与加厚塔都固定在原网格原塔的外区峰时。原网格下，混凝土顶节顶面有96个单元面、144个节点，细网格为192个面、240个节点。两者端面面积均为7.0014 m²，法兰承托面含1 080个单元面。改变顶节网格同时改变了实体变形插值和参与绑定的节点布置，因而需追查相同法兰积分点的平衡应力。')
common6=read('common_grid_states')
assert len(common6)==126
rows=[['顶节网格','原塔两点差','改后两点差','原位置变化','对侧变化','外区峰值差']]
for tag,aa,bb,lab0 in meshes:
 u=only(common6,model=aa,record='D07');w=only(common6,model=bb,record='D07')
 assert int(u['element'])==13674 and u['ip']=='6' and abs(float(u['t_s'])-62.995)<1e-7
 rows.append([lab0,inc(u['gap']),inc(w['gap'])]+[inc(float(w[k])-float(u[k]))for k in ('first','opposite','peak')])
tab('crossg','在相同法兰积分点比较混凝土加厚前后的应力','Stress comparison at identical flange integration points across the three meshes',rows,[24,24,24,24,20,26],
 '八度设防第7对，单位为MPa。前四个数值列取62.995 s的109.896°与289.896°两点，最后一列取加厚后全时段峰值减原塔全时段峰值。')
moves6=read('common_grid_contrast')
rows=[['顶节网格','原塔两点差变化','张拉项','重力项','地震项']]
for tag,aa,bb,lab0 in meshes[1:]:
 r=only(moves6,grid=tag,record='D07')
 total=float(r['new_gap'])-float(r['original_gap'])
 assert abs(total-sum(float(r[k])for k in ('initial_change','gravity_change','seismic_change')))<1.e-6
 rows.append([lab0,inc(total)]+[inc(r[k]) for k in ('initial_change','gravity_change','seismic_change')])
tab('crossg2','原塔两点等效应力之差随顶节网格改变的分项','Changes in the opposed-point stress contrast of the original tower owing to discretization',rows,[24,41,26,26,26],
 '原塔细网格减原塔原网格，单位为MPa。取表@crossg@中同一对积分点和同一时刻，按总偏应力的平方差恒等式计算。')
paragraph('表@crossg@和表@crossg2@中，三种网格加厚后原位置应力均降低，直径对侧均升高。决定全区峰值变化方向的差别在于两处原有的应力差。原塔由原网格改为细网格R，两点差值提高47.543 MPa，其中张拉项贡献45.463 MPa，地震项为−0.253 MPa。细网格I下分别为48.823、46.208和−0.298 MPa。此处张拉项是初态应力改变投影到合成等效应力差上的贡献，并非两个位置张拉末等效应力的简单相减。')
paragraph('除该例外，进一步对21组地震输入分别固定原网格原塔的外区峰值时刻，按相同的法兰单元和积分体积对外区等效应力求加权平均。三套网格下外区均值逐条降低，中位降幅依次为0.373、0.466和0.446 MPa。由此可见，较大范围内的受力变化与一个位置上的最大应力变化对网格的敏感程度不同。局部控制点应给出空间分布、网格和预压状态，不能仅凭一套离散的峰值断定实体构造的薄弱方位。')
at(5,253,'tieorder',['order_readings.csv','order_sections.csv','order_summary.csv','order_points.csv','order_verify.py','order_verify.json','tie_order.py','order_results.py','grid_surfaces.csv']+[c+t for c in ('UA9','UB9')for t in ('_run.json','_input.json','_quality.json')])
rv=read('order_readings')
ev=read('order_summary')
ckr=get(path('order_verify.json'));assert ckr['success'] and ckr['n_regions']==16
assert all(get(path(c+'_run.json'))['passed']and get(path(c+'_quality.json'))['ok']for c in ('UA9','UB9'))
paragraph('上述对照还存在一个影响因素。混凝土网格加密既改变了壁厚及高度方向的积分点位置，也改变了绑定面两侧网格的疏密关系。为辨别约束离散的影响，保持顶节原网格、预应力及动力输入，分别对原塔和加厚塔交换112.00 m高程处的绑定主从面。原设置以法兰底面为主面，交换后以较疏的混凝土顶面为主面。法兰承压范围内的1 296个从面节点均在0.1 mm的位置容差范围内。两种设置均保持界面位移协调，单独讨论界面分离时再采用接触模型。')
rows=[['主面','构造','弯矩','钢塔底节','法兰内区','法兰外区','混凝土顶节']]
for ii,cd in enumerate(['A90','B90','UA9','UB9']):
 r=only(rv,model=cd)
 assert r['record']=='8D07'
 rows.append(['法兰底面'if ii<2 else'混凝土顶面','原塔'if ii%2==0 else'加厚塔']+[num(r[t])for t in ('M','S','Fi','Fo','Ct')])
tab('sidecase','钢混界面主从设置改变前后的弯矩与应力峰值','Peak moment and stresses for two main and secondary surface assignments',rows,[26,17,20,20,21,21,22],
'八度设防第7对地震动。法兰中面水平合弯矩增量单位为MN·m，其余列单位为MPa，各项分别取峰。前两行由原模型的脉冲响应重建，后两行直接输入同一地震动。')
u0=only(ev,base='A90',after='UA9')
u1=only(ev,base='UA9',after='UB9')
assert num(u0['Fo'])=='7.523' and num(abs(float(u0['M'])/float(only(rv,model='A90')['M']))*100)=='0.012'
paragraph('表@sidecase@中，仅交换绑定面的主从设置，原塔弯矩峰值相差0.012%，外区等效应力峰值却相差7.523 MPa。固定62.995 s和上述两个对径点，原塔应力差从0.479 MPa增至44.411 MPa。按张拉、重力、地震三阶段投影分解，43.932 MPa增量中各项分别为+43.143、+1.527、−0.737 MPa。')
paragraph('在两种绑定设置下，混凝土加厚使上述两点的等效应力差分别减小2.156和2.171 MPa，相差仅0.015 MPa。这一减小量在原设置下足以使对侧超过原控制点，交换主从面后却远小于两处原有的应力差。全外区重新搜索的峰值变化因而由+0.549 MPa变为−1.180 MPa。相应的外区体积加权均值分别降低0.140和0.093 MPa，顶节主拉应力峰值分别降低0.291和0.280 MPa。这组对照表明，截面合弯矩接近并不能保证局部峰值位置及其幅值相同。两类设置中的峰值只反映各自的离散约束条件。确定实物中的局部高应力区，还需结合实际承托范围、预应力传力位置和界面刚度判断。')
at(5,256,'mapdelta',['SAME_POINT_MAPS.md','solver_images/alterations/maps_S90_B90.csv','prepare_delta.py','check_delta.py','view_delta.py']+['solver_images/alterations/W25D07_'+c+'_minus_original_'+reg+'.png' for c,reg in [('S90','S'),('B90','Ct'),('S90','Fo'),('B90','Fo')]])
paragraph('取第4章25 m/s极端湍流风与七度设防第7对地震动的组合，考察同一改动对两处相邻构件的影响。将每个构造在原塔峰值时刻的模态应力增量与其平衡应力合成，钢件取等效应力，混凝土取最大主应力。对两套结果按相同单元及积分点求差，在原塔未变形网格上绘制标量场，如图@wallmap@所示。')
z=read('solver_images/alterations/maps_S90_B90')
assert len(z)==8 and sum(int(r['n'])for r in z)==225024 and max(float(r['viewer_max_error_MPa'])for r in z)<1.2e-7
assert max(abs(float(only(z,design=c,region='Fo')['difference_at_original'])-x)for c,x in [('S90',1.003),('B90',.524)])<.00051
fig('wallmap','两处塔壁分别加厚后的应力变化（单位为MPa）','Changes in stress after thickening each wall separately (MPa)','v34_wall_change.png')
paragraph('在77.630 s，钢壁加厚使钢塔底节峰值点等效应力降低2.842 MPa。在77.645 s，混凝土侧加厚使顶节峰值点主拉应力降低0.255 MPa。两项改动却使77.665 s法兰外区原峰值所在的第13477号单元第3积分点分别升高1.003和0.524 MPa。图中同一圈内增减区域并存。加厚后外区峰时分别为77.660和77.680 s，各自搜峰所得升幅为1.007和0.532 MPa。')

at(5,256,'four',['factor_check.json','factor_cases.csv','factor_summary.csv','factor_without_event.csv','factor_tradeoff.csv','factor90.py','T90_run.json','T90_quality.json','NATIVE_PAIR.md','native_pair_25.csv','native_pair_check.csv','EXTENSION.md','T90_paired_groups.csv','wall_four_means.csv'])
paragraph('对两处塔壁同时加厚时，若直接把两次单独改动的降幅相加，相当于假定另一侧厚度的变化不影响本侧改动的效果。为检验这一假定，对同一输入下原塔、钢侧加厚、混凝土侧加厚及两侧同时加厚四种构造分别建立平衡状态和振型基底。两侧厚度沿塔高的改变量与单独加厚时相同。三种改动分别增加实体质量671、564和1 235 kg。')
paragraph('以某一区域的应力峰值P为例，两个下标分别表示钢侧和混凝土侧是否加厚，0为原厚度，1为加厚。两项单独改动的预测值与实际同时改动的结果之差用混合差分I表示，取同时改动的结果减预测值。')
eq('mixedwall',r'I=P_{11}-P_{10}-P_{01}+P_{00}')
paragraph('式中，I的量纲与P相同。若比较同一构造在两项外荷载下的线性响应增量，可以按同一振型基底逐分量叠加。壁厚改变会同时影响截面性质、惯性、平衡状态和振型，且取应力不变量和搜索峰值都不满足线性叠加关系。因此，式（@mixedwall@）衡量给定尺寸改动下相加估计的偏差，不能将其直接解释为材料进入非线性的程度。')
a=get(path('factor_check.json'))
assert a['numeric_checks']==2304 and a['common_windows']==444 and a['max_difference_MPa']<8e-6
assert get(path('T90_run.json'))['passed'] and get(path('T90_quality.json'))['ok']
pairs4=read('factor_summary');place4=[('S','钢塔底节'),('Fi','法兰内区'),('Fo','法兰外区'),('Ct','混凝土顶节')]
test04=read('native_pair_25')
assert len(test04)==4 and len(read('factor_cases'))==1776
rows=[['部位','原塔','钢侧加厚','混凝土加厚','两侧加厚','混合差分']]
for k,ttl in place4:
 r=only(test04,region=k)
 rows.append([ttl]+[num(r[m0+'_MPa'])for m0 in ['AW90','S90','B90','T90']]+[inc(r['residual'],4)])
tab('factor_native','相同风震组合下四种壁厚构造的区域应力峰值','Regional stresses of four wall configurations under the same wind and earthquake input',rows,[28,20,24,28,23,23],
 '25 m/s极端湍流风，30 s输入七度设防第7对。钢塔和法兰取等效应力，混凝土取最大主应力。单位为MPa，差分按未舍入值计算。')
paragraph('由表@factor_native@可见，两侧同时加厚，钢底和混凝土顶节分别降低2.999和0.254 MPa，法兰内区降低0.146 MPa，外区升高1.543 MPa。外区两项单改效果之和为+1.5389 MPa，同时加厚的实算变化为+1.5429 MPa。在这一组输入下，四处相加估计的误差均小于0.005 MPa。')
rows=[['荷载','部位','峰差中位数','包络差','升高数','降低数','差分绝对值中位数']]
for cat,lab0,n in [('W','单风',3),('E','单震',63),('WE','组合',378)]:
 for k,ttl in place4:
  r=only(pairs4,group=cat,region=k);assert int(r['n'])==n
  rows.append([lab0,ttl,inc(r['combined_median']),inc(r['combined_peak_difference']),r['combined_increase_tenth'],r['combined_decrease_tenth'],num(r['median_abs_interaction'],4)])
tab('factor_both','同时加厚两侧塔壁相对原塔的应力峰值变化','Changes in stress peaks after increasing both wall thicknesses',rows,[14,26,24,21,17,17,28],
 '应力单位为MPa。先在同一时段内求加厚后与原塔的峰值差，再在同一类荷载中取中位数。包络差为该类各自最大值之差。升高和降低只统计幅度超过0.1 MPa的结果。')
fg=only(pairs4,group='WE',region='Fo')
ft=only(read('factor_tradeoff'),category='WE',method='combined',tolerance='0.1')
assert len(subset(read('factor_without_event'),region='Fo'))==14
fig('twowalls','两侧同时加厚时法兰外区峰值改变量及其相加估计偏差','Peak stress changes in the outer flange and deviations from the sum of the two single modifications','v34_pair.png')
at(5,256,'position',['MIXED_EFFECT.md','movement.py','factor_movement.csv','factor_subsets.csv','factor_pair.csv','factor_stage.csv','factor_tensor.csv','factor_arc.csv','factor_summary.csv','factor_without_event.csv','factor_tradeoff.csv','factor_cases.csv','solver_images/alterations/maps_T90.csv'])
assert [int(fg[k])for k in ('combined_increase','combined_decrease','combined_increase_tenth','combined_decrease_tenth','tenth_opposite')]==[288,90,275,28,0]
assert [int(ft[k])for k in ('both_sides_drop','both_sides_drop_plus_outer_up','all_four_lower')]==[378,275,14]
assert all(int(only(pairs4,group=z1,region='Fo')['combined_increase'])==z2 for z1,z2 in [('W11_WE',126),('W25_WE',121),('W50_WE',41)])
paragraph('同时加厚后，378个组合时段的钢塔底节与混凝土顶节的峰值均降低，降幅中位数分别为2.044和0.217 MPa。法兰外区288个时段升高、90个降低。按增减幅度超过0.1 MPa计，275个时段出现两侧塔壁降应力而法兰外区升高，只有14个时段四处应力均降低。按11.4、25、50 m/s三段风分组，外区应力升高的时段数分别为126、121和41。三段风的湍流模型和机组状态不同，分组差异包括风致初始响应、动力相位和运行状态的共同影响。')
paragraph('表@factor_both@中，单震下法兰外区的峰值差中位数为−1.066 MPa，包络差为+4.373 MPa。前者回答同一输入下通常怎样变化，后者比较两套构造在所选输入中出现的最大需求。仅考察中位数会遗漏少数输入对最大值的影响。组合时段相应两项均为正，分别为+0.896和+4.852 MPa。')
rows=[['部位','中位数','95%分位值','最大值','超过0.1 MPa的时段数']]
for k,ttl in place4:
 c0=only(pairs4,group='WE',region=k)
 rows.append([ttl]+[num(c0[f1],4)for f1 in ('median_abs_interaction','p95_abs_interaction','max_abs_interaction')]+[c0['tenth_larger_abs_interaction']])
tab('mixer','组合时段内两项单改相加误差的绝对值','Absolute deviations from adding the two single changes under combined loading',rows,[26,22,26,23,49],
 '应力单位为MPa。各行均为378个时段，分位值按排序后的相邻次序统计量作线性插值。')
paragraph('混合差分的绝对值在法兰外区最为分散。该区误差超过0.1 MPa的38个时段中，相加估计高于实算值的有33个，低于实算值的有5个。若要求预测与实际的改变量绝对值均超过0.1 MPa，则在此次组合下未发生升降方向相反的情形。因而本组较大偏差主要影响变化幅度。')
paragraph('为确定偏差来源，对各构造规定三个取值范围。固定原塔峰值时刻和积分点得到F，在原时刻遍历该区全部积分点得到H，再遍历全时段得到P。以算子Δ表示对四种构造取式（@mixedwall@）的混合差分，有')
eq('splitmixed',r'I=\Delta F+\Delta(H-F)+\Delta(P-H)')
paragraph('第一项为同点同刻的应力改变量偏差，第二项计入控制点位置改变，第三项计入控制时刻改变。由于改变位置和改变时刻的次序会影响分项，另在原积分点先遍历时间，再遍历全区。仅当两种次序下位置项的绝对值都最大时，才将位置改变认定为该时段相加误差的主要来源。两种次序使用的总峰值相同。')
subs4=read('factor_subsets');MOVE=read('factor_movement')
assert len(MOVE)==378 and sum(float(q1['interaction'])<-.1 for q1 in MOVE)==33 and sum(float(q1['interaction'])>.1 for q1 in MOVE)==5
for v0 in MOVE:
 for z1,z2 in [('spatial','timing'),('alternate_space','alternate_time')]:
  assert abs(float(v0['interaction'])-sum(float(v0[k1])for k1 in ('fixed',z1,z2)))<1e-7
rows=[['组合时段分组','总数','超过0.1 MPa','峰值点改变','位置项最大']]
for h1,ttl in [('all','全部'),('without_R05','去除罕遇第5对'),('below_315','外区峰值不高于315 MPa'),('both_rules','后两项同时满足')]:
 z1=only(subs4,selection=h1,threshold='0.1')
 rows.append([ttl]+[z1[vv]for vv in ('n','above','at_least_one_move','space_both')])
tab('mover','相加误差超过对照值的时段中法兰外区的峰值点转移','Location changes in the outer flange for cases with appreciable prediction errors',rows,[49,13,28,28,28],
 '后两列均在第三列的时段中统计，位置项最大要求两种搜索次序一致。315 MPa为原100 mm法兰钢材的屈服输入，按四个构造的外区峰值同时筛选。')
paragraph('表@mover@中，38个时段有37个出现至少一种构造的最大应力点改变，其中33个时段在两种分解次序下均以位置项为主。将0.1 MPa改为0.05、0.20和0.50 MPa，超过相应值的分别为47、29和24个，其中位置项最大者为37、28和24个。去掉长周期谱值偏高的罕遇第5对，再排除外区等效应力峰值超过315 MPa的时段，剩余347个时段中上述现象仍可观察到。这两项分组用于复查结论对所选输入的依赖程度，其他部位的屈服及界面非线性另行判断。')
paragraph('风样与地震记录在组合之间重复使用。按来源事件分组，每次删去同一事件的全部地震输入及相应的组合时段。14次删减后，两侧加厚的法兰外区峰值差中位数在+0.866～+0.900 MPa之间，相加误差绝对值的中位数在0.0124～0.0139 MPa之间。上述范围反映删去单个事件后的变化，对应条件仍是本文所选的三段风。')
case4=only(subs4,selection='both_rules',threshold='0.1')['key_largest'];assert case4=='W11_30_8R03'
ex=only(MOVE,key=case4);pair4=read('factor_pair')
assert len(pair4)==4 and all(x['key']==case4 and float(x['first_PE'])==float(x['second_PE'])==0 for x in pair4)
paragraph('取表@mover@末行中混合差分绝对值最大的时段。11.4 m/s正常湍流风开始30 s后输入八度罕遇第3对地震动。原塔外区在101.225 s达到峰值，控制点方位为289.896°。同一高程112.096 m、半径2.445 m的直径对侧位于109.896°。四种构造在重力平衡末态这两点的等效塑性应变均为零。')
rows=[['构造','原位置','对侧','两点之差','全时段峰值','峰时/s']]
for c1,n1 in [('A90','原塔'),('S90','钢侧加厚'),('B90','混凝土侧加厚'),('T90','两侧加厚')]:
 r=only(pair4,model=c1)
 assert abs(float(r['first_total'])-float(r['second_total'])-float(r['gap']))<1.e-6
 rows.append([n1,num(r['first_total']),num(r['second_total']),inc(r['gap']),num(r['model_peak']),num(r['model_peak_s'])])
tab('point4','两侧塔壁厚度改变时法兰外区直径两端的应力','Stresses at diametrically opposite points in the outer flange for four wall configurations',rows,[31,22,20,22,28,23],
 '应力单位为MPa。原位置和对侧均取101.225 s，两点之差按原位置减对侧计算。全时段峰值与峰时按每个构造独立搜索。')
q4=only(read('factor_stage'),model='B90')
assert abs(float(q4['gap_change'])-sum(float(q4[i1])for i1 in ('prestress','gravity','dynamic')))<1e-6
paragraph('表@point4@中，只加厚混凝土使原位置应力下降1.474 MPa，却使对侧超过原位置1.515 MPa，故全区峰值升高0.041 MPa。原位置与对侧之差由+0.644变为−1.515 MPa。按式（@forced@）分解，张拉、重力和动力项对两点差值改变的贡献分别为−2.215、+0.024和+0.032 MPa。可见此次换位主要源于顶节刚度和几何变化后张拉应力的重新分布。钢侧单改和两侧同改时均由原侧控制。')
paragraph('按各自峰值将两项单改的升幅相加，外区峰值预计增加4.173 MPa，实际增加2.641 MPa。混合差分为−1.532 MPa，其中同点同刻项为−0.016 MPa，位置项为−1.515 MPa，时间项为−0.001 MPa。调换搜索顺序后，位置项变为−1.510 MPa。只改混凝土时，对侧成为新控制点所增加的部分未在两侧同改时保留，这解释了相加结果偏高的原因。')
paragraph('以上四种壁厚构造的风与风震结果均取原网格。八度单震对照已表明，外区体积均值与峰值对网格的敏感程度不同。因而式（@splitmixed@）可用于区分固定点、位置与时刻的影响，按本组输入得到的超差次数与控制点所在方向仅对应所用离散。')

edit(0,2,'钢—混凝土混合塔筒的过渡法兰将上部钢塔的弯矩、轴力传入下部预应力混凝土塔筒。塔顶位移常用于描述整塔振动，但其峰值发生时刻与过渡段受力最不利的时刻可能不同。加厚一侧塔壁也会改变相邻构件的受力。本文以一座158 m高混合塔筒及10 MW参考机组为对象，研究风与地震荷载下整塔和结合部响应的时空关系，以及相邻塔壁尺寸变化引起的应力重分布。')
edit(0,3,'建立含柔性叶片、过渡法兰及36束预应力筋的整机有限元模型。在张拉及重力平衡后提取振型，采用双水平地震动及机组与塔身风荷载计算动力响应。选取11.4 m/s正常湍流风、25 m/s极端湍流风和50 m/s停驻湍流极端风，与六至八度多遇、设防、罕遇地震的63组输入按两种起震时刻组合。以直接输入的模态动力结果校核时程重建，沿塔高比较位移、绝对加速度和截面弯矩，逐时搜索钢塔底节、法兰内外区及混凝土顶节的应力峰值。')
edit(0,4,'在八度三水准的21对记录下，前两阶振型对塔顶位移峰值的有符号投影占比中位数为99.38%，对法兰中面弯矩增量峰值为48.38%。高阶振型在结合部产生的曲率使局部弯矩与塔顶位移错峰。在378个风震组合时段中，若按塔顶位移峰时读取法兰弯矩，低估不超过1%的有24个。改取混凝土顶节两端外圈转角差峰时，378个时段均满足这一要求，四区应力同时满足的却只有319个。遍历所有计算时刻后，仍有26个时段至少需要两个时刻才能满足四区峰值的读数要求。')
edit(0,5,'将钢塔底节下缘壁厚由约39 mm增至40 mm、混凝土顶节中部壁厚由457 mm增至467 mm，保持法兰和张拉输入不变。两处同时加厚后，原网格378个组合时段两侧塔壁的应力峰值均降低，钢侧与混凝土侧降幅中位数分别为2.044和0.217 MPa，法兰外区却有288个时段升高。八度单震下，单独加厚混凝土顶节，原网格与两套细网格的外半壁分区轴向拉应力峰值均降低，主要来自预压场局部应力的改变。法兰外区峰值的升降随两处竞争位置在预压后形成的应力差而变。评价局部加厚的效果，需比较各区独立峰值，并在相同位置和时刻检查应力重分布。')
B[0][6]['text']='混合塔筒，风与地震荷载，模态贡献，钢混结合部，应力重分布'
edit(0,8,'In a hybrid wind turbine tower, the transition flange transmits bending and axial loads from the steel shell to the prestressed concrete tower. The tower top need not reach its largest displacement when the transition is most heavily loaded. Increasing the wall thickness on one side can also alter stresses in adjacent components. This study examines these effects in a 158 m hybrid tower carrying a 10 MW reference turbine.')
edit(0,9,'A finite element model of the turbine includes flexible blades, the transition flange and 36 prestressing tendons. Modes were extracted after prestressing and gravity equilibration. Three wind histories represent normal turbulence at 11.4 m/s, extreme turbulence at 25 m/s and parked extreme wind at 50 m/s. Each was combined with 63 pairs of scaled horizontal ground motions at two earthquake onset times. Reconstructed modal responses were checked against modal analyses with the loads applied directly. Displacement, absolute acceleration and bending moment were examined along the tower height. Peak stresses were located throughout the bottom steel segment, the inner and outer flange regions and the top concrete segment.')
edit(0,10,'For 21 record pairs at the three earthquake levels at intensity VIII, the median signed contribution of the first two modes was 99.38% at peak tower-top displacement and 48.38% at peak incremental flange moment. Higher modes contributed appreciably to local curvature. Sampling at peak tower-top displacement captured the flange moment to within 1% in only 24 of 378 combined loading windows. Sampling at the largest difference in outer-ring rotations across the top concrete segment met this criterion in all windows for the flange moment, but in only 319 for all four stresses. Even an exhaustive search required two instants in 26 windows to capture all four stress peaks within 1%.')
edit(0,11,'Increasing the steel wall at its base from about 39 to 40 mm and the concrete wall at midheight of the top segment from 457 to 467 mm reduced peak stresses on both sides in all 378 combined windows on the original mesh. Median reductions were 2.044 and 0.217 MPa, respectively. The outer flange peak increased in 288 windows. Under 21 intensity VIII motions, thickening the concrete alone lowered peak sector-averaged axial tension on all three meshes. The reduction arose mainly from local changes in prestress. The direction of the outer flange peak change depended on the stress contrast between competing locations. Design comparisons therefore require independent regional maxima followed by stress comparisons at common positions and times.')
B[0][12]['text']='hybrid tower, wind and earthquake loads, modal contribution, steel–concrete transition, stress redistribution'
edit(6,3,'（1）模型对塔顶位移和加速度的精度要求不同。本文整机模型的前两阶为近频水平弯曲，频率为0.149和0.150 Hz，第三、四阶以叶片运动为主。静刚度校准梁模型的自由衰减频率为0.132 Hz。以11.4 m/s风、七度设防第5对单震及二者组合为例，振型数由30增至90时，机组参考点位移峰值变化均小于0.002%。在90阶单震结果中，123.5 m处按0.25 s读取的水平绝对加速度峰值比按0.005 s读取低24.85%。八度21对输入中，塔身位移峰时有19对以第1或第2阶的贡献最大，绝对加速度峰时则有17对以第14、16或19阶的贡献最大。')
edit(6,8,'（5）钢壁、混凝土壁和法兰的改动对相邻部位的影响不同。原方案将内环增至120 mm，并调整筋端位置及厚度对应的屈服参数。十对动力结果的全板等效应力峰值下降6.18%～6.31%，法兰外区上升5.34%～9.19%。保持100 mm板厚、仅将屈服输入由315 MPa调至360 MPa，预压末态等效塑性应变峰值下降37.08%。单独将钢塔底节屈服输入由345增至400 MPa，11.4 m/s风与七度设防第5对组合下钢底等效应力峰值仍为132.161 MPa，其占屈服参数的比值由38.31%降至33.04%。钢板强度的提高增加了弹性范围内的屈服裕度。')
edit(6,12,'（1）阐明塔顶位移与过渡段弯矩峰值错开的振型原因，给出同时保留钢塔底节、法兰内外区及混凝土顶节四处应力峰值所需的取时条件。')
edit(6,13,'将同一时刻各阶位移及弯矩分别投影到合响应方向，并以混凝土顶节上下缘的转角变化考察局部弯曲。在三段单风、八度21组单震和378个风震组合时段内，前两阶在塔顶位移峰时的投影占比逐条高于在过渡段弯矩峰时的相应占比。八度罕遇第2对地震动的弯矩峰时，第3至90阶对弯矩贡献94.63%，对塔顶位移仅贡献7.77%。外壁转角差峰时与弯矩峰时接近，但外壁变形包含靠近法兰处的局部贡献。按全截面面积拟合后，八度单震转角差与分层弯矩积分的时程相对偏差中位数由27.08%降至1.92%。')
edit(6,14,'对各区域达到自身峰值指定比例的时间集合求交，并以离散时程中的局部峰时组合检验最少取时数。在378个风震组合时段中，只有2个时段四区应力同一计算步达峰。允许低估1%时，选取顶节外圈转角差峰时能代表319个时段的四区应力。另有33个时段可取其他单一时刻，其余26个时段至少需要两个时刻。在25 m/s风和八度罕遇第2对组合下，钢塔底节较早达到峰值主要受地震项影响，法兰内区较晚达峰主要受风项影响，两者相隔47.090 s。')
edit(6,15,'在不同构造间，以两构造满足四区相对误差约束的时刻交集为比较范围。两塔四处都接近峰值并不足以保证应力改变量方向正确。原塔与钢底加厚塔在50 m/s停驻风和八度多遇第3对组合下，法兰外区实际峰值降低0.127 MPa，但在全部6个满足1%要求的共同时刻，计算差值均为正。两构造应先各自取峰，再用同点同刻的应力张量说明差异来源。')
edit(6,16,'（2）分离塔壁加厚引起的截面应力变化与局部预压重分布，区分相邻法兰固定点的应力变化和峰值位置改变对改进效果的影响。')
edit(6,17,'在原网格下保持法兰及张拉输入不变，分别调整钢塔底节和混凝土顶节的壁厚。前者使378个风震组合时段的钢底等效应力峰值全部降低，后者使混凝土顶节最大主应力峰值全部降低。外区应力却分别在348和233个时段升高。若将0.1 MPa以内的变化单独列出，两种改动仍分别有310和222个时段的法兰外区峰值升幅超过0.1 MPa。只加厚混凝土时，218个时段同时出现外区体积均值降低与峰值升高，变化幅度均超过0.1 MPa。均值比较时固定原塔外区峰时。')
edit(6,18,'控制点不变时，将合成等效应力的变化分解为平衡与动力分量的幅值变化及偏应力方向变化。原网格八度罕遇第3对单震下，两项幅值均减小，方向变化的贡献为+0.820 MPa，合成等效应力反而增加0.673 MPa。')
edit(6,19,'八度单震下，单独加厚混凝土顶节，三种网格下外半壁分区轴向应力峰值均降低。两种细网格下，原控制分区的名义轴向应力改变量均值约为+0.004 MPa，张拉阶段的局部项均值为−0.107和−0.105 MPa。法兰外区峰值在原网格中有7组升高，加密后两种单元下均为21组降低。设防第7对在62.995 s的两个固定位置，原网格的原塔应力差仅0.479 MPa，两种细网格下分别为48.021和49.301 MPa。原网格交换混凝土和法兰绑定面的主从设置后，顶节加厚引起的两点差值变化只相差0.015 MPa，但原塔两处的应力差增至44.411 MPa，外区峰值由上升转为下降。')
at(6,20,'conclusions',['grid_pairs.csv','grid_summary.csv','factor_summary.csv','factor_movement.csv','common_grid_states.csv','final_match_groups.csv'])
paragraph('两侧同时加厚时，原网格的378个风震时段中钢底和混凝土顶节应力均降低，法兰外区有288个时段升高。将两项单改的峰值变化相加，外区的预测误差绝对值有38个时段超过0.1 MPa，其中33个时段的主要偏差来自控制点变化。可将同点同刻、重新选点和重新选时的贡献分别列出，判别相加估计的适用性。')
edit(6,23,'（3）在保留相同风样、地震动和加载次序时，壁厚改变的效果可以直接配对比较。不同强度及起震时刻复用了相同的波形和风样，出现次数不能解释为现场概率。局部应力还受网格、单元公式、承托范围、张拉力损失和筋端连接简化的影响。取得构造详图后，宜以预压后的应变、筋端合力和接触压力分布核实传力路径，再确定裂缝与界面张开试验的加载方向和量程。')

# Relate the two comparisons to their reference populations.
at(1,len(B[1]),'boundary',['PROTOCOL.md','FLEXURE.md','WALL_MECHANICS.md'])
paragraph('表1-2中的荷载比较与构造比较分别控制不同的变量。前者固定塔筒构造，在相同机组状态下考察风场变化，或固定风样与起震时刻，考察地震输入的差异。后者固定同一组外荷载，分别改变钢塔底节和混凝土顶节的几何尺寸。构造改变后重新计算自重、预应力平衡状态及振型，保留钢混结合部各构件之间的相互影响。')
paragraph('第四章按高度确定加速度和截面内力的控制位置，并比较这些响应与塔顶位移的峰值时刻。第五章在相同位置和时刻分解应力的变化，再搜索各构造全时程内的最大值。前一比较用于解释荷载如何传递，后一比较用于评价改变构造的效果。若峰值点发生转移，还需检验转移前后两个位置在初始平衡阶段的受力差异。')
assert B[2][-1]['text'].startswith('本章明确了')
edit(2,len(B[2])-1,'本章建立了158 m钢混塔筒及上部机组的整机模型。原构造在自重平衡末的预应力筋合力为48.901 MN，竖向支反力与自重平衡。原型复现模型及本文整机模型的首阶频率相对文献模拟值的偏差分别约为0.8%和9.6%。整机模型的前两阶为两个水平方向的近频弯曲，第三、第四阶以叶片运动为主。由静力柔度校准的OpenFAST等效梁模型自由衰减频率为0.132 Hz。该结果与整机有限元模型的0.149 Hz对应不同的刚度和质量表达。')
at(2,len(B[2]),'discrete',['PROTOCOL.md','A90_modal_transfer.csv','NATIVE_PAIR.md'])
paragraph('同一输入下，增加振型数对塔顶位移与局部加速度的影响程度不同。按较大时间间隔输出还可能漏掉短时的加速度峰值。因此，在后续构造比较中统一保留90阶振型，按0.005 s的时间间隔比较响应。各构造分别计算初始平衡场，并将该场与本构造的动力应力增量合成。对采用绑定的界面，用相邻截面内力和构件应力判断传力。对允许分离的界面，另行计算开距和接触压力。')
at(3,len(B[3]),'timewindow',['WIND_MOMENT.md','A90_wind_eq_vectors.csv','PROTOCOL.md'])
paragraph('重现期、设计组合与动力时程分别对应作用出现的可能性、设计内力取值和瞬时受力。按年最大值独立同分布计算，5年和10年一遇的风速在20年内至少被超过一次的概率分别为98.85%和87.84%。两个概率均未计及地震发生时的机组状态及风速条件，不能据以确定同一时刻的风与地震幅值。')
paragraph('后续动力分析保留风荷载与双向地震动的时序，在同一模型上按时间和方向叠加响应增量。为区分组合过程中峰值错开和方向不一致的影响，单风、单震、风震组合采用相同的地震持续时间窗。另以0.98和1.30分别加权水平风效应和地震效应，考察设计系数对弯矩峰值及其时刻的影响。该结果与未经分项的时程响应分别列出。')
assert 'FE21' in B[4][3]['text']
edit(4,3,'以原塔为对象，在预应力和自重平衡后采用线性模态扰动分析，计算步长为0.005 s。单项荷载筛选及早期配对算例保留30阶模态。为分解弯矩的振型贡献和比较塔壁构造，统一采用90阶结果。两组结果的位移、加速度及输出间隔差异见第2.5节。单风部分沿用已经核对基态、荷载时程和监测点的两档风速响应，另由同一模型的风震与单震响应恢复11.4 m/s风的长时程。第五章法兰改型对照沿用相同荷载下的10对动力算例。不同选波方法所得地震记录分别统计。')
assert B[5][-3]['text'].startswith('（5）')
edit(5,len(B[5])-3,'（5）固定法兰及预应力输入，将钢塔底节下缘增至40 mm、混凝土顶节中部增至467 mm。原网格的378个风震时段内，两侧同时加厚使钢底及混顶峰值均降低，法兰外区却有288个时段升高。原塔与钢底加厚塔即使能选出满足各处峰值误差不超过1%的同一帧，仍有4个时段会把外区应力峰值的升降方向判反。')
at(5,len(B[5])-2,'laststress',['grid_summary.csv','order_summary.csv','order_readings.csv'])
paragraph('八度21组单震下，只加厚混凝土顶节，两种细网格的外半壁分区轴向拉应力峰值均降低。保持原塔控制分区和时刻，局部轴向应力降幅约有78%来自张拉阶段。法兰外区两处应力接近时，加厚后可能由对侧控制。八度设防第7对中，交换绑定面的主从关系使原塔两处应力差由0.479增至44.411 MPa，顶节加厚后外区峰值变化由+0.549变为−1.180 MPa。')
edit(6,7,'在90阶原塔模型的378个风震时段内，塔顶位移达峰时，法兰弯矩在24个时段内达到自身峰值的99%，钢塔底节、法兰内外区及混凝土顶节的应力在18个时段内同时达到这一比例。按混凝土顶节外圈转角差的峰值时刻读取，分别增至378和319个时段。25 m/s极端湍流风与七度设防第7对地震动共同作用时，法兰中面水平合弯矩同步峰值为132.425 MN·m，比同窗两项峰值之和小60.907 MN·m。峰值不同步和方向不一致分别贡献55.365和5.541 MN·m。按水平风效应乘0.98、水平地震效应乘1.30对照，加权峰值为156.048 MN·m。')
edit(6,9,'在保持过渡法兰不变的四种塔壁构造中，钢塔底节和混凝土顶节同时加厚后，组合时段的钢底等效应力和混顶主拉应力峰值降幅中位数分别为2.044和0.217 MPa，法兰外区等效应力峰值变化中位数为+0.896 MPa。单独加厚混凝土时，八度21组地震输入下的顶节主拉应力均降低。原网格的法兰外区有7组升高，采用两种细网格后均为21组降低。原网格上个别位置的升幅不能直接作为构造选型的依据。')
# Preserve the title, numbered headings and identifiers of the previous edition.
def refno(t):return int(re.match(r'\[(\d+)\]',t)[1])
for i,chapter in enumerate(B):
 prior=''
 for b in chapter:
  if b['kind']in('figure','caption'):prior=b['text'].split('　')[0][1:]
  if b['kind']in('figure','table'):b['original_tag']=prior
for (ch,ix),rows in sorted(extra.items(),reverse=True):
 B[ch][ix:ix]=rows
assert marks(B)==marks(orig)
counter=update(B)
assert len(B)==7

pat=re.compile(r'\[(\d+(?:[,\-–]\d+)*)\]')
def ids(statement):
 out=[]
 for part in statement.split(','):
  dig=list(map(int,re.split('[-–]',part)))
  assert dig[-1]>=dig[0] and 1<=dig[0]<=133 and dig[-1]<=133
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
assert len(index)==len(papers)==133,(len(index),set(papers)-set(index))
for old,v in papers.items():v['text']=re.sub(r'^\[\d+\]',f'[{index[old]}]',v['text'])
B[6][:]=[v for v in B[6] if v['kind']!='reference']+[papers[n]for n in index]
save(src/'evidence'/'renumbered_references.csv',[{'previous':(str(old)if old<=127 else ''),'v34':new,'id':papers[old]['id'],'reference':papers[old]['text']}for old,new in index.items()])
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


# Give every new table its own dimensional choices. Check the old and new blocks separately.
assert len([r for r in allb if r['kind']=='caption'])==len([r for r in allb if r['kind']=='table'])
for r in allb:
 if 'rows'in r:assert all(len(w)==len(r['rows'][0])for w in r['rows']),r['id']
 if r['kind']=='figure':assert (src/r['figure_asset']).is_file()
 if r.get('equation_label'):assert r.get('equation_latex')
counts={k:sum(r['kind']==k for r in allb)for k in ['figure','table','h1','h2','h3','reference','text']}
counts['equations']=sum(bool(r.get('equation_label'))for r in allb)
counts['vectors']=sum((src/'vector'/(P(v['figure_asset']).stem+'.svg')).exists()for v in allb if v['kind']=='figure')
assert counts['reference']==133 and counts['h2']==34 and counts['h3']==86
assert all(counts[k]>n for k,n in [('figure',61),('table',77),('equations',107)])
write(src/'manuscript.json',m)
write(src/'evidence'/'layout_counts.json',counts)
save(src/'evidence'/'source_listing.csv',list(pathdb.values()))
order=[]
for i,ch in enumerate(B):
 for r in ch:
  if r['id']in tied:
   t=tied[r['id']]
   order.append(dict(chapter=i,id=r['id'],kind=r['kind'],group=t,source_list='|'.join(reason[t])))
save(src/'evidence'/'derived_blocks.csv',order)
def clean(s):return s.replace('|','\\|').replace('\n','<br>')
def parts():
 for i,ch in enumerate(B):
  for r in ch:
   k=r['kind'];t=r['text'].strip()
   if k in ('title','h1','h2','h3'):yield '#'*{'title':1,'h1':2,'h2':3,'h3':4}[k]+' '+t
   elif k=='figure':yield '!['+t+']('+r['figure_asset']+')\n\n'+t+'  \nFig. '+t.split('　')[0][1:]+' '+r['en']
   elif k=='caption':yield t+'  \nTable '+t.split('　')[0][1:]+' '+r['en']
   elif k=='table':
    z=['| '+' | '.join(clean(x)for x in row)+' |'for row in r['rows']]
    z.insert(1,'|'+':---|'*len(r['rows'][0]));yield '\n'.join(z)
   elif r.get('equation_label'):yield '$$\n'+r['equation_latex']+r'\tag{'+r['equation_label']+'}\n$$'
   elif k=='keywords':yield ('关键词　' if all(ord(u)<128 for u in t[:2])==False else 'Keywords　')+t
   elif t:yield t
(src/'manuscript.md').write_text('\n\n'.join(parts())+'\n',encoding='utf-8')
print(m['online_revision'],counts,len(order),'new blocks, headings and internal references checked')
