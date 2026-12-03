from pathlib import Path
import json,shutil,re,subprocess
old=Path('outputs/学位论文修订V20');out=Path('outputs/学位论文修订V21');out.mkdir(exist_ok=True)
shutil.copytree(old/'figures',out/'figures',dirs_exist_ok=True)
names=['manuscript-v8-bem.json','owner-published-draft.json']
for n in names:
 assert json.loads((old/n).read_bytes())==json.loads(subprocess.check_output(['git','-C','work/r57repo','show','898c706:public/thesis-studio/editor-data/'+n]))
d,e=[json.loads((old/n).read_bytes()) for n in names]
rep={
'b0147':'本文研究的混合塔架高158 m，名义轮毂高度约160 m。下部混凝土塔段与上部钢塔段分段制造和装配，结构设计需同时满足运输尺寸、截面承载力和固有频率约束。Kenna[5]讨论了混合塔架的整体响应与局部受力，Huang等[65]研究了几何尺寸受限时的塔架优化。本文固定塔架外形，考察筋束配置对塔顶动力响应和水平接缝受压范围的影响。',
'b0155':'RNA等效模型在同一参考点下比较总质量、质心和惯量张量。Abaqus采用集中质量和转动惯量定义[69,70]，OpenFAST的相应参数从线性化空间质量矩阵中提取。',
'b0157':'Sayed等[123]比较了不同气动模型下柔性风轮的响应，Berroth等[124]研究了整机多体模型中的变桨系统载荷，Guma等[125]分析了湍流入流下的气动弹性响应。这些研究分别涉及气动力分辨率、轮毂连接和叶片变形对整机载荷的影响。',
'b0159':'本文按AeroDyn文档[121]定义气动输入与输出变量，按Simpack风机模块文档[109]定义柔性叶片的结构自由度。不同气动力离散方法对叶片响应的影响见文献[123,125]。',
'b0162':'Wang等[20]采用多体动力学与非线性有限元联合计算风轮、机舱和混塔响应。Xu等[100]研究了叶片与塔架子系统之间的力交换和迭代耦合。本文用OpenFAST—ROSCO计算正常湍流与极端湍流工况下的整机响应，并将预先计算的载荷时程施加于塔架。第四至第六章比较同一组输入下各预应力配置的响应。Simpack柔性叶片与局部装配算例的计算范围见第三章。',
'b0308':'本节给出时间增量设置。现有算例未在其余参数相同的条件下取得两套完整时程，时间离散误差尚未量化。',
'b0470':'本模型将塔底固结。土地基与基础的柔度可改变塔架固有频率[68]。因此，前述1P与一阶频率的间距仅适用于固定基础模型；实际场址的频率间距还取决于地基动力刚度。',
'b0473':'表3-10中，Abaqus和OpenFAST的RNA质量分别为676 723.996 kg和676 753.238 kg，差约0.00432%。将两者转换至同一塔顶参考点和右手坐标系后，质心间距为0.535907 m，质心惯量的相对差约为3.488%。质量差、一阶质量矩差与惯量差应分别计入两种表示的比较。',
'b0622':'3.8.2 塔顶运动与六分量载荷的参考点变换',
'b0629':'三组平均风速分别与两类湍流条件组合，每组采用六个随机种子，共36个随机风算例。按塔顶运动、塔底截面内力及疲劳等效载荷分别识别代表工况。各指标的控制工况可不同，选取结果限于这六个随机实现。',
'deg-evidence-3':'表4-2以两项最大需求的相对间距描述工况排序。即使不同指标由同一地震记录控制，其峰值仍可能出现在不同时刻。',
'deg26-6':'表4-1汇总设计配置下30阶模型的23项计算，包括2项完整纯风、7项纯震和14项风震联合工况。两项20 s纯风试算另行统计。位移与筋束应力增量包络由1ETM_EQ05控制，绝对加速度包络由1ETM_EQ04控制。低预压与设计配置的位移包络分别为2.0639 m和1.9180 m，绝对加速度包络分别为1.0272 m/s²和1.0448 m/s²，拉应力增量包络分别为54.389 MPa和50.315 MPa。',
'deg26-14':'在1%模态阻尼和30 s起震条件下，分别更新钢绞线截面积及质量、张力几何刚度，计算各项响应包络。两个中间算例用于分离这两组参数的影响。',
'deg26-23':'低预压详细整塔的纯风对照覆盖起始4.96 s。设计预压整塔选取NTM_EQ01核对输入，另选1ETM_EQ04和1ETM_EQ05分别核对降阶模型的加速度及位移控制工况。比较量为重力平衡后36束预应力筋的轴力、塔顶水平位移与绝对加速度、筋束应力增量及30道接缝的接触面积与最大开口。本节报告的接缝时程取自低预压算例。',
'b0793':'本章分别讨论固定模态基下的风震响应、低预压整塔的接缝接触历程，以及给定截面内力时局部试件的计算误差。',
'b0795':'在1%模态阻尼、30 s起震条件下，设计配置30阶模型的14个联合工况中，1ETM_EQ05给出最大塔顶水平位移1.9180 m和最大筋束拉应力增量50.315 MPa，1ETM_EQ04给出最大塔顶水平绝对加速度1.0448 m/s²。在36个束位、目标有效预压力39.7536 MN和本文损失假设下，每束六至十股的五种候选配置中，满足张拉应力上限且用钢量最少的是八股方案。',
}
rep['b0310']=next(b['text'] for c in d['chapters'] for b in c['blocks'] if b['id']=='b0310').split('这些结果')[0]+'另以何泽瑜[1]图4-8中0～0.50 m的推覆曲线标定等效侧向刚度，塔顶集中平动质量的模态对照模型和独立分节梁分别预测一阶频率0.13653 Hz和0.13571 Hz，相对文献表3-4所列0.1361 Hz的偏差为+0.32%和−0.29%。两组计算均未用频率标定刚度。实际RNA空间质量分布下的低预压R57原生频率为0.15404 Hz。'
rep.update({
'b0374':'按组合截面的材料模量与截面惯性矩[35]计算前后向和侧向弯曲刚度，分别作为TwFAStif和TwSSStif的输入。连续截面计算未显式计入离散接缝柔度，故用频率和振型评价其对塔架整体刚度的近似程度。对TMassDen沿高积分后，与Abaqus塔架各部件的质量之和比较。',
'b0499':'表3-15　嘉鱼场址轮毂高度风速换算结果及参考风速取值依据',
'b0538':'按ASTM E1049[127]进行雨流计数，并以相同的等效循环次数比较疲劳等效载荷[125]。Huang等[65]在钢塔段疲劳约束中采用S–N关系与Miner累积损伤准则。本文从整机载荷时程提取57 286条循环记录，计算72个疲劳等效载荷，并按风速、湍流类型和六个随机种子分组比较。',
'b0550':'叶片气动输入包含40个展向站点。初始结构算例将弦长、气动扭角及翼型编号映射至51个结构站点；后续柔性体采用103个节点、102个单元。两套结构离散对应不同的载荷作用点。连续几何量在相邻站点间按下式线性插值：',
'b0568':'对51个HAWC2结构站点的单位长度质量作梯形积分，所得单叶片质量为41 722.411 kg；由OpenFAST ElastoDyn叶片属性表积分得41 738.744 kg，差16.333 kg（约0.039%）。叶片沿展向的质心、剪切中心和弹性中心取自Blade_st.dat。该项比较检验叶片质量积分，RNA惯量另在装配模型上核对。',
'b0814':next(b['text'] for c in d['chapters'] for b in c['blocks'] if b['id']=='b0814').replace("FAST User's Guide[R]","FAST User’s Guide – Updated August 2005[R]"),
})
changes=[]
for c in d['chapters']:
 for b in c['blocks']:
  i=b['id'];v=e['patches'].get(i,{}).get('value',b.get('text',''))
  if not isinstance(v,str):continue
  s=rep.get(i,v)
  if not b.get('equation_latex') and not s.startswith('['):
   for a,z in [('同步响应的评价口径','同步响应的评价指标与时间窗'),('局部试件的误差与证据层级','局部试件的误差及适用范围'),('空间动力身份','空间惯性参数'),('真实tower-top/yaw-bearing参考点','塔顶偏航轴承参考点'),('统一真实tower-top','统一塔顶参考点'),('真实线性化','线性化'),('需要特别说明，',''),('最值得关注的是','其中'),('冻结的名单','预先选定的工况集合'),('冻结名单后','固定所选工况后'),('土地基与基础','地基与基础')]:s=s.replace(a,z)
  if i=='deg26-26':s=s.replace('Tan等[86]以压弯扭接缝试件的受压区分析截面传力。','Tan等[86]通过四个水平接缝试件研究扭转载荷下的接缝破坏。')
  if i=='b0139':s=s.replace('采用同一组塔架模态','采用相同的30阶塔架模态基').replace('增加1.72%。','增加1.72%。上述包络为模态降阶计算结果。')
  if i=='b0142':s=s.replace('in a common modal basis','using a common basis of 30 modes')
  if s!=v:
   changes.append([c['id'],i,v,s]);b['text']=s
   if i in e['patches']:e['patches'][i]['value']=s
  if i in ('rev2_text_02','rev2_text_05','b0221','b0499','b0611') and b['kind']=='text':
   b['kind']='caption';changes.append([c['id'],i,'普通段落','表题'])
  if b['kind']=='table' and c['id'] in ['04','05','06']:
   h=b['rows'][0];new=[re.sub(r'(?<=[\u4e00-\u9fff]) (m/s²|MPa|m|%)$',lambda m:' / '+{'m/s²':'(m·s⁻²)'}.get(m[1],m[1]),a) for a in h]
   if new!=h:changes.append([c['id'],i,h,new]);b['rows'][0]=new
d['online_revision']['version']='V21'
for n,obj in zip(names,(d,e)):(out/n).write_text(json.dumps(obj,ensure_ascii=False,indent=2),'utf8')
Path('work/v21/changes.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2),'utf8');print(len(changes))
