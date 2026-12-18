import fs from 'node:fs/promises'
import path from 'node:path'
import {pathToFileURL} from 'node:url'
import {createHash} from 'node:crypto'
import {PresentationFile,FileBlob} from '@oai/artifact-tool'
const base=path.join(process.env.PPT_SKILL,'container_tools')
const {finalizePresentation,makeSpeakerNotesParagraphs}=await import(pathToFileURL(path.join(base,'artifact_tool_utils.mjs')).href)
const src=path.resolve(process.argv[2]||'../repo/research/wind-tower/manuscript-history/2026-12-18-native-i9/deliver/Advisor.pptx')
const p=await PresentationFile.importPptx(await FileBlob.load(src))
const fontPolicy={basis:'reference',families:['Microsoft YaHei'],referencePath:src,referenceSha256:createHash('sha256').update(await fs.readFile(src)).digest('hex')}
const reference=(await p.inspect({select:'$.slides[*]',include:['id','notes.text','elements.text','elements.id']})).records
const data=[
['混合塔筒风震响应与法兰改进','10 MW 参考机组与 158 m 混合塔筒','内环加厚后，热点转移到锚固圈。改用 Q420N 后，预压阶段仍有局部塑性。\n\n研究稿   V31-R52-04','本研究比较加厚和换材能否降低锚固圈局部需求。','论文摘要、第5.4节'],
['不同地震记录分别控制位移和加速度','K4 研究谱下的两条完整记录','EQ03 与 EQ05 的参考点位移峰值分别为 1.2210 和 0.4341 m，绝对加速度峰值分别为 1.6184 和 2.1173 m/s²。两条记录采用相同的整塔构造。','EQ03 控制位移，EQ05 控制加速度。K4 的倍率不能代替正式场址参数。','论文第4.6.4节，K03、K05 时程复算结果'],
['高风速样本的位移减小，加速度增大','前 110 s 的 160 m 参考点响应','11.4 和 22 m/s 两个样本的位移峰值从 1.9757 降至 1.5343 m，低 22.34%。绝对加速度从 0.6883 升至 0.8906 m/s²，高 29.38%。\n两者的荷载映射与时序均不同。','不能将两条时程的差异单独归因于风速。','论文第4.3.3节，W100 与 H22 的 recheck.json'],
['内环加厚使热点转向锚固圈','单风和组合的峰值各下降约 7%','单风下，法兰峰值从 342.044 降至 318.613 MPa。风震组合下，峰值从 343.466 降至 320.318 MPa，但外缘峰值上升 5.67%。','纯震峰值下降7.72%。三类计算均在各自平衡态上重建总应力。','论文表5-11、表5-13，W100/W、C100/C 对照'],
['考虑毛坯厚度后，组合应力比仅降低 0.417%','名义屈服强度从 315 降至 295 MPa','单风应力比从 1.0859 降至 1.0800，降幅 0.535%。组合应力比从 1.0904 降至 1.0858。加厚后两种作用在各自 111 个保存帧中均有 104 帧超过 295 MPa。','帧数不能换算为连续超限时间。原构造与加厚方案的塔顶环位移差都很小。','论文表5-13，GB/T 1591—2018 表7'],
['整塔模态模型无法追踪塑性累积','低预压详细模型的前四阶频率','前两阶为 0.1540 和 0.1546 Hz，主要表现为塔筒弯曲。第三、四阶为 0.5269 和 0.5723 Hz，以叶片位移为主。\n法兰应力重建另用绑定接缝的整塔模型。','层间接缝的开闭和滑移需要独立的接触分析。低预压模型的频率不可直接用于法兰计算。','论文表2-9、表2-10及第5.3节'],
['预压阶段已经出现局部拉伸损伤','两条路径的初始损伤峰值均为 0.74892348','重力末态的峰值未增加。EQ03 和 EQ05 选帧相对重力末态的同点最大增量为 0.1465 和 0.0584。\n每例 4 条负特征值警告均在预压步出现。','两个准静力末态均无正开口，无法推断全时程接缝闭合。','论文第5.4.7节，J03.csv、J05.csv'],
['端面均匀化改变了预压反力','相同平均缩短量下的边界对照','每节 4 层时，均匀化使底反力从 48.232 升至 54.786 MN，最大拉伸损伤从 0.748923 降至 0.022699。\n加密到 8 层后，均匀边界下仍无警告，损伤却升至 0.652485。','将两节非线性混凝土嵌入整塔后，预压步在伪时间0.312711后回退，外部终止，不能作为地震破坏证据。下切面下移一节后热点仍在顶节，最大损伤为0.749904。没有负特征值警告不代表网格收敛。','论文表5-15，局部模型 PT 步；图为原 J03 对照'],
['锚固圈在两种 Q420N 方案下仍有塑性','换材降低了初始塑性应变峰值','100 mm 和 IR120 方案的重力末态最大等效塑性应变分别为 0.00095727 和 0.00053712，较同构造 Q355 低 37.08% 和 45.26%。\n两案均在预压步形成峰值，36 束锚固处均有塑性。','图示 Q355 组合热点。Q420N 预压峰值在 4849/IP7，需区分材料点和分析阶段。','论文图5-10、表5-16，N100、N120 原生平衡结果'],
['毛坯厚度决定换材筛查结果','原构造与 IR120 的固定需求对照','对应 100 和 120 mm 公称毛坯，Q420N 的组合应力比分别为 0.9541 和 0.9421。若 100 mm 成品的毛坯超过 100 mm 且不超过 150 mm，前者升至 1.0102。','需核实供货、质量等级、冲击韧性、厚度方向性能、接头与循环本构。图为基准组合重建应力。','论文表5-14，GB/T 1591—2018 表7脚注c与表9'],
['设防烈度与地震水准分别控制输入','Ⅱ类场地、第一组的代表假设','6、7、8 度设防地震下，EQ07 按首阶谱值匹配后与 11.4 m/s 极端湍流组合。位移依次为 1.8267、1.8565 和 2.0483 m。\n特征周期处仅达目标的 36.47%。','采用1%结构阻尼。图中另示7度罕遇条件下两种长周期延拓，不能等同于嘉鱼实址验算。','论文表3-34、表4-11及表4-12，EQ07 的 levels/peaks.csv']
]
let slots=p.slides.items.slice()
for(let i of [6,3,3,1])slots.push(p.slides.addCopy(slots[i].copy()))
for(const [i,[title,sub,body,cue,ref]] of data.entries()){
 const s=slots[i], [a,b,c,d]=s.shapes.items
 for(const [obj,role,text,size] of [[a,'Title',title,'33pt'],[b,'Subtitle',sub,'22pt'],[c,'Body',body,'18.5pt']]){
 obj.name=role;obj.text=text;obj.text.style={fontSize:size,bold:obj!==c,color:obj===b?'#006F70':'#172C3A',typeface:'Microsoft YaHei',verticalAlignment:'middle',wrap:'square'}
 }
 b.position={left:63,top:164,width:535,height:106}; c.position={left:63,top:280,width:528,height:326}
 if(i===8||i===10){
 const im=s.images.items[0],file=i===8?'rendered/r52-anchor.png':'rendered/r52-spectrum.png'
 im.replace({blob:await fs.readFile(file),contentType:'image/png',alt:i===8?'锚固圈控制点':'EQ07长周期响应'})
 im.frame={left:600,top:205,width:638,height:i===8?370:342};im.fit='contain'
 d.text=i===8?'Q355 组合 57 s 控制点及第 4 束锚固节点':'7 度罕遇对照，EQ07 首阶匹配与风震组合'
 } else if(i===7){d.text='原边界对照，EQ03 第 72 秒对应的拉伸损伤'}
 d.text.style={fontSize:'15pt',color:'#405D6A',typeface:'Microsoft YaHei',verticalAlignment:'middle',wrap:'square'}
 const sources=[ref];if(i!==8&&i!==10)sources.push(reference[i===7?6:i===9?3:i].notes.text)
 s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[cue],sources})
}
const tmp=path.resolve('stage');await fs.mkdir(tmp,{recursive:true})
const candidatePath=path.join(tmp,'draft.pptx'),finalPath=path.resolve('publish/Advisor.pptx')
await (await PresentationFile.exportPptx(p)).save(candidatePath)
await finalizePresentation({workspaceDir:process.cwd(),candidatePath,finalPath,pythonExecutable:process.env.PPT_PYTHON,integrityValidatorPath:path.join(base,'inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(base,'inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry'],requiredNativeTableOwnerSlides:[],requiredNativeChartOwnerSlides:[],fontPolicy,verifyArtifactToolImport:true,receiptPath:path.join(tmp,'qa.json')})

