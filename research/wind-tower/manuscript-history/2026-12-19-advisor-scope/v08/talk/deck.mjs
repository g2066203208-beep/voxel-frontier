import fs from 'node:fs/promises'
import path from 'node:path'
import {pathToFileURL as moduleUrl} from 'node:url'
import {createHash} from 'node:crypto'
import {createRequire} from 'node:module'
const runtime=createRequire(import.meta.url).resolve('@oai/artifact-tool',{paths:[process.env.RUNTIME_NODE_MODULES||process.cwd()]})
const {PresentationFile,FileBlob}=await import(moduleUrl(runtime).href)
const base=path.join(process.env.PPT_SKILL,'container_tools')
const {finalizePresentation,makeSpeakerNotesParagraphs}=await import(moduleUrl(path.join(base,'artifact_tool_utils.mjs')).href)
const src=path.resolve(process.argv[2])
const p=await PresentationFile.importPptx(await FileBlob.load(src))
const fontPolicy={basis:'reference',families:['Microsoft YaHei'],referencePath:src,referenceSha256:createHash('sha256').update(await fs.readFile(src)).digest('hex')}
if(fontPolicy.referenceSha256!=='47e3a918b02862cf7bb2112959cbd0a4f46b917032b8a0df7c1fbbdff057894c')throw Error('Expected the archived R52-07 presentation')
const ref=(await p.inspect({select:'$.slides[*]',include:['id','layout','notes.text','elements.text','elements.id','elements.name','elements.kind','elements.position']})).records
if(ref.length!==15)throw Error('Unexpected template')
const changes={
 1:{Body:'10 MW 参考机组与 158 m 混合塔筒\n\n研究稿   V31-R52-08'},
 5:{Title:'仅凭塔身振型可能误判叶片模态',Body:'比较 R57 第三阶和 R4 第一阶，塔身\n模态保证准则（MAC）为 0.91694，\n转子与机舱的 MAC 仅为 0.01059。\n\n前四阶按同阶配对时，两组测点的\n最低 MAC 分别为 0.99819 和 0.99356。'},
 8:{Body:'固定设防地震水准，6、7、8 度的组合\n位移分别为 1.8267、1.8565 和 2.0483 m。\n\n另对 8 度设防筛选记录。若 1 s 处均谱\n不超过目标的 120%，6 s 处均谱最高达\n目标的 71.99%，低于筛选下限 80%。'},
 10:{Body:'单风与单震的加速度峰值之和为\n1.0775 m/s²。同一时刻的模长之和\n最大为 0.8688 m/s²，按向量合成后\n峰值为 0.7965 m/s²。\n\n与同窗单风相比，组合位移降低 1.25%，\n绝对加速度提高 16.93%。'},
 11:{Title:'上部 14 个混凝土截面的组合弯矩峰值均高于单风',Subtitle:'单风与组合每次同步删去一帧\n80 次比较均得到相同结论',Body:'删去 57 s 后，109.55 m 截面的增幅\n由 5.39% 降至 1.91%。\n\n删去 60 s 后，0.455 m 截面的峰值\n从降低 1.91% 转为增加 3.81%。'},
 14:{Body:'板厚增加后，名义屈服强度由 315 降至\n295 MPa。应力降幅超过约 6.35% 时，\n名义应力比才会降低。\n\n单风与组合各有 111 帧，其中各有 99 帧\n的锚固带名义应力比上升。'}
}
const cues=[
'各位老师好。研究对象是158 m钢混混合塔筒。我想从一个具体问题展开。如果风震组合让塔底弯矩减小，钢混结合部是否也能随之减载？',
'先用整塔分析确定不同高度的需求，再追踪法兰内外缘的应力变化。对原构造和加厚构造分别建立预压与重力平衡态，随后施加相同的外部荷载。两套构造各自的初态应力都要保留。',
'下部112 m混凝土塔分为31段，上部46 m钢塔分为4段，塔底固定。BF8用于多工况筛选，R4保留详细构造和30道绑定接缝。前者给出目标预压力，后者报告平衡后的实际筋力。这两个数字对应不同模型和初态。',
'R57前两阶表现为两个方向的塔身弯曲，第三、四阶以叶片运动为主。何泽瑜的0.1361 Hz是集中质量原型的自由衰减模拟结果。按该原型复现的偏差为0.79%，详细模型首频偏高13.18%。文献中不同模型的首频不能拼作四阶验证数据。',
'R4从预压与重力平衡态提取30阶模态。图中竖向为Y，各阶单独放大。两构型的预压和连接均有变化，不能把频差全归于预压。我们分别对35个塔环的水平位移与155个转子、机舱节点的三向位移计算模态保证准则MAC。只看塔身，两个不同阶次也可能很相似。转子和机舱的运动恰好可以帮助区分它们。同阶配对结果支持两套模型的内部对应。相同构型的外部二至四阶数据仍然缺失。',
'先用三档风速、两类湍流、六个种子共36组OpenFAST记录筛选。按塔底合弯矩峰值的组均值看，11.4 m/s最大。按单条峰值看，最大值来自9.344 m/s极端湍流。右图另取详细模型的两条单风记录，22 m/s工况位移较小、加速度较大。由于荷载映射也有差异，不能把变化全归因于风速。',
'若各年独立，T年返回水平在20年内至少超越一次的概率为1−(1−1/T)²⁰。图中的5年、10年返回风速分别为15.77、16.39 m/s。9至12 m/s与设防至罕遇以下区间的条件权重为0.4772%，20年发生概率为0.1906%。前者用来安排抽样。实际时程保留幅值和相位，设计组合系数另依规范取值。',
'右表固定7度，改变地震水准。左上段固定设防水准，改变烈度。BF8采用Ⅱ类场地、第一组、1%结构阻尼，30 s起震，EQ07仅匹配首阶谱值。另做的记录筛选采用5%阻尼目标谱，在52组候选的七条记录中分别以0.5至5倍调幅。8度设防时，即使仅约束1 s均谱上限，6 s均谱也最多达到0.47648 m/s²，仍低于目标0.66184 m/s²的80%。这些是本研究的筛查条件，候选记录没有替换已算的EQ07。',
'在BF8基准组中，用EQ05和极端湍流能找到最大位移。若只保留这一组，会遗漏EQ04控制的加速度峰值。表中每一行都与相同时间窗的单风比较。EQ05窗口为30.000至114.995 s，EQ04为30.000至109.995 s。纯震位移和加速度分别由EQ07和EQ05控制。',
'这里改用内环厚120 mm的详细构造。单风和组合取30至109.995 s，纯震取0至79.995 s，每0.005 s采样一次。用未取整峰值相加得到1.0775。两项模长同步相加在58.750 s最大，向量相加则在58.740 s最大，并与独立组合计算一致。该时刻两向量的夹角余弦为0.709，互相增强。位移在60.560 s达峰，夹角余弦为−0.742，部分抵消。',
'右图比较80个整秒场的包络。57 s这一帧，近底弯矩降低9.90%，上部增加5.39%。按单风109.55 m截面弯矩排序，前八帧中只有56和57 s呈下减上增。再逐次同步删去一个时刻，用其余79帧重算，各次均发现62.335至109.55 m的14个截面组合峰值较大。近底则受60 s影响。这里的弯矩只计混凝土实体轴向应力扰动，不含钢筋和筋束。另有独立的OpenFAST单风短窗，仅能观察下部至30.965 m的局部横向加速度，不能替代三类工况全塔加速度。',
'先把平衡态和动力扰动的应力张量在同一积分点相加，再计算等效应力。云图定位，积分点读数定量。加厚后，控制位置从内侧承压带转向锚固带。组合时的外缘应力也上升，因此必须同时检查邻近区域。',
'我们比较每个构造在完整分析窗内的峰值，并保留它们各自的发生时刻。单风和组合各111帧，单震81帧。单震峰值相差15 s，直接用原构造峰时去读取加厚后的结果会漏掉后者自己的峰值。三类作用的全法兰应力峰值均降，但这并不直接给出强度余量。',
'按两档名义屈服强度归一化，临界降幅为1−295/315。303对全区峰值应力比中，292对降低，单风6对、组合5对略升，增幅均低于0.07%。其中17至19 s两工况共享风载前史，地震尚未开始。单看锚固带，单风与组合各有99帧的应力比升高。即使只取各自原法兰需求最高的10帧，锚固带也逐帧升高。组合全区峰值应力比从1.0904降至1.0858，仍然大于1。若前后峰值向相反方向各变化约0.209%，排序即可逆转。这是代数敏感性分析。',
'回到开头的问题。给定输入下，塔底弯矩下降时，上部截面和结合部仍可能承受更高需求。加厚内环可以降低全法兰峰值，但应力转移和强度分档限制了收益。右图的局部准静力模型在预压时已有拉伸损伤，还受端面约束与网格影响。应力超限、预压损伤和数值不收敛都不足以单独证明地震导致了实际破坏。'
]
const more={5:'跨构型模态对照 MAC4.json，R4_obs.csv',8:'8度设防筛选 I8D_bounds.csv、nine_checks.csv',10:'global/data 的 W、E、C 三份 matched.csv.gz，peak_decomposition.csv',11:'omit31.csv、moments80.csv、window5s.csv',14:'flange.csv，W、C与对应原构造分区记录'}
const lines=['# V31-R52-08 学位论文汇报讲稿','']
for(let j=0;j<ref.length;j++){
 const page=j+1,s=p.slides.items[j],r=ref[j]
 for(const [name,value] of Object.entries(changes[page]||{})){
  const old=r.elements.find(e=>e.name===name)
  if(!old)throw Error(name)
  const ob=p.resolve(old.id)
  ob.text=value
  const heading=name==='Title'||name==='Subtitle'
  ob.text.style={fontSize:name==='Title'?'32pt':name==='Subtitle'?'20pt':'17pt',bold:heading,color:name==='Subtitle'?'#006F70':'#172C3A',typeface:'Microsoft YaHei',verticalAlignment:'middle',alignment:'left',wrap:'square'}
 }
 const sources=r.notes.text.split('Sources\n')[1].split('\n').filter(Boolean)
 if(more[page])sources.push(more[page])
 s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[cues[j]],sources})
 lines.push('## '+page+'  '+(changes[page]?.Title||r.elements.find(v=>v.name==='Title').text).replaceAll('\n',''),'',cues[j],'','依据见'+sources.join('，')+'。','')
}
const tmp=path.resolve('_stage8');await fs.mkdir(tmp,{recursive:true})
await fs.mkdir('final',{recursive:true})
const candidatePath=path.join(tmp,'draft.pptx'),finalPath=path.resolve('final/Advisor.pptx'),owners=[8,9,10,13]
await (await PresentationFile.exportPptx(p)).save(candidatePath)
await finalizePresentation({workspaceDir:process.cwd(),candidatePath,finalPath,pythonExecutable:process.env.PPT_PYTHON,sourcePresentationPath:src,approvedFixedTemplateSlideCount:15,integrityValidatorPath:path.join(base,'inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(base,'inspect_presentation_layout_geometry.py'),layoutArgs:['--cover-role','preserve','--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry',...owners.flatMap(n=>['--require-native-table-slide',String(n)])],requiredNativeTableOwnerSlides:owners,requiredNativeChartOwnerSlides:[],fontPolicy,verifyArtifactToolImport:true,receiptPath:path.join(tmp,'qa_final.json')})
await fs.writeFile('final/TALK.md',lines.join('\n'))

