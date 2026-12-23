// Rerun after inputs.py, using the same working directory for figures and data.
import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {Presentation,PresentationFile,FileBlob} from '@oai/artifact-tool';
const ws=process.cwd(),skill=process.env.PRESENTATION_SKILL;
const helper=fn=>import(pathToFileURL(path.resolve(skill,'container_tools',fn)).href);
const {makeSpeakerNotesParagraphs,finalizePresentation}=await helper('artifact_tool_utils.mjs');
const {defineLayoutSlot,fillLayoutSlot,addSlideNumber}=await helper('native_layout_slots.mjs');
const d=JSON.parse(await fs.readFile('data.json','utf8'));
const font='Microsoft YaHei',fontPolicy={basis:'design',families:[font]};
const p=Presentation.create({slideSize:{width:1280,height:720}});
const ink='#142D42',green='#00665F',grey='#425D70',orange='#A83E1F',white='#FFFFFF';
const pos=(left,top,width,height)=>({left,top,width,height});
const style=(size,bold=false,color=ink,alignment='left')=>({fontSize:size+'pt',typeface:font,bold,color,alignment,verticalAlignment:'middle',autoFit:'none',wrap:'square',insets:0});
const ma=p.masters.add('研究汇报母版');ma.background.fill=white;
const lay=p.layouts.add('研究正文');lay.setParentLayoutId(ma.id);
const title=defineLayoutSlot(lay,{name:'Title',type:'title',index:0,position:pos(58,26,1175,68),style:style(30,true)});
const foot=defineLayoutSlot(lay,{name:'Source',type:'body',index:4,position:pos(60,662,1140,37),style:style(11,false,grey)});
addSlideNumber(lay,{position:pos(1200,660,40,39),style:style(12,true,green,'right')});
function box(s,name,t,l,y,w,h,size=17,bold=false,color=ink,al='left'){
 const u=s.shapes.add({geometry:'textbox',name,position:pos(l,y,w,h),fill:'none',line:{style:'solid',fill:'none',width:0}});
 u.text=t;u.text.style=style(size,bold,color,al);return u
}
const txt=(s,t,x,y,w,h,sz=17,b=false,co=ink)=>box(s,'研究说明',t,x,y,w,h,sz,b,co);
const call=(s,t)=>box(s,'研究判断',t,59,558,1160,84,18,true,green);
const sub=(s,t)=>box(s,'Subtitle',t,60,100,1164,57,17,false,grey);
const heads=(s,t,x,y,w=510)=>box(s,'Panel heading',t,x,y,w,57,20,true,green);
const right=(s,y,t,b)=>{heads(s,t,824,y,398);txt(s,b,824,y+57,388,121,16.5)};
async function img(s,id,x,y,w,h,alt){
 const v=await fs.readFile('image'+id+'.png');const scale=Math.min(w/v.readUInt32BE(16),h/v.readUInt32BE(20));const W=v.readUInt32BE(16)*scale,H=v.readUInt32BE(20)*scale;
 s.images.add({blob:v.buffer.slice(v.byteOffset,v.byteOffset+v.byteLength),contentType:'image/png',alt,fit:'contain',position:pos(x+(w-W)/2,y+(h-H)/2,W,H)})
}
const tables=[],cues=[],checks=[];
function tb(s,rows,x,y,widths,ht,sz=16,marks=[],left=[0]){
 const R=rows.length,C=widths.length;
 if(!rows.every(q=>q.length===C))throw Error('table mismatch');
 const t=s.tables.add({rows:R,columns:C,left:x,top:y,width:widths.reduce((a,b)=>a+b,0),height:ht,columnWidths:widths,values:rows});
 t.styleOptions={headerRow:false,bandedRows:false,bandedColumns:false,firstColumn:false};
 t.borders.assign({style:'solid',fill:'#D0DDE0',width:1});
 for(let i=0;i<R;i++){
   t.rows[i].height=ht/R;
   for(let j=0;j<C;j++){
    const c=t.getCell(i,j),hi=marks.includes(i+','+j);
    c.fill=!i?ink:i%2?white:'#F1F6F6';
    c.margins={top:4,bottom:4,left:12,right:12};c.anchor='center';
    c.text.style=style(sz,!i||hi,!i?white:hi?orange:ink,left.includes(j)?'left':'right');
   }
 }
 tables.push(p.slides.items.indexOf(s)+1);checks.push({at:tables.at(-1),rows});
}
function notes(s,t,cue,sources){
 if(!Array.isArray(sources))sources=[sources];
 s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[cue],sources});
 cues.push({title:t,cue,sources});
}
function page(t,f,cue,refs=[]){
 const s=p.slides.add({layoutId:lay.id});
 fillLayoutSlot(s,title,t);fillLayoutSlot(s,foot,f);
 notes(s,t,cue,[f,...refs]);return s;
}
let s=p.slides.add();s.background.fill=white;
const paper='风与地震荷载作用下钢—混凝土混合式风力机塔筒动力响应及结构性能研究';
box(s,'报告类型','硕士学位论文研究进展',64,72,670,60,18,true,green);
box(s,'Title','风与地震荷载作用下\n钢—混凝土混合式风力机塔筒\n动力响应及结构性能研究',61,178,747,239,34,true);
box(s,'Subtitle','158 m 混合塔筒的整体响应与钢混结合部传力',64,462,747,70,19,true,green);
box(s,'日期','2026 年 12 月 21 日',64,602,635,42,14,false,grey);
await img(s,6,839,36,334,640,'混合塔筒立面，混凝土段高 112 m，钢塔段高 46 m');
notes(s,paper,'两位老师好。这次汇报沿着风轮和塔身荷载传到混凝土塔段的路径，讨论两个问题。用塔顶响应选工况，会遗漏交界处哪些不利响应？局部加厚以后，相邻构件的需求怎样变化？','论文图 2-1，混合塔筒正立面及主要尺寸。');
s=page('112 m 钢混结合部如何传递塔身内力','论文图 2-4、第 5.1 节。钢塔底节、过渡法兰和混凝土顶节取自同一整塔模型。','结合部的研究范围由传力路径决定。先在钢塔侧积分截面内力，再看法兰内外缘，最后核对混凝土与 36 束预应力筋共同承担的内力。法兰内环厚度是本次选取的构造变量。');
await img(s,9,52,151,690,423,'整塔有限元网格及结合部构件');
heads(s,'钢塔侧',782,133,420);txt(s,'在 112.686 m 截面积分钢塔底节的应力分量。',782,187,425,87);
heads(s,'过渡连接',782,288,420);txt(s,'追踪法兰内侧承压带和外缘的应力集中，检查界面约束。',782,344,431,86);
heads(s,'混凝土侧',782,444,420);txt(s,'在 111.650 m 截面计入混凝土和 36 束预应力筋的共同作用。',782,501,430,97);
s=page('已有研究分别考察整体响应、过渡段损伤和界面抗滑','Wang 等，Mechanical Systems and Signal Processing，2025。Lin 等，Engineering Failure Analysis，2023。Dong 等，Buildings，2025。','文献中的结合部构造并不唯一。例如 Jin 等研究的过渡件通过法兰连接上部钢塔，预应力筋连接下部混凝土塔段。本研究的过渡构造与这些文献有差别，所能借鉴的是比较方法，不能直接套用强度、摩擦参数或破坏模式。',['Wang 等，https://doi.org/10.1016/j.ymssp.2025.112583','Lin 等，https://doi.org/10.1016/j.engfailanal.2023.107527','Dong 等，https://doi.org/10.3390/buildings15203786','Jin 等，https://doi.org/10.1016/j.tws.2024.111956']);
sub(s,'结合部的研究范围随构造和荷载路径确定。本文通过改变法兰内环厚度，考察局部调整对相邻构件的影响');
tb(s,[['研究','关注的力学问题','本文可检验的内容'],['Wang 等（2025）','整机运动对过渡段局部应力的影响','对齐整体峰时和局部峰时，追踪应力分布'],['Lin 等（2023）','不同混凝土过渡段的损伤演化与破坏','区分预压造成的初始损伤和加载后增量'],['Dong 等（2025）','预应力损失和摩擦条件对界面抗滑的影响','核对界面约束，说明模型能否解出相对滑移']],59,185,[228,436,495],316,15.5,[],[0,1,2]);
call(s,'本研究的钢混界面采用绑定约束。两侧截面内力可以分别提取，界面抗滑承载力仍缺少直接证据。');
s=page('整机前两阶以塔身弯曲为主，第三、四阶以叶片运动为主','论文表 2-9、表 2-10、图 2-13。何泽瑜，湖南大学硕士学位论文，2024 年，第 25 页表 3-4。','文献的四列是四种建模方法。0.1361 Hz 来自集中质量塔身模型的自由衰减仿真。原型复现值为 0.1372 Hz。详细整机改变了上部质量分布、连接与预压条件，因此必须同时看部件振型。同构型高阶外部数据仍然缺少。');
sub(s,'两套模型按相同测点比较塔身与转子机舱运动。右图为原构造整机振型，各阶分别放大');
tb(s,[['阶次','低预压模型 / Hz','原构造 / Hz'],...d.modal],58,194,[127,248,215],267,16.5);
txt(s,'文献首弯模拟值为 0.1361 Hz。原型复现偏高 0.79%，原构造整机偏高 9.60%。',59,475,614,90,17);
txt(s,'第 2～4 阶尚缺同构型外部验证。',59,576,645,58,17,true,green);
await img(s,18,723,160,475,482,'Abaqus 原构造前四阶振型');
s=page('风速重现期用于选择情景，组合响应按同步时程计算','论文第 3.6.1～3.6.5 节、表 3-24 及第 4.6 节。重现期风速仅指 100 m 高度逐时资料。','按各年独立且年超越概率恒定的假设，使用年限内至少一次超越的概率为 1 减去每年均不超越的概率。地震到达时的风状态还需要条件分布。地震作用时保留此前风振的位移与速度，结构计算不向气动模型反传运动。');
sub(s,'在年最大风速统计中，20 年内至少超越一次的概率为 1 − (1 − 1/T)²⁰，T 为重现期（年）');
tb(s,[['重现期','100 m 风速','20 年超越概率'],['5 年','15.77 m/s','98.85%'],['10 年','16.39 m/s','87.84%']],60,218,[167,217,245],227,16.5);
heads(s,'动力时程的起点',746,176,470);txt(s,'由预压和自重平衡态起算，先施风 30 s，再连续施加风荷载及双水平地震动。',746,239,462,128);
heads(s,'响应的比较方法',746,384,470);txt(s,'在同一震时窗内先合成水平分量，再分别提取单风、单震与组合峰值。',746,440,462,106);
call(s,'年超越概率不能确定风震同时出现的概率。本文保留时程幅值，没有用概率折减动力荷载。');
s=page('额定风下，风震组合的位移和加速度峰值均高于单项','论文第 4.6 节及第 5.4 节。原构造，正常湍流风速 11.4 m/s，双水平记录 EQ07 按 7 度罕遇目标定幅。','额定单风由两组不同幅值的组合响应按有符号分量分离，加厚构造另用独立单风步核对。单震及罕遇组合来自独立分析步。比如单风和单震的绝对加速度峰值之和为 2.4071 m/s²，但实际组合峰值为 1.8287 m/s²。两项并未同向同时达到峰值。',['rated/results/peaks.csv、transfer.csv。']);
sub(s,'位移和绝对加速度取 160 m 参考点，混凝土侧合弯矩统一移至 112 m 轴线点');
tb(s,[['作用','位移 / m','加速度 / (m/s²)','合弯矩 / (MN·m)','全法兰峰值 / MPa'],...d.types],59,195,[176,178,254,269,282],291,17,['3,1','3,2','3,3','3,4']);
call(s,'单项峰值之和为 2.4071 m/s²。考虑时刻与方向后，组合峰值为 1.8287 m/s²。');
s=page('五档组合中，位移与法兰应力峰值出现在最低一档风速','论文表 4-17 及第 5.4.6 节。各风速取一个正常湍流样本，与同一双水平地震动配对。','五组比较均在风时程 30～278.995 s 内进行。参考点每 0.005 s 输出，截面与应力取 249 个整秒场及末帧。相同地震输入下，风速从 9.344 m/s 变到 24 m/s，控制指标从位移与截面弯矩转向加速度。不能把一组随机实现当作所有高风速的规律。',['rated/results/five_speed.csv，原构造。']);
sub(s,'固定 7 度罕遇目标 EQ07。位移单位为 m，绝对加速度为 m/s²，组合弯矩为 MN·m，组合应力为 MPa');
tb(s,[['风速 / (m/s)','单风位移','组合位移','单风加速度','组合加速度','组合弯矩','法兰应力'],...d.pairs],59,181,[169,149,149,178,178,169,169],333,15.5,['1,2','1,5','1,6','5,4','2,1']);
call(s,'单风位移由 11.4 m/s 控制，组合位移由 9.344 m/s 控制。两种情况下的加速度均由 24 m/s 控制。');
s=page('改变地震强度后，控制法兰应力的风速也会改变','论文表 3-34、表 5-15。假定Ⅱ类场地、第一组，5% 阻尼目标谱，原构造全法兰保存帧峰值。','前三行固定设防水准，只改变设防烈度。再读 7 度多遇、设防和罕遇三行。按同一 EQ07 波形同比例缩放两个水平分量，逐积分点重建六分量应力，再计算等效应力。这些是参数对照。现有单条波无法同时匹配整塔前四阶和场地特征周期。',['boundary15/seismic/summary.csv，EQ07 按 BF8 首阶定幅。']);
sub(s,'表中列出单震与两档运行风组合的全法兰应力（MPa）。五个情景均用同一波形作线性应力重建');
tb(s,[['烈度','地震水准','单震','9.344 m/s','11.4 m/s'],...d.seismic],60,191,[102,139,147,181,169],353,15.5,['1,4','2,4','3,3','4,4','5,3']);
right(s,167,'同一水准','设防地震下，6、7 度时额定风组合更大，8 度时 9.344 m/s 组合更大。');
right(s,369,'同一烈度','7 度下，9.344 m/s 组合应力由多遇时的 347.983 MPa 升至罕遇时的 364.089 MPa。');
call(s,'7 度罕遇时，EQ07 在 0.40 s 处仅达到目标谱的 40.38%。这些数值不能作为场址全谱验证。');
s=page('沿塔高比较，112 m 交界环的绝对加速度峰值最高','论文图 4-19。原构造八个观测环和 160 m 参考点，统一按 0.025 s 采样，单位为 m/s²。','每个塔环先按水平方向对节点加速度作平均，再计算合量和峰值。八个环中，112 m 最大，123.5 m 次之。交界环与 160 m 参考点分别取各自的峰，不能把比值解释为同一时刻的传递系数。',['rated/results/height.csv，W11、E07、C11。']);
sub(s,'额定正常湍流与 7 度罕遇目标组合。各行分别取峰，160 m 为参考点，其余为塔环平均值');
tb(s,[['高程 / m','单风','单震','风震组合'],...d.height],60,167,[180,164,168,196],460,15.5,['5,3','9,3']);
right(s,183,'沿高分布','交界环峰值为 3.308 m/s²，158 m 塔顶环为 1.823 m/s²。仅取塔顶会漏掉较大的局部响应。');
right(s,407,'观测位置','交界环峰值约为 160 m 参考点的 1.81 倍。该比值适用于本组测点和输入。');
s=page('同一时刻，法兰外缘增载与相邻塔壁应力降低并存','论文第 5.1 节、表 5-13（b）。同一时刻各区分别取值，增减率按未舍入值计算。','在钢塔底节对截面应力积分，在混凝土顶层加入筋束轴力，均移至 112 m 轴线点。两截面之间有自重和惯性，积分也没有单列普通钢筋。两侧弯矩差不能当作界面反力。加厚后两侧合弯矩均略升，板内不同位置的应力变化方向却相反。',['paper/v14/transfer14/events.csv，C11，126 s。']);
sub(s,'额定风与 EQ07 组合，风时程第 126 s。仅将法兰内环由 100 mm 加厚至 120 mm，分别建立平衡初态');
tb(s,[['测点与指标','100 mm','120 mm','变化率'],...d.parts],59,178,[352,142,142,134],424,15.5,['4,3','5,3']);
heads(s,'截面传力',859,181,336);txt(s,'两侧合弯矩均增加约 0.46%，没有随法兰峰值下降。',859,243,343,122);
heads(s,'局部重分布',859,378,336);txt(s,'外缘应力上升，钢塔底节和混凝土顶节的相应峰值略降。',859,444,345,135);
s=page('过渡法兰内侧承压带出现局部应力集中','Abaqus/Viewer 原生结果，图例单位 Pa。数值取第 4974 号单元第 8 积分点，半径 1.728 m。','保留相同色标、时刻和视角。云图用于定位，定量比较采用积分点六个应力分量，计入自重和预压形成的初始应力。加厚前后全区峰值由同一积分点控制。图示为水平截面，竖向轴为 Y。',['viewerR/R100_C11.png、R120_C11.png 和 plates_C11.json。']);
sub(s,'额定风与 7 度罕遇目标组合，第 126 s。两幅图使用相同色标，比较总等效应力');
await img(s,87,68,159,533,393,'100 mm 原构造法兰应力云图');await img(s,88,674,159,533,393,'120 mm 加厚构造法兰应力云图');
box(s,'原构造','100 mm 内环　360.774 MPa',65,556,539,65,19,true,green,'center');
box(s,'加厚构造','120 mm 内环　338.463 MPa',671,556,539,65,19,true,green,'center');
s=page('三类荷载下，全法兰峰值降低约 6%，外缘峰值升高','论文表 5-13（a）、第 5.4 节。外缘取半径不小于 2.35 m 的区域，内环厚度单位为 mm，应力单位为 MPa。','全法兰在每个保存时刻搜索 55 296 个积分点。三类作用下全区峰值都降低，但外缘需求上升，单震的增幅最大。名义比按 315 MPa 和 295 MPa 分别计算，等效应力来自平衡态上的线性扰动。模型不能直接给出实际屈服范围。',['rated/results/peaks.csv、change_pct.csv，GB/T 1591—2018 表 7。']);
sub(s,'各区域在相同时间窗内独立搜索峰值。单风取 11.4 m/s，单震与组合使用同一条 EQ07');
tb(s,[['作用','全区 100','全区 120','全区变化','外缘 100','外缘 120','外缘变化'],...d.compare],60,186,[169,171,170,156,168,168,156],252,16,['1,3','2,3','3,3','1,6','2,6','3,6']);
txt(s,'按假设的毛坯厚度分档，名义屈服强度由 315 降至 295 MPa。峰值降低超过 6.35% 时，名义应力比才会下降。',60,458,1154,86,17);
call(s,'额定组合的全区名义应力比由 1.1453 增至 1.1473。现有结果支持应力重分布，尚不能证明承载力提高。');
s=page('只提取截面弯矩峰值帧，会改变对加厚效果的判断','论文第 5.4.6 节。24 m/s 正常湍流与 EQ07 组合，30 s 起震。时刻按风时程计。','24 m/s 组合的弯矩与外缘应力在 143 s 达峰，法兰全区却在 130 s 达峰。只看 143 s 会同时低估两构造的峰值，低估量分别为 6.352 和 7.069 MPa。在 11 组工况中，单震及 9.344、24 m/s 组合存在错峰。13 s 是峰时之差，不能解释为传力滞后。',['paper/v14/selection14，C24。']);
sub(s,'比较同一荷载下两个保存时刻。应力列取对应时刻的全法兰最大值，名义比分别按板厚计算');
tb(s,[['取值依据','风时程 / s','原应力 / MPa','加厚后 / MPa','原名义比','加厚后名义比'],['截面弯矩峰值','143','344.942','322.529','1.0951','1.0933'],['全法兰应力峰值','130','351.294','329.599','1.1152','1.1173']],58,198,[226,157,201,198,160,220],222,16,['1,5','2,5']);
txt(s,'两构造的应力峰值均比弯矩峰值早 13 s。仅看第 143 s，名义比略降。按全区峰值比较，名义比略升。',60,446,1156,100,17);
call(s,'截面内力、法兰内侧和外缘应分别搜索峰值，再取同一时刻的相邻构件结果解释传力。');
s=page('改变起震时刻后，内环加厚仍使外缘应力升高','论文图 5-15。固定 EQ07，在 30～50 s 内逐秒改变起震时刻。表中为原构造全法兰峰值，单位 MPa。','这里利用线性化模型的时移性质重新对齐应力分量，保持初态、风时程与波形不变。五档风各取 21 个起震时刻，共 105 对。为统一比较，逐组取震后 0～228 s 的整秒场。它们共享同一地震动，不能当作 105 个独立地震事件。',['paper/v14/history14/field_summary.csv 与 paired_fields.csv。']);
sub(s,'每档风比较 21 个起震时刻。前三个应力列依次为 30 s 起震的结果及 21 次重建的最小值和最大值');
tb(s,[['风速 / (m/s)','基准','最小值','最大值','峰值对应起震 / s'],...d.time],60,188,[149,116,129,130,216],351,15.5,['5,3','5,4']);
right(s,160,'24 m/s 组合','起震从 30 s 推迟到 34 s，法兰峰值由 351.294 升至 367.193 MPa，增幅 4.53%。');
right(s,360,'105 对构造比较','全区峰值降低 6.02%～6.30%，外缘峰值升高 4.65%～6.73%。');
call(s,'在本组整秒采样结果中，加厚对全区与外缘的影响方向均未随起震时刻改变。');
s=page('局部模型在施加地震位移前已经出现混凝土拉伸损伤','论文第 5.5 节。局部混凝土损伤塑性模型，105.56～112.00 m。109.20 m 处为混凝土节段间干接缝。','局部模型把整塔选定帧位移作为准静力边界，预压后已经有拉伸损伤。另一个保留整塔传力的非线性模型在预压阶段没有完成平衡。材料损伤变量、数值不收敛和地震作用下的物理破坏具有不同含义。',['J03、J05，EQ03 的 72 s 与 EQ05 的 20 s 为不同地震动的选帧。']);
sub(s,'112 m 处钢混界面采用绑定约束，不能模拟相对滑移或张开。局部模型另考察下方混凝土干接缝');
tb(s,[['加载状态','最大拉伸损伤变量'],['预压完成','0.748923'],['预压及自重平衡','0.748923'],['施加 EQ03 第 72 s 位移','0.895178'],['施加 EQ05 第 20 s 位移','0.805326']],60,200,[387,266],304,16);
heads(s,'损伤起点',760,179,441);txt(s,'两条路径在施加地震对应位移前已出现损伤，应在同一积分点追踪增量。',760,237,442,111);
heads(s,'边界影响',760,360,441);txt(s,'热点靠近局部端面。改变网格和位移边界后，预压损伤仍有明显差异。',760,420,442,115);
call(s,'末态数值来自两条独立的准静力路径，不能用来判定钢混界面在地震中开裂或滑移。');
s=page('比较大风荷载时须区分发电、脱网与停驻','DTU 10 MW 参考机组参数。IEC 61400-1:2019 表 1、第 6.3.3.2 条式（13）、（14）。论文表 3-32。','24 m/s 是五档持续发电研究的上限，控制器没有启用停机程序。25 m/s 是参考机组名义切出值。按Ⅰ类参考风速 50 m/s 假设，稳态极端风在轮毂高度的 50 年幅值为 70 m/s，1 年幅值为 56 m/s。它们并非项目场址核定值。未把二者同罕遇震直接组合。',['https://webstore.iec.ch/en/publication/26423','https://backend.orbit.dtu.dk/ws/portalfiles/portal/55645274/The_DTU_10MW_Reference_Turbine_Christian_Bak.pdf#page=8']);
sub(s,'五档正常湍流比较运行响应。切出后的大风另用锁定风轮模型研究，保持机组状态一致');
tb(s,[['机组状态','风速或取值依据','能回答的问题'],['发电','五档正常湍流，最高 24 m/s','额定前后哪些响应更大'],['定时脱网并顺桨','11.4 和 22 m/s，指定控制时序','停机过渡过程怎样改变载荷'],['锁定顺桨','25 m/s，按相同剖面作对照','机舱和风轮姿态的影响'],['稳态极端风下停驻','50 年取 1.4 × 50 = 70 m/s','假设Ⅰ类机组时的外风荷载'],['稳态极端风下停驻','1 年取 0.8 × 70 = 56 m/s','与 70 m/s 在同姿态下比较']],59,181,[282,455,421],347,16.5,[],[0,1,2]);
call(s,'参考机组名义切出风速为 25 m/s。24 m/s 样本未启用保护停机，瞬时风速越限不能证明已切出。');
s=page('停驻时，偏航可使较低风速产生更大的交界外力矩','论文图 3-41。锁定叶轮方位角 30°，三桨 90°，塔身阻力系数 0.5。弯矩单位为 MN·m。','对 78 组有风和 36 组无气动工况进行定姿对照。轮毂气动六分量移到 112 m，再计入 112～158 m 塔身风阻。70 m/s 下，绕 Z 轴弯矩增加 115.853 MN·m，其中横风力移矩项增加 85.357 MN·m。原始结果可以用同姿态塔底反力差独立核对。',['boundary15/parked/actions.csv、components.csv。']);
sub(s,'将风轮和上部塔身风荷载移至 112 m 轴线点。比较 0° 与 +15° 偏航，固定叶轮方位角');
tb(s,[['风速 / (m/s)','偏航角','绕 X 轴','绕 Z 轴','水平合量'],...d.stand],58,173,[161,121,145,145,163],372,16,['4,4','5,4','6,4']);
right(s,158,'同姿态比较','同为 +15° 偏航，56 m/s 与 70 m/s 下的水平合弯矩分别为 83.524 和 130.507 MN·m。');
right(s,361,'同风速比较','70 m/s 下，横风向力的移矩项占绕 Z 轴弯矩增量的 73.7%。');
call(s,'56 m/s 偏航 +15° 时的外力矩大于 70 m/s 零偏航时的外力矩。停驻构件应力尚未求解。');
s=page('研究结论与拟请两位老师讨论的问题','依据本次整塔计算、结合部截面与构件对照及局部模型边界。计划日期待两位老师确认。','我负责整理两位同学的进展、遇到的问题和可参会时段，在下次讨论前列明议题。另一位同学的完成情况由本人核实。请老师审定是否优先补充同构型模态证据、地震记录和停驻构件应力对照，会后一天内我整理责任人、交付物及期限。');
sub(s,'五档运行风下的控制工况随指标改变。内环加厚减小局部应力集中，外缘应力与两侧弯矩仍需分别复核');
tb(s,[['拟议期限','本人拟提交的成果','请老师指导的研究范围'],['12 月 27 日','前四阶振型来源与地震动谱差对照','高阶外部验证和补选地震记录的范围'],['1 月 3 日','两侧内力、相邻构件及同点应力复核','是否补充两种停驻偏航下的构件应力'],['1 月 7 日','第四、五章结论与逐条修改说明','内环方案的评价是否需增加界面试验依据']],58,190,[197,460,508],293,16,[],[0,1,2]);
call(s,'会前我将汇总两人的进展、困难和可参会时间。会后一天内整理各项意见、责任人和交付期限。');
const stage=path.resolve(ws,'clean');await fs.mkdir(stage,{recursive:true});await fs.mkdir('export',{recursive:true});
const candidatePath=path.resolve(stage,'candidate.pptx');
await fs.writeFile('text.json',JSON.stringify({cues,checks,tables},null,2));await (await PresentationFile.exportPptx(p)).save(candidatePath);
console.log('draft',cues.length,tables);
const expectedSlideSizeEmu='12192000,6858000';
const owners=tables;
const finalPath=path.resolve('export','deliver'+Date.now()+'.pptx');
const req={requestedContentSlideCount:cues.length-1,workspaceDir:ws,candidatePath,finalPath,pythonExecutable:process.env.RUNTIME_PYTHON,
integrityValidatorPath:path.join(skill,"container_tools/inspect_presentation_package_integrity.py"),
layoutValidatorPath:path.join(skill,"container_tools/inspect_presentation_layout_geometry.py"),
layoutArgs:["--expected-slide-size-emu",expectedSlideSizeEmu,"--validate-bullet-geometry",...owners.flatMap(number=>["--require-native-table-slide",String(number)])],
requiredNativeTableOwnerSlides:owners,requiredNativeChartOwnerSlides:[],fontPolicy,verifyArtifactToolImport:true,receiptPath:path.join(stage,path.basename(finalPath)+'.checked.json')};
try{
const result=await finalizePresentation(req);
console.log('OK',finalPath);await fs.writeFile('latest.txt',finalPath);
}catch(e){console.error(e.message.slice(-1600));process.exitCode=1}
