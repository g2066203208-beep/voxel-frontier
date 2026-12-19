import fs from 'node:fs/promises'
import path from 'node:path'
import {pathToFileURL} from 'node:url'
import {createHash} from 'node:crypto'
import {createRequire} from 'node:module'
import {pathToFileURL as moduleUrl} from 'node:url'
const runtime=createRequire(import.meta.url).resolve('@oai/artifact-tool',{paths:[process.env.RUNTIME_NODE_MODULES||process.cwd()]})
const {PresentationFile,FileBlob}=await import(moduleUrl(runtime).href)
const base=path.join(process.env.PPT_SKILL,'container_tools')
const {finalizePresentation,makeSpeakerNotesParagraphs}=await import(pathToFileURL(path.join(base,'artifact_tool_utils.mjs')).href)
const src=path.resolve(process.argv[2]||'../docs/publish/Advisor.pptx')
const p=await PresentationFile.importPptx(await FileBlob.load(src))
const fontPolicy={basis:'reference',families:['Microsoft YaHei'],referencePath:src,referenceSha256:createHash('sha256').update(await fs.readFile(src)).digest('hex')}
const reference=(await p.inspect({select:'$.slides[*]',include:['id','notes.text','elements.text','elements.id','elements.kind']})).records
const data=[
['风与地震荷载作用下\n钢—混凝土混合式风力机塔筒\n动力响应及结构性能研究','专业硕士学位论文汇报','10 MW 参考机组与 158 m 混合塔筒\n\n研究稿   V31-R52-07','v11-mesh','整机模型及混凝土塔段配筋','从整塔的位移、加速度和弯矩变化入手，讨论钢混结合部的局部受力。','论文图2-4，模型图 v11-mesh'],
['塔底弯矩减小时，钢混结合部也会减载吗？','从整塔响应追踪到法兰受力','比较单风、单震和风震组合下不同高度的截面弯矩，确定过渡段的受力变化。\n\n针对法兰应力集中区加厚内环，再用三类荷载复核峰值、位置和材料强度余量。','route','研究方法与验证步骤','每个构造分别建立预压与重力平衡态。对照时保持相同外部荷载。','论文第1章技术路线图，第4、5章'],
['混合塔筒的配筋与预压模型','混凝土塔高 112 m，钢塔高 46 m','配筋方案采用双层直径 16 mm 的环筋和直径 6 mm 的径向拉筋。\n\n每束 8 股钢绞线，共 36 束。降阶模型 BF8 的目标有效预压力为 39.754 MN。原构造 R4 在重力平衡后的筋力为 48.901 MN。','r57-prestress-anchorage-detail','过渡段法兰与预应力筋连接构造','塔底固定，混凝土塔共31段，钢塔共4段。BF8更新低预压模态子空间。R4采用弹性混凝土和30道绑定接缝。两模型的初始状态不同。','论文图2-3、第2.4节、模型对照表，r57-prestress-anchorage-detail'],
['低预压模型的前两阶以塔筒弯曲为主','R57 前四阶频率（Hz）\n0.1540、0.1546、0.5269、0.5723','第三、四阶以叶片运动为主。R57 详细\n模型首频较文献模拟值高 13.18%。\n\n按文献原型单独复现时，首频为\n0.1372 Hz，较文献模拟值 0.1361 Hz\n高 0.79%。','6/R57_observations','R57 的 35 个塔环与 155 个转子和机舱节点','R57首频比文献模拟值高13.18%。文献对照只支持原型的一阶水平弯曲频率比较，不能据此声称四阶实测验证。','论文图2-12、表2-8至表2-10，何泽瑜学位论文表3-4、表4-1，modes/modal_evidence.json'],
['原构造的动力分析采用独立的平衡态与振型','R4 前四阶频率（Hz）\n0.1492、0.1497、0.5257、0.5745','混凝土塔段之间采用绑定约束，预压和重力平衡后提取 30 阶模态。\n\n代表工况采用这组模态计算动力扰动，无法追踪接缝开闭和材料塑性累积。','6/R4_modes','Abaqus 原生振型图，各阶分别放大','图中纵轴为Y。R57和R4的预压、连接条件有别，二者的频率差不能单独归因于预压。','论文图2-13，K05.odb 的 MODAL_30 第1至4帧，modes/viewer.py'],
['高风速样本的位移较小，加速度较大','11.4 与 22 m/s 的单风时程对照','前 110 s 内，参考点位移峰值从 1.9757 m 降至 1.5343 m。绝对加速度峰值从 0.6883 m/s² 升至 0.8906 m/s²。\n\n两次计算的荷载映射也有差异。','5/wind_native','原构造两条单风记录的动力响应','另以9.344、11.4、19.202 m/s三档、两种湍流和六个种子共36组OpenFAST数据筛选。11.4 m/s塔底合弯矩峰值组均值最高，单次最大在9.344 m/s极端湍流组。','论文第3.6节、第4.3.3节，W100与H22'],
['20 年内超越返回水平的概率与组合权重','5 年一遇风速的超越概率为 98.85%\n10 年一遇风速的超越概率为 87.84%','假设各年独立，按重现期计算 20 年内至少超越一次的概率。\n\n将 6 档风速与 3 个互斥地震强度区间配对，权重用于抽样。组合时保留两种输入的幅值和相位。','b0354','ERA5 百米高度逐时风速年最大值的重现期分析','T年返回水平在20年内至少超越一次的概率为1−(1−1/T)²⁰。5年和10年返回值为15.77和16.39 m/s。9至12 m/s、设防至罕遇以下的条件权重为0.4772%，20年发生概率为0.1906%。设计组合系数另依规范取值。','论文图3-8、表3-24，loads/joint_weights.csv，IEC 61400-1 第11.6节'],
['设防烈度与地震水准分别影响组合响应','7 度罕遇地震下的组合加速度\n超过同烈度多遇时的两倍','固定设防地震水准，6、7、8 度的组合位移分别为 1.8267、1.8565 和 2.0483 m。\n\n仅匹配首阶谱值。特征周期处只达到目标的 36% 至 41%，不能据此验收场址。',[['7 度水准','位移 / m','绝对加速度 / (m/s²)'],['多遇','1.8267','0.9325'],['设防','1.8565','1.1527'],['罕遇','2.1349','2.1997']],'EQ07 与 11.4 m/s 极端湍流组合的水平峰值','假设Ⅱ类场地、第一组、7度0.10g，结构阻尼1%。BF8起震时刻30 s。7度多遇由原有带符号分量合成。','论文第4.6.5节，loads/I7_levels.csv、I7_peak_vectors.csv'],
['位移和加速度由不同地震记录控制','仅按位移峰值筛选组合\n会低估加速度包络 9.19%','BF8 基准组含 2 项单风、7 项单震和 14 项组合。极端湍流与 EQ05 组合时位移最大，与 EQ04 组合时加速度最大。\n\n每组均与起止时刻相同的单风比较。',[['控制指标','单风','组合','增幅'],['位移 / m','1.8267','1.9180','5.00%'],['加速度 / (m/s²)','0.9325','1.0448','12.05%']],'11.4 m/s 极端湍流，30 s 起震，结构阻尼 1%','EQ05窗口30.000至114.995 s，EQ04窗口30.000至109.995 s。纯震位移和加速度则分别由EQ07和EQ05控制。K2、K4是研究谱倍率。','论文第4章基准工况表与同窗响应对比'],
['组合工况下，位移与加速度的峰值变化方向相反','IR120 在三类荷载下的响应\n位移与加速度取自 160 m 参考点','组合位移在 60.560 s 达峰，风与震的位移矢量部分抵消。加速度在 58.740 s 达峰，两项贡献相互增强。\n\n相较于同窗单风，组合位移降低 1.25%，绝对加速度提高 16.93%。',[['响应峰值','单风','单震','组合'],['位移 / m','1.9757','0.1183','1.9510'],['加速度 / (m/s²)','0.6812','0.3964','0.7965'],['塔底弯矩 / (MN·m)','301.371','30.345','294.468']],'正常湍流与 EQ04，三次独立计算各取 16 000 个采样点','IR120的内环厚120 mm。单风和组合取30至109.995 s，纯震取0至79.995 s，间隔0.005 s。本页为各16000点的历史输出，下一页为80个整秒场的截面与沿高比较。水平合量在160 m参考点提取。两个峰时向量夹角余弦分别为−0.742和0.709。','论文表4-14，global/data/table_4_14.csv'],
['近塔底混凝土截面弯矩降低，过渡段附近弯矩增大','风时程 57 s 时，两个截面的弯矩\n变化方向相反','同帧比较组合与单风，0.455 m 处弯矩\n降低 9.90%，109.55 m 处增加 5.39%。\n两项弯矩在下部部分抵消，在上部叠加。\n\n图中比较各截面峰值。近塔底截面在\n60 s 达峰，峰值降幅为 1.91%。','6/ir120_height','图 4-16  由 80 个整秒场提取的位移、截面弯矩与应力包络','单风和组合取风时程57 s，同相位纯震取EQ04第27 s。IR120在0.455 m与109.55 m处的风震弯矩矢量夹角余弦分别为−0.846和0.891。两处弯矩合量分别由186.12降至167.70 MN·m、由80.36升至84.69 MN·m。上部两峰均在57 s，近塔底两峰均在60 s，由294.49降至288.87 MN·m。60 s时上部同帧弯矩也降低5.31%，方向变化与时刻有关。截面只计混凝土实体轴向应力扰动，未计钢筋与预应力束。','论文第4.6.7节、图4-16，selected_phases.csv、cut_check.csv、global/data/profile_peaks.csv'],
['内环加厚改变了法兰的应力分布','钢塔向混凝土塔传力时\n环板承受局部弯曲','将内环厚度从 100 增至 120 mm 后，组合峰值位置由半径约 2.12 m 处移至约 1.73 m 处。\n\n全法兰峰值降低，外缘峰值却升高了 5.67%。','5/flange_viewer_pair','原构造与加厚方案的单风、组合等效应力云图','分别把平衡应力与同一积分点动力扰动张量相加，再计算等效应力。云图用于定位，数值以积分点为准。','论文图5-9法兰重建应力，flange_viewer_pair.png，audit/paired_flange.csv'],
['三类荷载下的法兰峰值均下降约 7%','比较 303 对保存帧，加厚后\n全法兰最大应力均较低','每一构造分别取同一时间窗内的应力峰值。单震下原构造在 28 s 达峰，加厚后在 43 s 达峰。\n\n三类荷载中，组合工况的峰值最高。',[['荷载','100 mm','120 mm','降幅'],['单风','342.044','318.613','6.85%'],['单震','318.469','293.891','7.72%'],['组合','343.466','320.318','6.74%']],'法兰积分点总等效应力峰值，单位为 MPa','单风和组合各111帧，0至110 s。单震81帧，0至79.995 s。峰值比较不要求同一时刻或同一积分点。','论文第5章原改对照，audit/paired_flange.csv'],
['计入板厚对屈服强度的影响后，改善幅度有限','法兰增重 1.224 t\n组合峰值应力比仅降低 0.417%','按 315 和 295 MPa 分别计算应力比。\n三类荷载共 303 对保存帧，292 对降低，\n11 对微升，增幅均低于 0.07%。\n\n单风 6 对、组合 5 对微升，纯震均降低。\n两组各有 3 对微升帧出现在 17 至 19 s，\n此时地震尚未开始，风载前史相同。','5/flange_time','全法兰等效应力与相应板厚的名义屈服强度','每帧取全法兰最大等效应力，分别除以两种Q355毛坯的名义屈服强度。303对帧的绝对应力全部降低。归一化后，单风17、18、19、59、61、62 s和组合17、18、19、61、62 s微升，最大相对增幅分别为0.067%和0.066%。30 s起震，前3对共享风载前史，不能当作独立地震效应。组合峰值应力比从1.0904降至1.0858，57 s时锚固带对应4992号单元第8积分点的应力比却由1.0838略升至1.0858。IR120单风与组合各104帧超过295 MPa，纯震81帧均未超过。超限帧数不能折算为连续超限时间或动力屈服。','论文第5.4.5节、表5-13，GB/T 1591—2018表7，flange_frame_check.csv、regions_57s.csv、audit/paired_flange.csv'],
['整体动力响应与结合部承载需求应分别判断','本组时程中，塔底弯矩下降\n钢混结合部未同步减载','内环加厚降低了三类荷载的峰值，但外缘应力升高，组合应力比仍大于 1。\n\n局部模型在预压时已出现拉伸损伤。混凝土开裂、接缝滑移和法兰屈服仍需区分，现有结果无法判定动力破坏。','5/joint_viewer','局部准静力模型的预压与选帧拉伸损伤','局部初始损伤对端面约束、网格敏感。预压不收敛不构成震害证据。结论限于给定输入和边界。','论文第5章、第6章，J03与J05，joint_viewer.png']
]

const slots=p.slides.items.slice(), owners=[]
for(const i of [1,3,4,6])slots.push(p.slides.addCopy(slots[i].copy()))
const updated=(await p.inspect({select:'$.slides[*]',include:['id','elements.id','elements.kind']})).records
const box=(left,top,width,height)=>({left,top,width,height})
for(const [i,[title,sub,body,fig,caption,cue,ref]] of data.entries()){
 const s=slots[i], [a,b,c,d]=s.shapes.items, im=s.images.items[0]
 const cover=i===0, isTable=Array.isArray(fig)
 for(const [obj,role,text,size,position] of [
 [a,'Title',title,cover?'29pt':title.length>23?'29pt':'32pt',cover?box(57,103,649,225):box(55,29,1190,98)],
 [b,'Subtitle',sub,cover?'22pt':'20pt',cover?box(57,338,590,75):box(56,150,487,137)],
 [c,'Body',body,'17pt',cover?box(57,416,570,168):box(56,293,487,310)],
 [d,'Caption',caption,'14pt',cover?box(725,599,472,76):box(556,606,676,75)]]){
 obj.name=role;obj.position=position;obj.text=text;obj.text.style={fontSize:size,bold:obj===a||obj===b,color:obj===b?'#006F70':obj===d?'#405D6A':'#172C3A',typeface:'Microsoft YaHei',verticalAlignment:'middle',alignment:obj===d?'center':'left',wrap:'square'}
 }
 if(isTable){
  const id=updated[i].elements.find(x=>x.kind==='image').id
  p.delete(id)
  owners.push(i+1)
  const rows=fig.length,columns=fig[0].length
  const widths=columns===3?[160,157,324]:i===9?[233,135,135,138]:i===8?[220,135,135,151]:[120,184,184,153]
  const table=s.tables.add({rows,columns,...box(565,365-rows*36,641,rows*72),columnWidths:widths,values:fig})
  table.styleOptions={headerRow:true,bandedRows:false}
  table.borders.assign({style:'solid',fill:'#C9D7DD',width:1})
  for(let r=0;r<rows;r++) {
   table.rows[r].height=72
   for(let j=0;j<columns;j++){
    const cell=table.getCell(r,j);cell.fill=r?'#FFFFFF':'#E6F2F2'
    cell.text.style={fontSize:'15pt',typeface:'Microsoft YaHei',bold:r===0,color:r?'#172C3A':'#005D60',alignment:j?'right':'left',verticalAlignment:'middle'}
   }
  }
 }else{
  const file=path.basename(fig)+'.png'
  const blob=await fs.readFile(path.join(process.argv[3]||"assets",path.basename(file))),w=blob.readUInt32BE(16),h=blob.readUInt32BE(20),k=Math.min((cover?500:670)/w,(cover?480:473)/h)
  im.replace({blob,contentType:'image/png',alt:caption})
  im.frame=box((cover?963:894)-w*k/2,(cover?346:365)-h*k/2,w*k,h*k);im.fit='contain'
 }
 s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[cue],sources:[ref]})
}
const tmp=path.resolve('_stage7');await fs.mkdir(tmp,{recursive:true})
await fs.mkdir('final',{recursive:true})
const candidatePath=path.join(tmp,'draft.pptx'),finalPath=path.resolve('final/Advisor.pptx')
await (await PresentationFile.exportPptx(p)).save(candidatePath)
await finalizePresentation({workspaceDir:process.cwd(),candidatePath,finalPath,pythonExecutable:process.env.PPT_PYTHON,integrityValidatorPath:path.join(base,'inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(base,'inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry',...owners.flatMap(n=>['--require-native-table-slide',String(n)])],requiredNativeTableOwnerSlides:owners,requiredNativeChartOwnerSlides:[],fontPolicy,verifyArtifactToolImport:true,receiptPath:path.join(tmp,'qa_final.json')})


