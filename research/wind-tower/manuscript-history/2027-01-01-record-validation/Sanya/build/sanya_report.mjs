import fs from 'node:fs/promises';
import { existsSync } from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { Presentation, PresentationFile } from '@oai/artifact-tool';
const SKILL_DIR=process.env.SKILL_DIR, RUNTIME_PYTHON=process.env.RUNTIME_PYTHON;
const helper=f=>import(pathToFileURL(path.join(SKILL_DIR,'container_tools',f+'.mjs')).href);
const { defineLayoutSlot, fillLayoutSlot }=await helper('native_layout_slots');
const { makeSpeakerNotesParagraphs,applyPresentationChartFont,finalizePresentation }=await helper('artifact_tool_utils');
const workspaceDir=path.resolve('Sanya');
const out=process.argv[2]||'QA01';
if(!/^[a-zA-Z0-9_-]+$/.test(out))throw Error('Unsafe stem');
const stagingDir=path.join(workspaceDir,'private',out+'x');
const legacyDir=existsSync('../2026-12-31-joint-validation')?'../2026-12-31-joint-validation':'..';
const FINAL_PPTX=path.join(workspaceDir,'release',out+'.pptx'), R=workspaceDir+'/reference/',F=path.resolve(existsSync('../V33_1/source/figures')?'../V33_1/source/figures':'../2026-12-31-hybrid-tower-v33/source/figures')+'/',I=path.resolve('solver_images')+'/';
await fs.mkdir(stagingDir,{recursive:true});
await fs.mkdir(path.dirname(FINAL_PPTX),{recursive:true});
const loadJSON=async n=>JSON.parse(await fs.readFile(path.join(workspaceDir,'data',n+'.json'),'utf8'));
const e=await loadJSON('report_data');
const font='Microsoft YaHei',fontPolicy={basis:'design',families:[font]};
const width=1280,height=720,expectedSlideSizeEmu='12192000,6858000', P=Presentation.create({slideSize:{width,height}}),presentation=P;
const blue='#004496', textblue='#153555', light='#EDF3FA', orange='#B7510B', teal='#007773',white='#FFFFFF',line={fill:'none',style:'solid',width:0};
const rgb=[blue,orange,teal,'#7353A3'];
const px=n=>n*4/3, rect=(left,top,width,height)=>({left,top,width,height});
const style=(pt,bold=false,alignment='left',color=textblue,extra={})=>({typeface:font,fontSize:pt+'pt',bold,alignment,color,verticalAlignment:'middle',autoFit:'none',wrap:'square',insets:0,...extra});
const layouts={}, notes=[], tables=new Set, charts=new Set,chartSources={}, titles=[], descriptors=[];
let page=0,chartIndex=0, slide;
const layout=(title)=>{const master=P.masters.add(title+'母版'),ly=P.layouts.add(title);ly.setParentLayoutId(master.id);return {ly,master}};
function slot(L,name,type,index,position,style,fill='none'){
 const a=defineLayoutSlot(L.ly,{name,index,type,position,style,bodySubtitle:false});
 a.fill=fill;a.line=line;
 return a;
}
const cm=layout('论文汇报封面');
cm.tit=slot(cm,'学位论文题目','title',0,rect(0,138,1280,215),style(32,true,'center',white,{insets:{top:0,bottom:0,left:48,right:48}}),blue);
cm.by=slot(cm,'汇报人','subtitle',1,rect(45,368,1190,53),style(22,true,'center',textblue));
cm.date=slot(cm,'汇报日期','body',2,rect(45,429,1190,41),style(17,false,'center',textblue,{italic:true}));
const body=layout('研究与方法');
body.tit=slot(body,'标题','title',0,rect(0,0,1280,76),style(26.5,true,'left',white,{insets:{left:31,right:20,top:0,bottom:0}}),blue);
body.lead=slot(body,'工况','subtitle',1,rect(37,91,1206,51),style(17,false,'left',textblue));
body.line=slot(body,'结论','body',2,rect(38,612,1204,83),style(18.5,true,'left',blue));
function info(cues,sources){
 if(notes.length+1!==page)throw Error('Check notes on '+page);
 const pack={cues:[cues].flat(),sources:[sources].flat()};
 if(!pack.cues.length||!pack.sources.length||[...pack.cues,...pack.sources].some(x=>!/^\S/.test(x)))throw Error('Empty cue');
 slide.speakerNotes.text=makeSpeakerNotesParagraphs(pack);notes.push(pack);
}
function create(t,L=body){
 slide=P.slides.add({layoutId:L.ly.id});page++;titles.push(t);
 slide.background.fill=white;fillLayoutSlot(slide,L.tit,t);
 return slide;
}
function lead(t){fillLayoutSlot(slide,body.lead,t);}
function end(t){fillLayoutSlot(slide,body.line,t);}
function text(n,str,x,y,w,h,size=18,b=true,align='center',color=textblue){
 const t=slide.shapes.add({name:n,geometry:'textbox',position:rect(x,y,w,h),fill:'none',line});
 t.text=str;t.text.style=style(size,b,align,color);return t;
}
async function photo(n,file,x,y,w,h,owner=slide){
 const blob=await fs.readFile(file);
 const ext=path.extname(file).slice(1).toLowerCase();
 const img=owner.images.add({name:n,alt:n,blob,fit:'contain',contentType:ext==='jpg'?'image/jpeg':'image/'+ext,position:rect(x,y,w,h)});
 img.name=n;
 return img;
}
function table(name,values,x,y,cols,heights,o={}){
 tables.add(page);
 const sum=a=>a.reduce((b,c)=>b+c,0),h=Array.isArray(heights)?heights:values.map(()=>heights);
 if(values.length!==h.length||values.some(r=>r.length!==cols.length))throw Error('rows '+page);
 const t=slide.tables.add({rows:h.length,columns:cols.length,left:x,top:y,width:sum(cols),height:sum(h),columnWidths:cols,values:values.map(r=>r.map(String))});
 t.name=name;
 t.styleOptions={headerRow:false,bandedRows:false,bandedColumns:false,firstColumn:false,lastColumn:false,totalRow:false};
 t.borders.assign({style:'solid',fill:'#C3D1DE',width:1});
 for(const [i,row]of values.entries()){
  t.rows[i].height=h[i];
  for(let j=0;j<row.length;j++){
   const key=i+','+j,c=t.getCell(i,j),hot=(o.hot||[]).includes(key);
   c.fill=i===0?blue:hot?'#D8EDEB':i%2?light:'#FAFCFE';
   c.anchor='center';
   c.margins={left:o.pad??12,right:o.pad??12,top:4,bottom:4};
   const pt=i===0?o.head??o.pt??16:(o.sizes?.[j]??o.pt??16);
   c.text.style=style(pt,i===0||hot||(!j&&!o.light),o.align?.[j]||'center',i===0?white:hot?'#005952':textblue);
  }
 }
 return t;
}
function ch(name,type,x,y,w,h,sets,src,opts={}){
 charts.add(page);chartIndex++;if(type==='scatter')chartSources['ppt/slides/charts/chart'+chartIndex+'.xml']=src;
 const scatter=type==='scatter',bar=type==='bar';
 const fs=px(opts.pt??13.5),ty={typeface:font,fontSize:fs,fill:textblue,bold:false},ax={...ty,fontSize:px(opts.axpt??12.5)};
 const series=sets.map(({name,values,xValues,fill},i)=>{
  const col=fill||rgb[i],s={name,values,fill:col};
  if(xValues)s.xValues=xValues;
  if(!bar){s.line=opts.points?line:{style:'solid',fill:col,width:opts.line??3};s.smooth=false;
  s.marker=opts.symbol?{symbol:opts.symbol===true?["circle","diamond","triangle"][i]:opts.symbol,size:opts.dot??5,fill:col,line:{fill:col,width:1,style:'solid'}}:{symbol:'none'};}
  if(values.some(v=>!Number.isFinite(v))||xValues?.some(v=>!Number.isFinite(v)))throw Error(name+' NaN');return s;
 });
 const grid={style:'solid',width:0.9,fill:'#D5E0EC'},axis={style:'solid',width:1.2,fill:'#70889D'};
 const config={position:rect(x,y,w,h),series,hasLegend:sets.length>1,legend:{position:'bottom',textStyle:ty},chartLine:line,chartFill:white,plotAreaFill:white,plotAreaLine:line,
  xAxis:{visible:true,textStyle:ax,tickLabelPosition:'low',majorGridlines:null,line:axis,...opts.x},
  yAxis:{visible:true,textStyle:ax,tickLabelPosition:'low',majorGridlines:grid,line:axis,...opts.y}};
 if(opts.cats)config.categories=opts.cats;
 if(bar)config.barOptions={direction:'column',grouping:'clustered',gapWidth:opts.gap??54,overlap:0};
 if(scatter)config.scatterOptions={style:opts.points?'marker':(opts.symbol?'lineWithMarkers':'line')};
 const c=slide.charts.add(type,config);
 c.name=name;applyPresentationChartFont(c,{fontFamily:font});
 descriptors.push({page,chartIndex,name,type,sets,opts,src});return c;
}

const dec='12 月 29 日 15 时 27 分讨论录音文字稿，',th='梁羽，学位论文讨论稿，第',gb='GB/T 18451.1—2022《风力发电机组 设计要求》，等同采用 IEC 61400-1:2019。';
async function cover(){
 const t='风与地震荷载作用下钢—混凝土混合塔筒\n动力响应及结构性能研究';
 create(t,cm);
 await photo('武汉理工大学校名及校徽',R+'image4.png',20,21,398,80,cm.master);
 await photo('武汉理工大学校园线描',R+'image3.png',235,479,810,235,cm.master);
 fillLayoutSlot(slide,cm.by,'梁羽　　土木工程');
 fillLayoutSlot(slide,cm.date,'2027 年 1 月 3 日　　三亚');
 info('两位老师好。今天想把论文的第四章和第五章怎样衔接定下来。先看塔筒振动时哪里受力最大，再看改动一侧塔壁后，另一侧和中间的法兰怎样受力。',['论文工作室 12 月 31 日研究稿，扉页与目录。','武汉理工大学校名与校园线描沿用梁羽 12 月 29 日汇报封面。']);
}
async function close(){
 if(notes.length!==page)throw Error('Last slide needs notes.');
 const candidatePath=path.join(stagingDir,'draft.pptx');
 await fs.writeFile(path.join(stagingDir,'checks.json'),JSON.stringify({titles,notes,descriptors,tables:[...tables],charts:[...charts]},null,1));
 await(await PresentationFile.exportPptx(P)).save(candidatePath);
 console.log('slides',page,'charts',chartIndex,'tables',tables.size);
 if(process.argv.includes('draft'))return;
 const requirements={requiredNativeTableOwnerSlides:[...tables],requiredNativeChartOwnerSlides:[...charts],materializeLiteralChartWorkbooks:Object.keys(chartSources).length>0,chartSources};
 const result=await finalizePresentation({...requirements,workspaceDir,candidatePath,finalPath:FINAL_PPTX,pythonExecutable:RUNTIME_PYTHON,integrityValidatorPath:path.join(SKILL_DIR,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(SKILL_DIR,'container_tools/inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu',expectedSlideSizeEmu,'--validate-bullet-geometry',...[...tables].flatMap(j=>['--require-native-table-slide',String(j)])],fontPolicy,verifyArtifactToolImport:true,receiptPath:path.join(stagingDir,out+'.validation.json')});
 console.log('complete',out,result?.ok);
}

const labelQ={A90:'原塔',S90:'只加厚钢塔底节',B90:'只加厚混凝土顶节',T90:'两侧同时加厚'},labelsR=['钢塔底节','法兰内区','法兰外区','混凝土顶节'];
const f=(x,i=3)=>Number(x).toFixed(i).replace('-','−'),chg=(x,i=3)=>(x>0?'+':'')+f(x,i);

await cover();
create('上次讨论的问题与本次进展');
table('上次提问与会后工作',[
 ['上次讨论的问题','本次复核结果'],
 ['第 23 页最大应力在哪一侧？','原法兰与加厚法兰均在内区达到最大应力。\n内区峰值降低 6.21%，外区峰值升高 6.19%。'],
 ['50 和 56 m/s 分别是什么风？','50 m/s 是 50 年一遇的湍流极端风参考值。\n56 m/s 是 1 年一遇的稳态极端风速。'],
 ['沿塔高哪一处响应最大？','八度 21 组单震中，最大水平加速度有 15 组在 123.5 m，\n另有 5 组在 135 m、1 组在 112.1 m。'],
 ['怎样判断改动是否有效？','在相同荷载下，对比钢侧、混凝土侧或两侧同时加厚。\n比较钢塔底节、法兰内外区和混凝土顶节的应力。']
],38,112,[405,799],[65,119,119,119,119],{pt:17,align:['left','left'],pad:20});
info('上次图中法兰全板峰值下降，但要知道危险位置是否转移，必须把内、外区分开查。今天先回答峰值在哪里，再说明为什么会变。',[dec+'14:13—14:53、18:25—20:12、23:01—26:53。','第 23 页复核表 P23.md。A90_E_cases.csv，八度单震记录的 Amax_mps2_h 列。',gb+'第 6.3.3.2 节。']);
create('论文框架与章节安排');
table('论文六章与研究内容',[
 ['章次','章名','主要内容'],
 ['第一章','绪论','比较已有混塔研究对薄弱部位和改进效果的判断。'],
 ['第二章','混合塔筒有限元模型建立与验证','核对预应力、重力平衡与一阶频率，\n检验保留振型数对位移和应力的影响。'],
 ['第三章','风与地震荷载模型','确定机组工况、地震水准、起震时刻和组合系数。'],
 ['第四章','风与地震荷载作用下\n混合塔筒动力响应','沿塔高比较位移、加速度和弯矩，\n解释结合部应力与塔顶位移峰值的时间差。'],
 ['第五章','钢—混凝土过渡连接区\n受力性能及结构改进','追踪钢塔、法兰及混凝土之间的传力，\n比较加厚和换材前后的应力及峰值位置。'],
 ['第六章','结论与展望','归纳不同荷载下重复出现的规律及适用条件。']
],38,107,[125,455,624],[57,74,88,76,96,96,72],{pt:16.5,align:['center','left','left'],pad:14,hot:['4,0','5,0']});
info('第四章由整塔的截面内力确定要查看的高度和时段。第五章回到这些位置的应力场，判断构造调整有没有把高应力转移给相邻部件。',[dec+'15:37—18:11、26:55—29:07。','学位论文研究稿 12 月 31 日版，第 1 至第 6 章目录。']);

create('技术路线与两类敏感性分析');
await photo('整机有限元模型',F+'a100-native-mesh.png',25,97,413,239);
await photo('钢塔底节、过渡法兰和混凝土顶节网格',F+'v18-ch5-006.png',25,389,413,256);
text('上图说明','158 m 整机模型',32,344,392,36,15);
text('下图说明','112 m 高程的钢混结合部',25,649,405,41,15);
table('各步计算及承接关系',[
 ['分析步骤','计算与比较方法'],
 ['建立原塔模型','张拉 36 束预应力筋，施加重力。\n从平衡状态提取振型。'],
 ['施加荷载','风轮和机舱传递六分量荷载，塔身施加分布风力。\n地震动由基础沿两个水平方向输入。'],
 ['荷载敏感性','在相同机组状态下比较风速、湍流和偏航。\n改变地震记录、地震强度和起震时刻。'],
 ['确定受力部位','从塔底到塔顶查位移、加速度、轴力和弯矩。\n再逐时查钢塔、法兰和混凝土的应力峰值。'],
 ['结构敏感性','固定荷载，单独改变壁厚、材料参数或预应力。\n用相同的风、地震和风震组合比较改前与改后。']
],454,104,[180,611],[58,100,100,100,100,100],{pt:15.5,align:['center','left'],pad:12});
info('整塔由下部 31 节混凝土塔筒、100 mm 厚过渡法兰和上部 4 节钢塔筒组成。第四章先查整塔内力包络，第五章再追踪局部积分点，尤其检查邻近构件是否受到不利影响。',[th+'2.1 至 2.5 节、图 2-3、图 5-1。图为原塔装配与局部网格。','原始荷载映射和输入次序见论文第 3 章及 PROTOCOL.md。']);
create('原塔的一阶弯曲频率为 0.149 Hz');
await photo('Abaqus 整机一阶弯曲振型',F+'a100-mode-01.png',28,110,367,474);
text('振型名称','原塔一阶水平弯曲振型',20,598,381,61,16);
table('一阶数值结果对照',[
 ['计算模型','本文（Hz）','何泽瑜（Hz）'],
 ['Abaqus 整机有限元模型','0.149','0.136'],
 ['OpenFAST 等效梁模型','0.132','0.129']
],423,114,[382,202,232],[62,78,78],{pt:16.5,align:['left','center','center'],hot:['1,1','2,1'],pad:17});
text('模型差异','计算条件',424,357,807,49,18,true,'left',blue);
text('模型说明','本文有限元模型含柔性叶片、36 束预应力筋和绑定接缝。\n文献有限元模型将上部机组简化为集中质量。',424,417,810,86,16.5,false,'left');
text('梁模型说明','OpenFAST 按静力侧向柔度校准梁模型，再由自由衰减求频率。',424,527,810,83,16.5,false,'left');
info('两行对照都是模拟资料。本文采用原塔整机模型计算响应，其周期约 6.70 s。不能把两种模型的频率分别当作实测值与计算值。前两阶主要是两个水平方向的侧弯。',[th+'2.5 节、表 2-6、图 2-4 和图 2-8。何泽瑜《大型混塔式风力机的建模与可靠度分析》，湖南大学，2024 年，第 25 页表 3-4。','A90_modal_transfer.csv 第 1 阶为 0.14916937 Hz，第 2 阶为 0.14968161 Hz。']);
create('运行风与停驻极端风的取值依据');
lead('风速取轮毂高度的参考值。依据《风力发电机组 设计要求》，采用Ⅰ类机组的极端风模型。');
table('运行状态与风速取值',[
 ['机组状态','风模型','参考风速（m/s）','取值依据'],
 ['运行至切出','正常湍流与极端湍流\nNTM、ETM','9.344、10、11.4、15\n19.202、24、25','9.344 为区域样本的第 95 百分位，\n11.4 为额定风速，25 为切出边界。'],
 ['停驻','湍流极端风\nEWM','40、50','Ⅰ类机组 50 年一遇值为 50 m/s，\n1 年一遇值为 0.8 × 50。'],
 ['停驻','稳态极端风\nEWM','56、70','50 年一遇值为 1.4 × 50，\n1 年一遇值为 0.8 × 70。']
],38,158,[163,268,300,473],[67,120,105,105],{pt:15.5,align:['center','center','center','left'],pad:10});
end('本轮选取 11.4 m/s 正常湍流、25 m/s 极端湍流和 50 m/s 停驻极端风，分别比较四种构造。');
info('比较风速本身时，控制机组状态、湍流类型和偏航角。三个复核风样用于考察构造在不同受力条件下的变化，不能将其差值全部归因于风速。56 和 70 m/s 保留为独立静力工况。',[gb+'极端风取值见 IEC 61400-1:2019 第 6.3.3.2 节，式（13）至（16）。','论文第 3.2 至 3.4 节，区域样本、DTU 10 MW 参考机组及已有风场。第 2 个 50 m/s 风样偏航角为 −8°。']);
create('六至八度各取多遇、设防和罕遇三个地震水准');
lead('每个水准选 7 对双水平地震动，同一对记录按三档烈度调幅。表中列出标定方向的加速度峰值。');
table('加速度标定值',[
 ['设防烈度','多遇地震（m/s²）','设防地震（m/s²）','罕遇地震（m/s²）'],
 ['六度','0.180','0.490','1.250'],
 ['七度','0.350','0.981','2.200'],
 ['八度','0.700','1.961','4.000']
],38,167,[224,324,330,326],[62,77,77,77],{pt:17,hot:['3,0']});
text('地震记录集合','21 对记录来自 14 次地震，调幅后得到 63 组输入。',38,491,1205,58,18.5,true,'left',blue);
text('谱检查','按两个固定水平方向检查，9 组中有 5 组的平均反应谱最大偏差超过 20%。\n本次用这些记录比较结构响应，场址选波还需复核长周期段。',38,566,1204,109,17,false,'left');
info('烈度与地震水准分列。20% 是项目内部的谱差检查值，取 10 个周期点比较。给定同一波形，线性动力增量可按倍率缩放，重力平衡应力保留一次。', [th+'3.5 节，九组加速度标定值及十周期点平均谱偏差。','records.csv、PROTOCOL.md。台站、事件编号、波形数据及倍率逐项对应。']);
create('重现期、设计组合系数与动力时程的用法');
table('统计量和结构计算方法',[
 ['计算目的','取值或公式','在论文中的用途'],
 ['20 年内至少一次\n超过给定风速','年最大风速独立同分布时，\nP = 1 − (1 − 1/T)²⁰','5 年一遇风速的超越概率为 98.85%，\n10 年一遇为 87.84%。'],
 ['机组地震荷载组合','《风力发电机组 设计要求》\n第 11.6 节的分项系数为 1.0。','按机组状态选择运行荷载，\n保留同一时刻各项的方向和相位。'],
 ['高耸结构水平地震\n作用效应对照','《高耸结构设计标准》第 3.0.8 条\n风效应取 1.4 × 0.7，水平地震取 1.3。','分别对风和水平地震引起的弯矩分量\n乘 0.98 和 1.30，再逐时合成。'],
 ['本次风震时程','先作用风，在第 30 s 或 300 s 起震。','对照同一时间段的单风、单震与组合，\n观察起震时刻改变后峰值的变化。']
],38,111,[251,475,478],[58,102,105,113,100],{pt:15.5,align:['center','left','left'],pad:11});
end('使用期概率用于描述风速出现的可能性。动力计算保留原时程，设计系数另作对照。');
info('20 年内的超越概率没有包含地震同时发生的概率。0.98 和 1.30 仅用于两个水平效应的敏感性对照。完整承载力组合还有重力等作用和抗力项，机组设计还需规定工况。',[gb+'IEC 61400-1:2019 第 11.6 节。','GB 50135—2019《高耸结构设计标准》第 3.0.8 条及表 3.0.8，风力发电塔、仅计水平地震。','论文第 3.6 节、WIND_MOMENT.md。T 以年为单位。']);

create('25 m/s 风与七度设防地震组合时的法兰弯矩');
lead('25 m/s 极端湍流风，第 30 s 输入七度设防地震第 7 对记录。比较地震持续期间法兰中面的水平弯矩增量。');
{const w=e.windE;
table('法兰中面弯矩增量',[
 ['荷载取值','峰值时刻（s）','峰值（MN·m）'],
 ...[['同一时段单风','W'],['同一时段单震','E'],['风与地震按原时程同步输入','WE'],['风效应乘 0.98，水平地震效应乘 1.30','W098_E130']].map(([nm,key])=>[nm,f(w[key+'_s']),f(w[key])])
],38,161,[572,304,328],[62,68,68,68,68],{pt:16.5,align:['left','center','center'],pad:18,hot:['3,2','4,2']});
text('两项峰值之和','单风和单震峰值之和为 '+f(w.W+w.E)+' MN·m。两项不同步，合弯矩比直接相加小 '+f(w.time_loss+w.angle_loss)+' MN·m。',38,530,1204,63,17,false,'left');
end('其中 '+f(w.time_loss,2)+' MN·m 来自峰值时刻不同，另有 '+f(w.angle_loss,2)+' MN·m 来自弯矩方向不同。');
info('95.690 s 的风弯矩为 54.853 MN·m，地震弯矩为 83.113 MN·m，夹角余弦为 0.836。两者先按方向相加，再求合弯矩。最后一行改变系数后逐时重新取峰。上表均为重力平衡后的弯矩增量。',['A90_wind_eq_vectors.csv 的 W25_30_7D07 行，AW90_W25D07_exhaustive.csv。','GB 50135—2019《高耸结构设计标准》第 3.0.8 条。上述系数组合只比较水平作用效应。']);
}
create('塔顶位移最大，123.5 m 处加速度最大');
lead('八度罕遇地震第 2 对记录。纵轴为距塔底高度（m），各高程取全时程最大值。');
for(const [i,tag,txt,m,u] of [[0,'U','水平位移（m）',.45,.1],[1,'A','水平加速度（m/s²）',12,3],[2,'M','弯矩增量（MN·m）',240,60]]){
 const p=e['profiles'+tag];text('量名'+i,txt,30+413*i,151,388,42,17);
 ch(txt,'scatter',26+i*413,198,397,393,[{name:txt,values:p.map(r=>r[0]),xValues:p.map(r=>r[1]),fill:rgb[i]}],'A90_E_profiles.npz，E_8R02 记录，'+tag+'。高程取自 A90_levels.csv 和 A90_sections.csv。',{x:{min:0,max:m,majorUnit:u},y:{min:0,max:160,majorUnit:40},symbol:'circle',dot:3,line:2.2});
}
end('加速度峰值为塔顶的 3.97 倍。0.455 m 截面弯矩最大，达到 212.876 MN·m。');
info('加速度包含地面输入。把每个截面的最大值连起来比较，三个峰值各自发生在不同的时刻。','A90_E_profiles.npz、A90_levels.csv、A90_sections.csv，E_8R02。');

create('前两阶振型对塔顶位移的贡献高于对过渡段弯矩的贡献');
lead('原塔八度单震。横轴为同一地震水准下的记录编号，纵轴为前两阶在各自峰值方向的贡献占比（%）。');
for(const [i,t]of ['多遇地震','设防地震','罕遇地震'].entries()){
 text('水准'+i,t,32+i*410,146,389,47,18);
 ch(t,'scatter',23+i*410,198,400,380,[{name:'塔顶位移',xValues:[1,2,3,4,5,6,7],values:e.modeU.slice(7*i,7*i+7)},{name:'法兰中面弯矩',xValues:[1,2,3,4,5,6,7],values:e.modeM.slice(7*i,7*i+7)}],'A90_E_vector_split.csv，八度'+t+'组，横轴为记录编号，纵轴为 topU 和 MF 的 fraction_bending 列乘 100，单位 %。',{symbol:true,points:true,dot:9,x:{min:0,max:8,majorUnit:1},y:{min:-20,max:120,majorUnit:20}});
}
end('21 对地震动均有这一特征。前两阶对塔顶位移的贡献占比中位数为 99.38%，对法兰中面弯矩为 48.38%。');
info('在每个指标达到峰值的时刻，把两个方向的振型响应投影到合位移或合弯矩方向，再除以该峰值。若其余各阶起抵消作用，前两阶的占比可以超过 100%。','A90_E_vector_split.csv，八度 topU、MF。各水准内按记录号排序，投影保留正负号。');

create('过渡段弯矩比塔顶位移早 2.850 s 达到峰值');
lead('八度罕遇地震第 2 对记录。两项响应分别除以各自的峰值，横轴为地震动时间（s），纵轴为百分比。');
ch('归一化时程','scatter',31,164,778,414,[
 {name:'塔顶位移',xValues:e.curve.map(r=>r[0]),values:e.curve.map(r=>r[1])},
 {name:'法兰中面弯矩',xValues:e.curve.map(r=>r[0]),values:e.curve.map(r=>r[2])}
],'A90_E_modal_curves.csv 的 E_8R02，横轴为时间（s）。纵轴为响应模除以各自峰值再乘 100（%），曲线步长 0.025 s，保留两峰。',{x:{min:63,max:68,majorUnit:1},y:{min:0,max:110,majorUnit:20},line:2.7});
table('两个时刻的响应',[
 ['时间（s）','64.040','66.890'],
 ['位移（m）','0.241','0.408'],
 ['弯矩\n（MN·m）','65.911','50.652'],
 ['混凝土顶节\n转角差（μrad）','360.654','281.062']
],825,190,[161,125,125],[60,80,94,98],{pt:14.5,hot:['1,2','2,1','3,1'],pad:5});
end('转角差取混凝土顶节上、下缘的倾角之差。塔顶位移最大时，这一段的弯曲已经减弱。');
info('用 109.20 m 和 112.00 m 两圈外壁节点的竖向位移分别拟合截面倾角，再取两个倾角向量之差的模。它反映混凝土顶节 2.8 m 范围内的弯曲程度。',['A90_E_paired_modes.csv，E_8R02。A90_E_modal_curves.csv，绘图点保留两个极值，计算步长 0.005 s。','Pacheco 等，Wind Energy Science，2020，图 11 至 12，https://doi.org/10.5194/wes-5-983-2020。']);
create('同一时刻，塔顶位移和过渡段弯矩由不同振型主导');
lead('八度罕遇地震第 2 对记录，取弯矩最大时刻 64.040 s，将各阶响应投影到合响应方向。');
table('同刻模态贡献',[
 ['响应量','第 1 至 2 阶','第 3 至 90 阶','合计'],
 ['塔顶位移（mm）','221.90','18.69','240.59'],
 ['法兰中面弯矩（MN·m）','3.540','62.371','65.911'],
 ['混凝土顶节转角差（μrad）','19.496','341.158','360.654']
],38,161,[431,257,279,237],[63,82,82,82],{pt:17,align:['left','center','center','center'],hot:['1,1','2,2','3,2'],pad:15});
text('振型解释','第 7、10、16 阶在这一时刻合计贡献 50.274 MN·m。它们使结合部明显弯曲，塔顶侧移却较小。',38,492,1204,88,17,false,'left');
end('第 3 至 90 阶贡献了当时弯矩的 94.63%，却只贡献塔顶位移的 7.77%。');
info('弯矩随局部曲率改变。相同的塔顶振幅下，第 7 阶的过渡段弯矩约为第 1 阶的 33 倍。实际受力还取决于各阶的激振幅值和相位，贡献可以为负。',['A90_E_single_modes.csv，E_8R02 的 MF 行。A90_E_paired_modes.csv 同一时刻的两组投影。','A90_bend_modes.csv，单阶弯矩模与单阶塔顶位移模之比。FLEXURE.md。']);
create('钢塔、法兰和混凝土的应力峰值相差 0.015 s');
lead('八度罕遇地震第 2 对记录。钢塔与法兰取等效应力，混凝土取最大主应力，单位为 MPa。');
for(const [i,code,title,v,t]of [[0,'S','钢塔底节','121.916','64.050'],[1,'Fi','法兰内区','346.411','64.045'],[2,'Fo','法兰外区','141.392','64.045'],[3,'Ct','混凝土顶节','23.444','64.035']]){
 const j=i%2,r=Math.floor(i/2);
 await photo(title+'峰值时刻应力场',I+'A90_ER02_peak_'+code+'.png',23+j*625,150+r*227,377,217);
 text('区域'+i,title,402+j*625,160+r*227,205,57,16.5,true,'left');
 text('峰值'+i,v+' MPa',402+j*625,221+r*227,205,49,17.5,true,'left',blue);
 text('峰值时刻'+i,t+' s',402+j*625,276+r*227,205,46,16,false,'left');
}
end('若只读塔顶位移最大的那一帧，钢塔底节应力仅为峰值的 67.67%，混凝土顶节为 77.79%。');
info('先逐区搜索积分点和时刻，再读相同时刻的整塔响应。四张图均由 Abaqus/Viewer 显示，使用平衡应力张量与原生广义位移恢复的 90 阶动力增量。图例范围分区设置，数值取自积分点。',['solver_images/A90_ER02.json，四张 peak 图。原生地震步与恢复时程对照见 A90_ER02_exhaustive.csv。','A90_E_cases.csv 和 A90_E_triggers.csv，八度罕遇第 2 对记录。']);

create('混凝土顶节外壁转角差大于全截面转角差');
lead('取 109.2 m 和 112.0 m 两个截面。分别用内圈、外圈或整个端面的竖向位移求倾角，再取上下两端之差。');
{const z=e.turn;
table('转角差的四种取法',[
 ['取值范围','转角差（μrad）'],
 ['只取外圈',f(z.outside)],
 ['只取内圈',f(z.inside)],
 ['按整个环形截面拟合',f(z.area_fit)],
 ['按截面弯矩和抗弯刚度积分',f(z.beam)]
],38,183,[388,206],[62,76,76,76,76],{pt:16.5,align:['left','center'],pad:14,hot:['3,1','4,1']});
text('算例','八度罕遇第 2 对，弯矩峰值时刻 64.040 s',40,567,582,46,15,false,'center');
text('时程比较','弯矩积分与位移拟合的相对差异',655,171,588,54,17);
table('三类工况的相对差异',[
 ['荷载','按外圈计算','按全截面计算'],
 ['单风 3 段','27.56%','2.04%'],
 ['八度单震 21 组','27.08%','1.92%'],
 ['风震组合 378 段','27.55%','2.06%']
],657,240,[211,179,197],[65,78,78,78],{pt:15.5,hot:['1,2','2,2','3,2'],pad:6});
end('外壁和内壁的变形不同。用整个截面计算转角，与梁弯曲公式的结果更接近。');
info('左侧为沿合弯矩方向的投影，数值与前面的转角差向量长度略有差别。右侧取两条向量时程之差的二范数除以位移拟合转角的时程二范数，再取各组中位数。梁式使用混凝土弯矩，扣除筋束贡献。',['A90_compatibility.csv，R02 的 all 行。A90_E_angle.csv、A90_W11_angle.csv、A90_W25_angle.csv、A90_W50_angle.csv。','ROTATION_METHOD.md、COMPATIBILITY.md，沿高四层积分。']);}
create('378 个风震组合时段中，只有 2 个时段四处同时达峰');
lead('分别查找钢塔底节、法兰内外区、混凝土顶节的峰值。若四处读数都达到各自峰值的 99%，即可选用同一时刻的云图。');
table('四处分区同期应力',[
 ['风震组合','时段数','取塔顶位移\n最大时刻','取顶节外圈转角差\n最大时刻','能找到合适的\n单个时刻','至少需要\n两帧'],
 ...['W11','W25','W50','WE'].map((g,i)=>{let r=e.time_coverage.find(z=>z.group===g);return [['11.4 m/s 正常湍流','25 m/s 极端湍流','50 m/s 停驻极端风','三类风合计'][i],r.n,r.topU,r.C31_rotation,r.possible,r.impossible]})
],38,160,[254,124,195,253,190,188],[83,70,70,70,70],{pt:15.5,align:['left','center','center','center','center','center'],pad:9,hot:['4,2','4,3','4,4','4,5']});
text('样本','每段风分别配 63 组地震输入，取第 30 s 和第 300 s 两个起震时刻。',38,535,1204,62,17,false,'left');
end('先查各区峰值，再选云图。即使允许低估 1%，仍有 26 个组合时段需要保留两个时刻。');
info('第五列指遍历所有已计算时刻，能够找到符合条件的共同时间。塔顶和外圈转角差都可用的有 17 个，仅塔顶 1 个，仅转角差 302 个，另有 32 个需要找其他时刻。1% 只用于评价取图误差。',['A90_outcomes.csv，总应力分母，容差 1%。逐时记录见 A90_time_choices.csv。','SAME_TIME.md。每段波形多次调幅，时段数不代表独立事件数。']);
create('钢塔底节比法兰内区早 47.090 s 达到最大应力');
lead('25 m/s 极端湍流风，第 30 s 输入八度罕遇地震第 2 对记录。图中各区应力分别除以本区峰值，单位为 %。');
{const ts=e.timing;
ch('两处应力的峰值时差','scatter',24,177,699,376,['钢塔底节','法兰内区'].map((nm,k)=>({name:nm,xValues:ts.map(r=>r[0]),values:ts.map(r=>r[k+1])})),'A90_W25_30_8R02_whole.csv.gz，横轴为时间（s），纵轴为本区等效应力对本区全时段峰值之比（%）。显示每个 0.30 s 小段内两条曲线极值处的数据。',{x:{min:90,max:150,majorUnit:10},y:{min:0,max:110,majorUnit:20},line:2});
text('横轴','时间（s）',51,558,625,36,14.5,false);
table('两个时刻各区应力',[
 ['应力（MPa）','96.780 s','143.870 s'],
 ...e.stresses.map((r,k)=>[labelsR[k],...['S','Fi'].map(at=>f(e.ticks.find(q=>q.at===at&&q.region===r).same_time))])
],737,188,[198,154,155],[60,72,72,72,72],{pt:15.5,hot:['1,1','2,2','3,1','4,1'],pad:7});
end('前一时刻钢塔底节受地震影响更大，后一时刻风引起的应力使法兰内区达到峰值。');
info('钢底在较早时刻的地震项增加 70.711 MPa，风项减小 46.527 MPa。法兰内区在较晚时刻风项增加 26.540 MPa，地震项减小 9.140 MPa。按同一积分点分解，再考虑各时刻控制位置的变化。只选最合适的一帧，四区最大遗漏 2.949%，保留这两帧降至 0.013%。',['SAME_TIME.md、A90_W25_30_8R02_whole_ticks.csv、A90_phase_loss.csv。','表中全时段每 0.005 s 搜索一次，图示 90 至 150 s。两处动力应力由原生模态结果恢复。']);}
create('上次汇报第 23 页的最大应力在法兰内区');
lead('19.202 m/s 正常湍流风与原选地震动组合。取动力步 126.000 s，图示法兰等效应力。');
for(const [i,code,title]of [[0,'A100','原构造，内环厚 100 mm'],[1,'IR120','加厚构造，内环厚 120 mm']]){
 text('方案'+i,title,40+i*612,143,578,44,17.5);
 await photo('法兰全板等效应力'+i,path.resolve(legacyDir,'p23_'+code+'_C19_126_FLANGE_SOLID.png'),37+i*613,191,586,274);
}
table('内外区峰值',[
 ['法兰分区','原构造（MPa）','内环加厚后（MPa）','变化率'],
 ['内区','350.660','328.886','−6.21%'],
 ['外区','147.893','157.047','+6.19%']
],38,467,[231,330,369,274],[45,48,48],{pt:15.5,hot:['2,3'],pad:8});
end('最大应力仍在内区。原方案还改变了筋端位置和材料参数，需单独考察每项改动。');
info('这次回复对应上次会上所示的旧工况。最大值位于半径 1.728 m、方位 239.90° 的内区积分点。外区控制点半径 2.414 m、方位 79.90°。新选波的第 7 对记录与此处使用的早期记录不同。',[dec+'14:13—14:53。会后复查 P23.md 及两张原生法兰全板图。','论文图 5-8 和表 5-17。此页按旧配对方案取值。']);
create('壁厚对照以原塔的受力位置和截面尺寸为依据');
lead('上部钢塔底节与下部混凝土顶节分别加厚，保持外轮廓、过渡法兰、预应力筋和材料参数不变。');
table('两侧塔壁厚度试验',[
 ['构造','钢塔底节下缘','混凝土顶节中部','新增质量（kg）'],
 ['原塔','约 39 mm','457 mm','0'],
 ['单独加厚钢塔底节','40 mm','457 mm','671'],
 ['单独加厚混凝土顶节','约 39 mm','467 mm','564'],
 ['两侧同时加厚','40 mm','467 mm','1 235']
],38,161,[336,269,310,289],[56,62,62,62,62],{pt:16.5,hot:['2,1','3,2','4,1','4,2']});
text('抗弯截面系数','圆环截面的抗弯截面系数 W = π(R⁴ − r⁴)/(4R)。弯矩相同时，外缘名义弯曲应力为 M/W。',38,490,1204,83,17,false,'left');
end('按钢塔底节首层和混凝土顶节顶层的单元中面估算，名义弯曲应力分别下降 2.18% 和 0.53%。');
info('R 和 r 分别为外半径和内半径。外径固定时，壁厚增加使截面系数增大。选用既有试验的整数厚度。钢侧增量向上递减为零，混凝土顶节只改内壁，中部最多增加 10 mm、上下端厚度不变。计算取钢底首层和混凝土顶节顶层单元中面，不用端面的厚度直接代入。',['EXTENSION.md 取值、公式和量纲。steel90.py 与既有输入的逐节点比对。','原型壁厚 38.991 mm，采用约 39 mm 便于说明。质量按实体单元体积求和。']);

create('同一组风震荷载下，钢塔、法兰与混凝土的应力变化');
lead('原网格。25 m/s 极端湍流风，第 30 s 输入七度设防地震第 7 对记录。各区单独取峰，单位为 MPa。');
table('同一组合的应力',[
 ['构造','钢塔底节','法兰内区','法兰外区','混凝土顶节'],
 ...e.codes.map(code=>[labelQ[code],...e.stresses.map(k=>f(e.comparison[code][k]))])
],38,170,[325,219,219,219,222],[59,...e.codes.map(()=>73)],{pt:16.5,align:['left','center','center','center','center'],hot:['2,1','2,3','3,3','3,4'],pad:15});
text('实际读数','只加厚钢壁，钢塔底节的等效应力降低 2.842 MPa。只加厚混凝土，顶节主拉应力降低 0.255 MPa。',38,529,1200,71,16,false,'left');
end('两项单独改动都降低了加厚部位的应力，但法兰外区分别升高 1.007 和 0.532 MPa。');
info('各构造分别重新平衡张拉、自重并提取振型。表中钢件取等效应力，混凝土取最大主应力。各列来自同一地震持续时间段内的各自峰值，差值按未舍入值计算。法兰和混凝土高需求值属于线性分析结果。',[e.codes.map(k=>k+'_all_cases.csv').join('、')+' 的 W25_30_7D07 行。','NATIVE_PAIR.md 与 native_pair_25.csv，原生直接输入时程与模态重建的交叉核验。']);
create('两侧塔壁分别加厚后，法兰外区同一位置的应力均升高');
lead('25 m/s 极端湍流风与七度设防第 7 对地震动。各区取原塔峰值时刻，颜色表示改后减去原塔的应力差（MPa）。');
for(const [j,c,lab,reg,cap,tm] of [[0,'S90','仅加厚钢塔底节','S','钢壁等效应力','77.630'],[1,'B90','仅加厚混凝土顶节','Ct','混凝土主拉应力','77.645']]){
 const x=30+j*616;
 text('调整部位'+j,lab,x,143,586,45,18,true,'center',blue);
 for(const [i,k,h,t] of [[0,reg,cap,tm],[1,'Fo','法兰外区等效应力','77.665']]){
  const z=e.invar[c][k],y=193+i*208;
  await photo(lab+'后'+h+'的变化',path.resolve('solver_images/alterations/'+z.image),x,y,329,192);
  text('区域'+j+i,h,x+340,y+29,254,45,15.5,true,'left');
  text('积分点变化'+j+i,chg(z.difference_at_original)+' MPa',x+340,y+75,241,52,19,true,'left',z.difference_at_original>0?orange:teal);
  text('达峰'+j+i,t+' s',x+340,y+129,212,36,15,false,'left');
 }
}
end('图旁数值取原塔控制点。法兰外区其余位置有升有降，升幅最大的点不一定是应力最大的点。');
info('对各区先找到原塔峰时和控制积分点。两构造在此时刻分别恢复张拉及重力平衡应力与动力增量之和，再求等效应力或最大主应力之差。法兰外区原控制点为第 13477 号单元第 3 积分点。改后自己的峰值发生在 77.660 s 和 77.680 s，因而两处差值与各自全程搜峰的结果略有不同。',['Abaqus Viewer 2025，原塔未变形网格。各区色标按相同部位设置，蓝色表示应力减少。','SAME_POINT_MAPS.md，solver_images/alterations/maps_S90_B90.csv，prepare_delta.py、view_delta.py、check_delta.py。']);
create('两侧同时加厚后，钢底和混凝土顶节应力下降，法兰外区升高');
lead('25 m/s 极端湍流风，第 30 s 输入七度设防第 7 对地震动。颜色表示加厚前后同点同刻的应力差（MPa）。');
for (let j=0;j<4;j++){
 const k=['S','Ct','Fi','Fo'][j],r=e.invar.T90[k],x=28+j%2*616,y=160+Math.floor(j/2)*224;
 await photo('两侧同时加厚后的'+k+'应力差',path.resolve('solver_images/alterations/'+r.image),x,y,337,197);
 text('部位'+j,['钢塔底节','混凝土顶节','法兰内区','法兰外区'][j],x+353,y+25,250,42,17,true,'left');
 text('改变量'+j,chg(r.difference_at_original)+' MPa',x+353,y+75,251,50,19,true,'left',r.difference_at_original>0?orange:teal);
 text('原塔峰时'+j,['77.630 s','77.645 s','77.635 s','77.665 s'][j],x+353,y+128,232,39,15.5,false,'left');
}
end('原塔外区最大应力所在点升高 1.542 MPa，外区各点的变化从 −3.663 到 +3.378 MPa。');
info('四张图按原塔各区域峰时绘制。表外读数为原塔峰点的改变量。各区分别在未变形网格上显示，两种构造按单元和积分点对应。钢件取等效应力，混凝土取最大主应力，四图色标范围不同。同一时刻的读数不用于代替两种构造各自的最大值。',['Abaqus/Viewer 2025，直接加载时程经原生广义坐标恢复总应力后作差。','solver_images/alterations/maps_T90.csv，stored/maps_T90.zip，校验 112 512 个积分点。']);
create('36 束筋总拉力增加 0.025%，两侧单束应力相差 168 MPa');
lead('原塔，25 m/s 极端湍流风与七度设防第 7 对记录。比较法兰内区应力和筋束总拉力各自达到峰值的时刻。');
{
 text('筋应力增量','各束相对于重力平衡状态的应力增量（MPa）',33,153,630,54,16.5);
 const sets=e.tendon.pts.map((u,j)=>({name:['内区应力最大','总拉力最大'][j],values:u.map(a=>a[1]),xValues:u.map(a=>a[0]),fill:rgb[j]}));
 ch('同一时刻各束的应力增量','scatter',32,218,630,348,sets,'tendon_AW90_points.csv，Fi 与 PTmax 两时刻。',{x:{min:0,max:360,majorUnit:60},y:{min:-100,max:100,majorUnit:50},symbol:true,dot:3,line:2.1,pt:12,axpt:11.5});
 text('方位','筋束方位角（°）',33,565,630,36,14,false,'center');
 const a=e.tendon.info;
 table('周向筋束的总拉力与极端应力',[
 ['受力指标','内区应力最大','总拉力最大'],
 ['时刻（s）',...a.map(v=>f(v.time_s))],
 ['总拉力（MN）',...a.map(v=>f(v.total_MN))],
 ['单束最高（MPa）',...a.map(v=>f(v.max_MPa))],
 ['单束最低（MPa）',...a.map(v=>f(v.min_MPa))],
 ['合弯矩（MN·m）',...a.map(v=>f(v.tendon_moment_MNm))]
 ],682,182,[225,169,168],[62,64,64,64,64,64],{pt:14.5,pad:5,hot:['2,2','3,1','4,1','5,1']});
}
end('77.635 s 时，330° 处拉应力增加 85.572 MPa，对侧减少 84.969 MPa。');
info('各束始终受拉。以重力平衡末为基准，36 束的总拉力在法兰内区应力峰时只增加 12.152 kN。圆周对侧的拉力增量相互抵消，绕截面中心的弯矩同向。表内为筋束单独承担的弯矩。按原塔 378 个组合时段分别取内区峰时，单时刻各束应力极差中位数 97.794 MPa。',['TENDON_RING.md，tendon_AW90_native.csv、tendon_AW90_points.csv。各束面积 1 120 mm²，布置半径 1.75 m。','tendon_ring_checks.json，直接输入作业以 468 个存储应力读数交叉检查。']);
create('单帧读数升高 0.230 MPa，全时程峰值降低 0.127 MPa');
lead('50 m/s 停驻风，第 30 s 输入八度多遇地震第 3 对记录。两种构造的法兰外区均由同一个积分点控制。');
table('同点同刻与全时程峰值的区别',[
 ['法兰外区等效应力','各取外区峰值\n62.685 s','两塔四区最接近峰值\n108.375 s'],
 ['原塔（MPa）','112.6935','111.8718'],
 ['加厚钢塔底节（MPa）','112.5660','112.1019'],
 ['加厚后减去原塔（MPa）','−0.1274','+0.2301'],
 ['两塔四区最大低估率','1.138%','0.867%']
],38,162,[456,346,402],[78,65,65,65,65],{pt:16.5,align:['left','center','center'],pad:16,hot:['3,1','3,2']});
text('分量','108.375 s 时，原塔比峰值少 0.8217 MPa，加厚后少 0.4641 MPa。两者相差 0.3575 MPa。',38,523,1204,78,16.5,false,'left');
end('先比较两种构造各自的峰值，再用同一时刻的云图解释原因。');
info('337 个时段存在一个共同时间，使原塔和钢底加厚塔的四处应力均达到各自峰值的 99%。即使在最合适的一帧比较，外区也有 4 个时段判断反向。两种差值绝对值均超过 0.1 MPa 的有 1 个，即本例。两个时刻由同一单元同一积分点控制，差值反向主要来自风效应。',[ 'MATCHED_STRESS.md、paired_window_check.csv、matched_fields.csv、matched_parts.csv。','两模型逐个检查 21 278 个时刻。表内差值按未舍入值计算。']);
create('同一时刻的云图，能看出加厚后的应力升降吗？');
lead('原塔和钢塔底节加厚塔有 337 个组合时段能取到同一帧，使两塔四个部位的读数均达到各自峰值的 99%。');
table('读数误差对判断应力增减的影响',[
 ['比较部位','能判定降低','能判定升高','无法判定','其中升降判断相反'],
 ...e.bounds.map((r,i)=>[labelsR[i],String(r.lower),String(r.higher),String(r.includes_zero),String(r.raw_opposite)])
],38,167,[275,208,208,204,309],[59,67,67,67,67],{pt:16.5,align:['left','center','center','center','center'],pad:18,hot:['1,1','3,3','3,4']});
text('差值解释','读数之差超过较大读数的 1%，才能根据这一帧和给定误差确定峰值的升降。',38,525,1200,59,17.5,false,'left');
end('法兰外区有 310 个时段无法凭一帧判定升降，其中 4 个时段的读数差与峰值差方向相反。');
info('各行来自同一批时段，最后一列包含在无法判定的时段内。设两个构造读数为 L₀、L₁。若均达到各自峰值的 99%，峰值差就介于 L₁ − L₀ / 0.99 与 L₁ / 0.99 − L₀ 之间。区间跨零时，单帧读数无法保证方向。实际分析逐区搜索全时程峰值。',['PEAK_BOUND.md、quick_bound_summary.csv、peak_bound.py。','各计数均为时段数，反向以两差值绝对值均超过 0.0001 MPa 为条件。']);
create('钢塔底节加厚后，378 个组合时段的钢壁应力均减小');
lead('原网格。各列为加厚前后峰值差的中位数（MPa），末列为外区峰值升高的时段数与总数之比。');
table('法兰外区与两侧混凝土和钢壁的改变量',[
 ['荷载','钢塔底节','法兰内区','法兰外区','混凝土顶节','外区升高'],
 ...['wind','all_E','WE_W11','WE_W25','WE_W50','WE'].map((sub,j)=>{let q=e.grps.S90[sub];return [['单风','单震','11.4 m/s 风与地震','25 m/s 风与地震','50 m/s 风与地震','全部风震组合'][j],...e.stresses.map(k=>chg(q[k][2])),q.Fo[4]+' / '+q.Fo[0]]})
],38,160,[285,177,172,172,197,201],[60,62,62,62,62,62,62],{pt:15.5,align:['left','center','center','center','center','center'],hot:['6,1','6,3','6,5'],pad:9});
end('348 个组合时段的法兰外区应力升高，其中 310 个升幅超过 0.1 MPa。');
info('原塔和钢塔底节加厚构造分别逐区取峰。再将同一输入的两个峰值相减。0.1 MPa 用于剔除小差值。剔除罕遇第 5 对记录后，其余 360 个时段仍有 292 个升高超过 0.1 MPa。三个单风分别为额定、切出、停驻状态。',['S90_paired_groups.csv、STEEL_PAIRS.md。差值大于 0.0001 MPa 计升高。','S90_all_cases.csv、A90_all_cases.csv。各风样使用原来的湍流、偏航和控制设置。']);
create('两侧塔壁同时加厚，378 个组合时段的两侧应力均降低');
lead('原网格。各区先取每种构造的峰值，再与原塔相减。表内为同一批风震时段的差值中位数，单位为 MPa。');
table('三种局部调整的区域峰值差',[
 ['构造','钢塔底节','法兰内区','法兰外区','混凝土顶节'],
 ...e.codes.slice(1).map(k=>[labelQ[k],...e.stresses.map(r=>chg(e.grps[k].WE[r][2]))])
],38,161,[323,220,219,219,223],[62,80,80,80],{pt:16.5,pad:12,hot:['3,1','3,3','3,4']});
text('外区幅度','法兰外区的变化范围为 −0.365 至 +4.963 MPa。把 0.1 MPa 以内的变化单列后，\n有 275 个时段升高、28 个降低，另有 75 个变化较小。',38,486,1201,108,17,false,'left');
end('同时加厚后，只有 14 个时段的四处应力降幅都超过 0.1 MPa。');
info('钢件为等效应力，混凝土为最大主应力。在 378 个风震时段里，钢底至少降低 0.395 MPa，混凝土顶节至少降低 0.125 MPa。四区各取峰值时刻和位置。没有给钢件和混凝土设置人为的综合权重。',['BOTH_WALLS.md，factor_tradeoff.csv，combined、WE、0.1 MPa。','S90_paired_groups.csv、B90_paired_groups.csv、T90_paired_groups.csv，WE 行。']);
create('两侧加厚后，法兰外区在 288 个风震时段内应力升高');
lead('原网格。上下塔壁同时加厚。各列为相对原塔的峰值变化中位数（MPa），末列为外区升高数与时段总数。');
table('法兰外区与两侧混凝土和钢壁的改变量',[
 ['荷载','钢塔底节','法兰内区','法兰外区','混凝土顶节','外区升高'],
 ...['wind','all_E','WE_W11','WE_W25','WE_W50','WE'].map((sub,j)=>{let q=e.grps.T90[sub];return [['单风','单震','11.4 m/s 风与地震','25 m/s 风与地震','50 m/s 风与地震','全部风震组合'][j],...e.stresses.map(k=>chg(q[k][2])),q.Fo[4]+' / '+q.Fo[0]]})
],38,160,[285,177,172,172,197,201],[60,62,62,62,62,62,62],{pt:15.5,align:['left','center','center','center','center','center'],hot:['6,1','6,3','6,5'],pad:9});
end('法兰外区峰值差的中位数，单震为 −1.066 MPa，风震组合为 +0.896 MPa。');
info('外区升高按超过 0.0001 MPa 计。各组风的控制状态和湍流类型不同，不能由三行对照推出纯风速效应。50 m/s 组合有 67 个时段变化不超过 0.1 MPa。剔除罕遇第 5 对地震动后，剩余 360 个时段仍有 257 个外区升幅超过 0.1 MPa。',['T90_paired_groups.csv、BOTH_WALLS.md。','均为相同的 90 阶模型设置，使用各自的平衡应力和振型基底。']);
create('两处加厚的效果能否直接相加？');
lead('原网格。将钢侧和混凝土侧单独加厚的应力变化相加，与两侧同时加厚的结果对照。误差取绝对值，单位为 MPa。');
table('各区相加估计的误差',[
 ['比较部位','误差中位数','95% 分位值','最大误差','超过 0.1 MPa 的时段数'],
 ...e.stresses.map((k,i)=>{let z=e.effects[k];return [labelsR[i],...['median_abs_interaction','p95_abs_interaction','max_abs_interaction'].map(l=>f(z[l])),String(z.tenth_larger_abs_interaction)]})
],38,168,[242,202,199,202,359],[58,67,67,67,67],{pt:16.5,pad:9,hot:['3,2','3,3','3,4']});
text('出现部位','法兰外区的 38 个时段中，37 个出现最大应力点改变。\n按先查位置和先查时刻两种顺序分解，有 33 个时段都以位置改变的影响最大。',38,507,1200,100,16.5,false,'left');
end('大多数时段可以近似相加。误差较大时，先查峰值落在法兰圆周的什么位置。');
info('每种构造都取自己的峰值。用两侧同改峰值减去两项单改峰值，再加原塔峰值，得到有符号的偏差。上述 38 个时段有 33 个高估、5 个低估，两种分项路径只用于判断偏差来自何处。0.1 MPa 是报告小变化的对照值。',['MIXED_EFFECT.md，factor_summary.csv、factor_movement.csv、factor_subsets.csv。','378 个配对时段。已对 14 个地震事件分别进行逐事件剔除复查。']);
create('只加厚混凝土顶节后，法兰外区的最大应力转到对侧');
lead('原网格。11.4 m/s 正常湍流风，第 30 s 输入八度罕遇第 3 对地震动。取原塔外区峰值时刻 101.225 s。');
text('周向变化','法兰外区每 10° 范围的峰值变化（MPa）',24,151,650,50,16.5);
{
 const a=e.codes.map(k=>e.angles4[k]);
 ch('三种构造的周向峰值差','scatter',22,209,656,340,e.codes.slice(1).map((k,i)=>({name:['钢侧加厚','混凝土侧加厚','两侧加厚'][i],xValues:e.curves4[k].map(d=>d[0]),values:e.curves4[k].map((p,j)=>(+(p[1]-e.curves4.A90[j][1]).toFixed(7))),fill:rgb[i]})),'factor_arc.csv。横轴为扇区中线方位角（°），纵轴为该时刻同扇区的峰值减去原塔峰值（MPa）。各构造均查 432 个方位。',{x:{min:0,max:360,majorUnit:60},y:{min:-2,max:5,majorUnit:1},symbol:true,dot:4,line:2.25,pt:12.5});
 text('坐标说明','扇区中线方位角（°）',31,550,633,46,14.5,false);
 text('同刻比较','直径两端的等效应力（MPa）',683,151,568,50,16.5);
 table('原位置及对侧应力',[
 ['构造','原位置 289.896°','对侧 109.896°'],
 ...a.map((b,i)=>[['原塔','钢侧加厚','混凝土侧加厚','两侧加厚'][i],f(b.first_total),f(b.second_total)])
 ],687,215,[177,196,179],[54,58,58,58,58],{pt:14.5,hot:['1,1','2,1','3,2','4,1'],pad:4});
 text('原点变化','仅加厚混凝土，原位置降低 1.474 MPa，\n但对侧应力超过了原塔峰值。',685,507,568,95,15.5,false);
}
end('按两项单改结果相加，外区峰值应升高 4.173 MPa。两侧同时加厚，实际升高 2.641 MPa。');
info('选取排除罕遇第 5 对、四个模型法兰外区均未超过 315 MPa 的时段中相加误差绝对值最大的一例。101.225 s 的两点差由 +0.644 变为 −1.515 MPa，张拉贡献 −2.215 MPa。各自取峰时钢侧加厚在 101.220 s 达峰，其余在 101.225 s。相加估计比实算值大 1.532 MPa，其中位置项解释 1.515 MPa。',['factor_pair.csv、factor_stage.csv、factor_movement.csv。载荷用分量时程重建。','MIXED_EFFECT.md 列有筛选条件、时间与空间顺序核验。']);
create('钢壁加厚与混凝土壁加厚的降应力原因不同');
lead('原网格。横轴为轴力和弯矩算出的名义应力变化，纵轴为有限元应力峰值变化。每个点对应一个风震时段。');
for (const [i,key,title,x,y] of [
[0,'S','钢塔底节等效应力变化（MPa）',[-12,0,3],[-12,0,3]],
[1,'Ct','混凝土顶节主拉应力变化（MPa）',[-.25,.05,.05],[-.60,0,.15]]]){
 const xx=i*617;
 text('坐标标题'+i,title,31+xx,148,597,47,17);
 const sets=e.wall_pts[key].map((v,j)=>({name:['11.4 m/s','25 m/s','50 m/s'][j],xValues:v.map(a=>a[0]),values:v.map(a=>a[1]),fill:rgb[j]}));
 ch(title,'scatter',24+xx,201,601,352,sets,'wall_single_rows.csv，WE 分类，'+key+'。横坐标 nominal，纵坐标 change。',{x:{min:x[0],max:x[1],majorUnit:x[2]},y:{min:y[0],max:y[1],majorUnit:y[2]},symbol:true,dot:3,points:true,pt:12.5,axpt:11.5});
 text('横轴'+i,'名义应力变化（MPa）',37+xx,556,585,43,14,false,'center');
}
end('混凝土侧有 155 个时段名义应力上升，局部主拉应力峰值却下降。');
info('左图钢塔受压，以压应力幅值为正。右图混凝土以受拉为正。每个时段按加厚后减去原塔取值，大于 0.0001 MPa 计为上升。钢壁加厚后，等效应力平均下降 2.285 MPa，其中弯曲几何项贡献 −2.114 MPa。混凝土主拉应力平均下降 0.185 MPa，局部轴向应力相对名义值的偏差减少 0.178 MPa，其中张拉阶段贡献 −0.134 MPa。这些均值用于分项相加。',['WALL_MECHANICS.md，wall_single_rows.csv、wall_single_means.csv。原塔峰时、相同单元及自然坐标。','钢塔底节取钢壁截面力，混凝土顶节取混凝土截面力，均不含筋束轴力。']);
create('混凝土顶节加厚后，21 组单震的主拉应力全部下降');
lead('原网格。八度单震，横轴为地震记录编号，纵轴为加厚后的峰值减去原塔峰值（MPa）。正值表示应力升高。');
for(const [i,t]of ['多遇地震','设防地震','罕遇地震'].entries()){
 text('水准'+i,t,32+i*410,145,389,44,18);
 ch('加厚后峰值差值'+i,'scatter',23+i*410,195,400,384,[{name:'混凝土顶节',xValues:[1,2,3,4,5,6,7],values:e.deltaCt.slice(7*i,7*i+7)},{name:'法兰外区',xValues:[1,2,3,4,5,6,7],values:e.deltaFo.slice(7*i,7*i+7)}],'B90_E_effects.csv，'+t+'八度，横轴为记录编号，纵轴为 Ct 与 Fo 各自的 delta_peak（MPa）。',{symbol:true,points:true,dot:9,x:{min:0,max:8,majorUnit:1},y:{min:-2,max:1,majorUnit:.5}});
}
end('混凝土主拉应力降低 0.079 至 0.541 MPa。相邻法兰外区的应力峰值有 7 组升高、14 组降低。');
info('在原塔外区峰值时刻比较，法兰外区体积加权均值 21 组都降低。逐点重新找最大值，其中 6 组升幅超过 0.1 MPa。平均值降低不能保证每一点都改善。','B90_E_effects.csv，八度 21 对单震。混凝土用最大主应力，法兰用等效应力。');

create('混凝土顶节加厚后，法兰外区最大应力的位置改变了 180°');
lead('原网格。八度设防地震第 7 对记录，62.995 s。两处积分点距塔轴均为 2.445 m，高程均为 112.096 m。');
text('周向变化','法兰外区每 10° 范围的峰值变化（MPa）',28,160,628,49,16.5);
ch('周向外区变化','scatter',26,218,632,313,[{name:'应力变化',xValues:e.E_8D07_sectors.map(p=>p[0]),values:e.E_8D07_sectors.map(p=>p[3]),fill:blue}],'B90_E_azimuth.csv，E_8D07，横轴为扇区中线方位角（°），纵轴为 62.995 s 同扇区两模型最大值的差（MPa）。',{x:{min:0,max:360,majorUnit:60},y:{min:-2,max:1.5,majorUnit:.5},symbol:'circle',dot:6,line:2.5});
text('横坐标','扇区中线方位角（°）',38,528,607,40,14.5,false);
table('相隔 180 度两点的读数',[
 ['方位角','原塔（MPa）','加厚后（MPa）'],
 ['109.896°','315.630','314.501'],
 ['289.896°','315.151','316.179']
],683,215,[165,183,210],[61,84,84],{pt:15.5,hot:['1,1','2,2'],pad:6});
text('差值','原最大点降低 1.129 MPa，\n对侧升高 1.027 MPa。',686,461,553,104,17,false,'center');
end('只复查原最大点，会得出应力下降的结论。沿整圈重查，外区峰值实际升高 0.549 MPa。');
info('本页为顶节沿周向、径向、竖向划分 48、2、4 个单元的结果。原塔两点只差 0.479 MPa。加厚后，一侧降低，另一侧升高，改变了两处的先后次序。图中横轴取扇区中线，右表取真实积分点角度。沿全圆周复查才能识别这种转移。',['B90_E_rival_points.csv，E_8D07，单元 13674 和 13782 的第 6 积分点。B90_E_azimuth.csv，同一时刻按 10° 分区。','方位角从全局 +X 向 +Z 量取。']);

create('法兰两侧的应力为什么一升一降？');
lead('原网格。八度设防第 7 对，62.995 s。左图为顶节加厚后减原塔的法兰外区等效应力（MPa）。');
await photo('混凝土顶节中部加厚 10 mm，法兰外区改后减原塔的等效应力',I+'ring/8D07_change_outer.png',29,170,500,330);
text('应力差解释','蓝色表示降低，黄色和红色表示升高',30,512,500,50,15.5);
table('两个位置对照',[
 ['应力分量（MPa）','109.896°','289.896°'],
 ['原塔地震引起的竖向应力','+178.311','−177.838'],
 ['加厚前张拉引起的径向应力','−22.628','−22.628'],
 ['加厚后张拉引起的径向应力','−21.732','−21.732'],
 ['总等效应力的变化','−1.129','+1.027']
],548,173,[368,162,164],[57,72,72,72,72],{pt:14.5,align:['left','center','center'],pad:10,hot:['4,1','4,2']});
end('张拉使两侧的径向应力发生相同变化。地震弯曲使一侧受拉、另一侧受压，两侧合成应力随之反向变化。');
info('表中前几行用来说明方向。精确计算包括六个分量。把两点等效应力之差的变化分解为张拉、重力和动力三项，结果为 −2.217、+0.027、+0.034 MPa，合计 −2.156 MPa。Abaqus/Viewer 图由原生模态场恢复，数值取积分点。',['AB90_points.csv、AB90_gap.csv、OPPOSITE.md。','solver_images/ring/8D07_change_outer.png。俯视图中 +X 向右，+Z 向下。']);
create('峰值位置不变时，应力方向的变化也能使峰值升高');
lead('原网格。八度罕遇地震第 3 对记录，54.550 s。法兰外区同一积分点，方位角 319.896°。');
table('同点张量分解',[
 ['指标','原塔','混凝土顶节加厚后'],
 ['预应力与重力平衡后的等效应力（MPa）','64.903','64.764'],
 ['动力增量的等效应力（MPa）','142.989','142.938'],
 ['平衡与动力偏应力的夹角余弦','0.442','0.458'],
 ['合成后的等效应力（MPa）','181.300','181.973']
],38,156,[595,260,349],[55,68,68,68,68],{pt:16.5,align:['left','center','center'],hot:['3,2','4,2'],pad:15});
text('应力组合','加厚后，两项等效应力各自减小。两组偏应力的方向更接近，合成等效应力中的交叉项随之增大。',38,512,1204,77,17,false,'left');
end('方向变化使合成应力增加 0.820 MPa，超过两项幅值减小的影响，最终增加 0.673 MPa。');
info('按等效应力的平方展开，合成值的平方等于两项幅值的平方和加上两倍幅值乘积与夹角余弦的乘积。用两次合成值之和作分母，交叉项再按幅值乘积和余弦变化对称分解。这里的方向指偏应力张量的内积方向。',['B90_E_terms.csv 的 E_8R03 外区行，方向项 +0.819979 MPa、幅值相关三项合计 −0.147427 MPa，净变化 +0.672552 MPa。','B90_E_rival_points.csv，单元 13584 的第 4 积分点。']);

create('混凝土顶节同一小块区域，峰值点和平均值相差多少？');
lead('八度罕遇第 2 对地震动。取混凝土顶节最上方 0.70 m，沿圆周每 7.5° 划分一区，计算外半壁的平均轴向应力。');
{
 const tags=['A90','RA9','IA9'];
 table('顶节峰值点与区域平均',[
  ['顶节单元与网格','峰值点高程\n（m）','最大主应力\n（MPa）','同点轴向应力\n（MPa）','同区轴向均值\n（MPa）','点值与均值之差\n（MPa）'],
  ...tags.map((k,i)=>{const a=e.local[k];return [['原网格，减缩积分','细网格，减缩积分','细网格，非协调单元'][i],f(a.y),f(a.principal),f(a.axial),f(a.sector_at_peak),f(a.point_vs_sector)]})
 ],38,160,[270,155,181,190,192,216],[80,79,79,79],{pt:15.5,pad:8,hot:['2,3','2,4','2,5','3,5']});
 text('分区','原网格每区只有 1 个积分点。加密后，采用减缩积分时有 4 个，采用非协调单元时有 32 个。\n细网格减缩积分的 9.741 MPa 差值中，张拉贡献 +3.405，重力 −0.593，地震 +6.929 MPa。',39,500,1202,106,16,false,'left');
}
end('原网格不能分辨区内应力的变化。峰值点离法兰更近时，仍要同时检查周围混凝土的受力。');
info('表中每行均取本模型顶节最大主应力所在时刻和所在分区。前两行在 64.035 s，第三行在 64.040 s。最后一列用同一点的轴向应力减去同区按体积加权的轴向应力，避免将最大主应力与轴向应力混为一谈。网格加密后采用 C3D8R、C3D8I 两种八节点单元。',['A90_point_terms.csv、RA9_point_terms.csv、IA9_point_terms.csv，R02 行。','peak_sector.py 与对应的 parent_points.csv。']);

create('顶节加厚后，混凝土受拉减小，法兰峰值对网格更敏感');
lead('八度单震 21 组。混凝土顶节中部由 457 mm 加至 467 mm，法兰网格不变。表列改后减原塔的峰值差中位数。');
{
const zz=e.grid;
table('三套网格的加厚效果',[
 ['混凝土顶节网格','主拉应力\n（MPa）','分区轴向均值\n（MPa）','法兰外区\n（MPa）','外区升高\n组数','控制点转至\n对侧的组数'],
 ...zz.map((k,i)=>{let s=k.stats;return [['原网格，减缩积分','细网格，减缩积分','细网格，非协调单元'][i],chg(s.Ct_diff.median),chg(s.C22avg_diff.median),chg(s.Fo_diff.median),String(s.Fo_diff.up),String(s.peak_at_opposite.up)]})
],38,165,[285,173,197,191,150,208],[83,82,82,82],{pt:15.5,pad:7,hot:['1,4','2,4','3,4']});
text('模型差异','混凝土顶节周向均为 48 等分。沿壁厚从 2 层加密到 4 层，沿高度从 4 层加密到 8 层。\n每套网格都单独计算原塔和加厚塔的张拉、重力平衡、振型和地震响应。',39,508,1200,96,16,false,'left');
}
end('两种细网格下，法兰内区应力均有 21 组升高，其中分别有 6 组和 5 组增幅超过 0.1 MPa。');
info('主拉应力为顶节最大主应力。分区轴向均值指外半壁小区的平均轴向应力再沿时空取峰。每套网格对应 21 对相同输入，表列各组改变量的中位数。转至对侧指实际最大值出现在原峰值积分点的对径积分点。',['grid_pairs.csv、grid_summary.csv、grid_comparison.csv。','三种网格按相同输入记录编号逐一核对。']);

create('混凝土顶节加厚后，外壁受拉为什么减小？');
lead('八度 21 组单震。固定原塔外半壁受拉最强的区域和时刻，比较顶节中部加厚 10 mm 后的轴向应力。');
{
 table('轴向应力的变化来源',[
 ['混凝土顶节单元','轴力和弯矩引起的\n应力变化（MPa）','局部应力变化\n（MPa）','其中张拉阶段的\n局部变化（MPa）'],
 ...e.grid.slice(1).map((u,i)=>[[ '细网格，减缩积分','细网格，非协调单元'][i],...['zone_outer_fit_total','zone_outer_loc_total','zone_outer_loc_PT'].map(z=>chg(u.stats[z].mean))])
 ],38,173,[300,320,276,308],[86,88,88],{pt:16,pad:13,hot:['1,3','2,3']});
 text('分析方法','按每一截面的轴力和双向弯矩计算名义应力，用有限元轴向应力减去名义应力，得到局部应力。\n表内为 21 组应力变化的平均值，最后一列是第三列的一部分。',39,462,1200,114,16,false,'left');
}
end('局部轴向应力降幅的 78% 来自张拉后预压分布的改变。');
info('在相同位置与时刻比较轴向应力，按面积加权拟合常量和两个水平坐标的一次项，拟合场具有同样的轴力和双向弯矩。余量在截面内自平衡。按21组平均改变量之比，张拉阶段约占局部项的78%。本页适用于该代表区域，不能将它当作整个塔筒或主拉峰值的降幅。',['grid_summary.csv、grid_pairs.csv、R90_zone.csv、I90_zone.csv。','按单次地震记录配对，原塔与加厚塔采用同一套单元。']);
create('加厚后法兰原峰值处的应力下降，对侧应力上升');
lead('八度设防第 7 对地震动，62.995 s。混凝土顶节加厚后减原塔的法兰等效应力，三张图使用同一色标（MPa）。');
for (const [i,k] of ['A90','RA9','IA9'].entries()){
 const a=e.gridmaps[k],x=23+i*412;
 text('离散'+i,['原网格，减缩积分','细网格，减缩积分','细网格，非协调单元'][i],x,160,409,47,16.5);
 await photo('外区同一时刻的应力变化'+i,I+'grid/'+a.image,x,217,410,239);
 text('同点同刻'+i,'原位置　'+chg(a.first)+' MPa\n直径对侧　'+chg(a.opposite)+' MPa',x,476,408,110,16,false);
}
end('选取原塔外区最大应力处（109.896°）和直径对侧（289.896°），两处距塔轴均为 2.445 m。');
info('这里固定原网格原塔的峰时和控制点。正值表示改后应力升高，负值表示降低。两点高程 112.096 m，半径 2.445 m。图中为积分点差值场在未变形网格上的显示，数字按未平均的积分点读取。各网格全时段对照另列。',['Abaqus/Viewer 2025，solver_images/grid/D07_audit.csv。','六套构造原生振型及重力平衡末应力与地震响应重建。']);

create('预应力张拉对法兰两侧应力差的影响');
lead('八度设防第 7 对地震动，62.995 s。用 109.896° 处的法兰等效应力减去对侧的值，单位为 MPa。');
{
 const keys=[['A90','B90'],['RA9','RB9'],['IA9','IB9']];
 table('对径两点的应力差',[
 ['混凝土顶节网格','原塔\n两点差','加厚塔\n两点差','张拉引起的\n差值变化','重力引起的\n差值变化','地震引起的\n差值变化'],
 ...keys.map(([a,b],i)=>{const u=e.sameGrid[a],v=e.sameGrid[b],w=e.gridwall[e.grid[i].pair];
 return [['原网格，减缩积分','细网格，减缩积分','细网格，非协调单元'][i],chg(u.gap),chg(v.gap),...(i===0?['—','—','—']:[chg(w.initial_change),chg(w.gravity_change),chg(w.seismic_change)])]})
 ],38,154,[282,178,180,187,184,193],[88,82,82,82],{pt:15,pad:7,hot:['1,2','2,3','3,3']});
 text('网格与峰值','后三列只比较原塔。与原网格相比，细网格两点的应力差分别增大 47.543、48.823 MPa。\n加厚后对侧应力也升高，但两侧相差仍超过 46 MPa。',39,506,1201,96,16,false,'left');
}
end('加密网格后，两个位置的应力差增大。增量中约 95% 来自张拉阶段。');
info('应力差的改变量按总偏应力和投影，分解为张拉、重力和地震贡献，三项加和等于原塔的网格间变化。张拉所占比例分别为 45.463/47.543 和 46.208/48.823。同一时刻的空间比较与各自跨时间的峰值分开读取。',['common_grid_states.csv、common_grid_contrast.csv、common_grid_components.csv。','check_common_grid.py 用导出分量另行复算。']);
create('钢混界面的绑定方式对局部应力有多大影响？');
lead('八度设防第 7 对地震动。保留原网格、材料、荷载和预应力，只交换 112 m 处法兰底面与混凝土顶面的主从关系。');
{
 let m=e.roles,dy=e.effect;
 table('两种绑定面设置的对比',[
  ['绑定约束的主面','构造','弯矩峰值\n（MN·m）','钢塔底节\n（MPa）','法兰内区\n（MPa）','法兰外区\n（MPa）','混凝土顶节\n（MPa）'],
  ...['A90','B90','UA9','UB9'].map((c,i)=>[i<2?'法兰底面':'混凝土顶面',i%2?'顶节加厚':'原塔',...['M','S','Fi','Fo','Ct'].map(t=>f(m[c][t]))])
 ],38,155,[220,154,168,163,163,163,173],[79,65,65,65,65],{pt:15.5,pad:8,hot:['1,5','2,5','3,5','4,5']});
 text('加厚前后','单独加厚混凝土顶节，外区峰值的变化由 '+chg(dy.A90_B90.Fo)+' MPa 变为 '+chg(dy.UA9_UB9.Fo)+' MPa。\n在 62.995 s，原塔外区同一对位置的应力差由 '+f(m.A90.gap)+' MPa 变为 '+f(m.UA9.gap)+' MPa。',38,515,1203,88,16,false,'left');
}
end('两种设置下原塔弯矩峰值仅相差 0.012%，法兰外区的峰值却相差 7.523 MPa。');
info('主从面指 Abaqus 将一侧节点的运动与另一侧表面的插值相连。这里一直保持绑定。表列同一个地震输入下各区域的独立峰值。两套原设置由脉冲响应重建，互换后用同一条记录直接输入。第二组是为了检查数值敏感性，不能据此反推真实承托状态。',['order_readings.csv、order_summary.csv、order_sections.csv、order_verify.json。','Abaqus 2025 文档，Mesh Tie Constraints，选择主从面。','UA9_run.json、UB9_run.json。']);
create('钢塔底节加厚能降低钢壁应力，提高屈服强度则增加裕度');
lead('既有单项对照采用 11.4 m/s 正常湍流风和七度设防第 5 对地震动。表中为各区峰值的变化率。');
table('单一变量对照',[
 ['单项改动','钢塔底节','法兰内区','法兰外区','混凝土顶节受拉'],
 ['钢塔下缘壁厚约 39 增至 40 mm','−1.485%','−0.075%','+0.293%','−0.087%'],
 ['钢板屈服强度 345 增至 400 MPa','0','0','0','0'],
 ['混凝土中部壁厚 457 增至 467 mm','−0.025%','+0.033%','+0.355%','−0.679%'],
 ['混凝土弹性模量 36.5 增至 37 GPa','+0.038%','−0.039%','−0.037%','+0.160%']
],38,158,[444,164,166,166,264],[59,76,76,76,76],{pt:15,align:['left','center','center','center','center'],hot:['1,1','3,4'],pad:9});
text('换材对照','提高钢板屈服强度前后，钢底峰值均为 132.161 MPa，占屈服强度的比例从 38.31% 降至 33.04%。',38,537,1204,67,16.5,false,'left');
end('单独加厚钢壁或混凝土壁，都减轻了本侧受力，法兰外区的应力却有所升高。');
info('这是会前的同荷载单因素试验。单独改变钢材屈服参数时弹性模量不变，钢底初态未出现塑性。混凝土换用 C70 的弹性模量只反映弹性刚度变化。各项为原试验保存帧内的峰值。',['学位论文讨论稿第 5.4.7 节，表 5-17。六层法兰的旧配对结果，取 30 至 134.995 s，421 帧。','钢板强度参数对应原模型输入和 Q420N 参照档。混凝土分别采用 C65 和 C70 的弹性模量。']);

create('112 m 的钢混承托面与 109.2 m 的混凝土水平缝');
lead('两处分别建立可分离接触模型。左为预应力张拉完成时的法兰剖面，右为同一时刻的承托面开距。');
await photo('预压后法兰与混凝土接触剖面，实际变形倍率 1',workspaceDir+'/art/section_020.png',30,154,608,276);
await photo('预应力平衡末法兰承托面的实际开距',workspaceDir+'/art/FLANGE_COPEN_020.png',651,154,594,276);
text('变形说明','竖向位移（m），变形倍率 1',31,433,602,51,16);
text('开距说明','法兰承托面开距（m）',653,433,586,51,16);
text('112 m','112 m 处，预应力筋作用线在承托内缘以内 235 mm。张拉后，法兰外缘的最大开距为 16.812 mm。',38,498,1204,89,16.5,false,'left');
end('109.2 m 处，70 m/s 稳态风加载结束时，144 个节点中有 91 个同时满足开距为正、接触压力为零。');
info('先说明这是两个独立的接触对照。左图为弹塑性大变形的预压算例，此时尚无风或地震。16.812 mm 为模型中外缘读数，四组共同有效节点上为 15.177 mm。水平缝的 91 个节点不能解释为钢混面开裂。承托范围和传力细节需与构造资料相核。',['论文第 5.6 节，图 5-20、图 5-21 及表 5-27。','112 m 接触复核，finite 模型 PT_BALANCE 第 20 帧。section_020.png、FLANGE_COPEN_020.png、section.json 及 views.json。']);

create('两项研究结果与已有工作的区别');
table('研究基础和本文结果',[
 ['研究内容','已有工作','本文的计算结果'],
 ['整塔振动与\n结合部受力','Pacheco 等（2020）用转角和应变估算塔筒弯矩。','对同一时刻的位移和弯矩作振型分解。前两阶主要贡献塔顶位移，其余各阶在过渡段可产生较大弯矩。比较两端转角差与四区应力，确定只看一个时刻会漏掉多少应力。'],
 ['塔壁调整与\n相邻法兰受力','邢国华等（2025）识别了风震作用下的薄弱塔段，并比较了超高性能混凝土替换方案。','混凝土顶节加厚后，局部拉应力减小主要源于预压分布改变。两种细网格下，法兰外区峰值下降，内区略有上升。原网格的两次峰位对调在细网格上消失。']
],38,125,[204,379,621],[59,205,205],{pt:16.5,align:['center','left','left'],pad:17});
end('第四章确定需要保留的受力时刻，第五章沿整圈检查改动后最大应力的位置和大小。');
info('两项成果都以具体塔型、模型和荷载为前提。前一项给出峰值时段与同刻受力的区别，后一项比较两个测区的局部应力变化。已有论文做过风震响应和材料对照，这些计算步骤本身不主张首创。',['Pacheco 等，Wind Energy Science，2020，5，983–996，https://doi.org/10.5194/wes-5-983-2020。','邢国华等，东南大学学报，2025，55（3），716–725，https://doi.org/10.3969/j.issn.1001-0505.2025.03.011。','PRIOR_ART.md、FLEXURE.md、B90_E_effects.csv、B90_E_terms.csv、B90_E_rival_points.csv。']);
create('本次会议拟确定的论文安排');
table('拟请老师讨论的事项',[
 ['讨论事项','建议处理方式'],
 ['论文框架','沿用现题和六章结构。第四章沿塔高分析整体动力响应，\n第五章研究过渡段传力和构造改进。'],
 ['技术路线','先确定整塔控制截面和时刻，再查钢塔、法兰和混凝土的峰值。\n改动构造后，用相同的三类荷载逐一对照。'],
 ['方法与工程资料','动力时程采用预应力平衡后的线性模态分析，接触单独计算。\n需要核实机位长周期反应谱、法兰支承范围和预应力筋端部构造。']
],38,109,[275,929],[56,103,104,107],{pt:16.5,align:['center','left'],pad:20});
text('计划标题','会后改稿计划',39,510,1200,51,18,true,'left',blue);
text('计划内容','1 月 4 日至 7 日完成荷载取值与整塔响应两章修改，8 日至 14 日完成结合部对照与方案比较，\n15 日至 18 日统一摘要、结论、图表和引文。',39,565,1202,108,17,false,'left');
info('想请两位老师就题目范围、第四章和第五章的衔接、接触模型能否取得实物构造依据提出意见。以上为我的工作节点，待会后按意见调整。',[dec+'26:55—31:08、1:33:26—1:34:44。','DEC29.md 的会后回复和分章计划。']);

await close();
