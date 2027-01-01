import fs from 'node:fs/promises';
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
const FINAL_PPTX=path.join(workspaceDir,'release',out+'.pptx'), R=workspaceDir+'/reference/',F=path.resolve('../V33_1/source/figures')+'/',I=path.resolve('solver_images')+'/';
await fs.mkdir(stagingDir,{recursive:true});
await fs.mkdir(path.dirname(FINAL_PPTX),{recursive:true});
const loadJSON=async n=>JSON.parse(await fs.readFile(path.join(workspaceDir,'data',n+'.json'),'utf8'));
const e=await loadJSON('evidence');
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
const cuesRoot='1 月 3 日讨论材料，计算表和原图见随附论文档案。';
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

await cover();
create('12 月 29 日讨论的问题与复核结果');
table('上次提问与会后工作',[
 ['上次讨论的问题','本次复核结果'],
 ['第 23 页最大应力在哪一侧？','原法兰与加厚法兰均在内区达到最大应力。\n内区峰值降低 6.21%，外区峰值升高 6.19%。'],
 ['50 和 56 m/s 分别是什么风？','50 m/s 是 50 年一遇的湍流极端风参考值。\n56 m/s 是 1 年一遇的稳态极端风速。'],
 ['沿塔高哪一处响应最大？','八度 21 组单震中，最大水平加速度有 15 组在 123.5 m，\n另有 5 组在 135 m、1 组在 112.1 m。'],
 ['怎样判断改动是否有效？','固定荷载和法兰构造，分别调整上下塔壁厚度。\n比较钢塔底节、法兰内外区和混凝土顶节的应力。']
],38,112,[405,799],[65,119,119,119,119],{pt:17,align:['left','left'],pad:20});
info('上次图中法兰全板峰值下降，但要知道危险位置是否转移，必须把内、外区分开查。今天先回答峰值在哪里，再说明为什么会变。',[dec+'14:13—14:53、18:25—20:12、23:01—26:53。','第 23 页复核表 P23.md。A90_E_cases.csv，八度单震记录的 Amax_mps2_h 列。',gb+'第 6.3.3.2 节。']);
create('论文框架');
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
 ['沿高定位','从塔底到塔顶查位移、加速度、轴力和弯矩。\n再逐时查钢塔、法兰和混凝土的应力峰值。'],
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
lead('风速取轮毂高度的参考值。按《风力发电机组 设计要求》采用Ⅰ类机组的极端风模型。');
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

create('同步输入得到的弯矩比两项峰值之和小 60.91 MN·m');
lead('混凝土顶节中部加厚 10 mm，25 m/s 极端湍流风，30 s 时输入七度设防地震第 7 对记录。');
table('112.05 m 处的水平合弯矩增量',[
 ['法兰中面弯矩增量','峰值时刻（s）','峰值（MN·m）'],
 ['同一时段的单风','91.870','101.178'],
 ['同一时段的单震','61.750','92.281'],
 ['同步输入风和地震','95.695','132.551'],
 ['风效应乘 0.98，水平地震效应乘 1.30','95.710','156.149']
],38,161,[572,304,328],[62,68,68,68,68],{pt:16.5,align:['left','center','center'],pad:18,hot:['3,2','4,2']});
text('错峰差额','单风与单震峰值之和为 193.459 MN·m。两项在不同时刻达到峰值，少了 55.32 MN·m。',38,530,1204,63,17,false,'left');
end('95.695 s 时，两项弯矩的方向也不同，合成弯矩又减少 5.59 MN·m。');
info('取起震后同一时间窗。同步峰值时两项弯矩的模分别为 54.774 和 83.369 MN·m，两向量夹角余弦为 0.834。1.30 与 0.98 的对照逐时重新取峰。',['B90_wind_eq_vectors.csv 的 W25_30_7D07 行。B90_W25D07_exhaustive.csv 为逐时复核。','WIND_MOMENT.md。所列弯矩均为重力平衡后增量，四舍五入前求差。']);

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

create('按转角差选时刻，62 组风震组合的局部应力低估超过 1%');
lead('混凝土顶节中部加厚 10 mm。统计指定时刻的读数与各自峰值相差不超过 1% 的工况数。');
table('同一时刻的重合程度',[
 ['工况','按哪一项选时刻','法兰中面弯矩','四区应力均满足'],
 ['八度单震 21 组','塔顶位移最大','1 / 21','1 / 21'],
 ['八度单震 21 组','混凝土顶节转角差最大','21 / 21','13 / 21'],
 ['风震组合 378 组','塔顶位移最大','24 / 378','19 / 378'],
 ['风震组合 378 组','混凝土顶节转角差最大','378 / 378','316 / 378']
],38,164,[262,361,266,315],[65,78,78,78,78],{pt:16.5,hot:['2,2','4,2'],pad:10});
text('仿真例外','50 m/s 风与七度设防第 7 对地震动组合时，按转角差取值，钢塔底节应力比峰值低 11.33%。',38,550,1204,60,16,false,'left');
end('用转角差可以找到接近峰值的弯矩。钢塔、法兰内外区和混凝土仍需分别取峰。');
info('转角差取混凝土顶节上下缘两圈拟合后的向量差。378 组由 3 个风样、2 个起震时刻和 63 组输入组成，含同一波形调幅。判定按区域总应力计算，1% 用于比较取样遗漏。',[ 'B90_E_rotation.csv，B90_W11_rotation.csv、B90_W25_rotation.csv、B90_W50_rotation.csv。筛选类别 E 与 WE 的 ring_time 和 top_time 行。','四区应力按各时刻各区域的最大值评价。例外取 30 s 起震。']);

create('上次汇报第 23 页的最大应力在法兰内区');
lead('19.202 m/s 正常湍流风与原选地震动组合。取动力步 126.000 s，图示法兰等效应力。');
for(const [i,code,title]of [[0,'A100','原构造，内环厚 100 mm'],[1,'IR120','加厚构造，内环厚 120 mm']]){
 text('方案'+i,title,40+i*612,143,578,44,17.5);
 await photo('法兰全板等效应力'+i,path.resolve('../p23_'+code+'_C19_126_FLANGE_SOLID.png'),37+i*613,191,586,274);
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
create('混凝土顶节加厚后，21 组单震的主拉应力全部下降');
lead('八度单震，横轴为地震记录编号，纵轴为加厚后的峰值减去原塔峰值（MPa）。正值表示应力升高。');
for(const [i,t]of ['多遇地震','设防地震','罕遇地震'].entries()){
 text('水准'+i,t,32+i*410,145,389,44,18);
 ch('加厚后峰值差值'+i,'scatter',23+i*410,195,400,384,[{name:'混凝土顶节',xValues:[1,2,3,4,5,6,7],values:e.deltaCt.slice(7*i,7*i+7)},{name:'法兰外区',xValues:[1,2,3,4,5,6,7],values:e.deltaFo.slice(7*i,7*i+7)}],'B90_E_effects.csv，'+t+'八度，横轴为记录编号，纵轴为 Ct 与 Fo 各自的 delta_peak（MPa）。',{symbol:true,points:true,dot:9,x:{min:0,max:8,majorUnit:1},y:{min:-2,max:1,majorUnit:.5}});
}
end('混凝土主拉应力降低 0.079 至 0.541 MPa。相邻法兰外区的应力峰值有 7 组升高、14 组降低。');
info('在原塔外区峰值时刻比较，法兰外区体积加权均值 21 组都降低。逐点重新找最大值，其中 6 组升幅超过 0.1 MPa。平均值降低不能保证每一点都改善。','B90_E_effects.csv，八度 21 对单震。混凝土用最大主应力，法兰用等效应力。');
create('混凝土加厚后，法兰外区的最大应力移到对侧');
lead('八度设防地震第 7 对记录，62.995 s。两处积分点距塔轴均为 2.445 m，高程均为 112.096 m。');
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
info('原塔两处只差 0.479 MPa。加厚后，一侧降低，另一侧升高，改变了两处的先后次序。图中横轴取扇区中线，右表取真实积分点角度。沿全圆周复查才能识别这种转移。',['B90_E_rival_points.csv，E_8D07，单元 13674 和 13782 的第 6 积分点。B90_E_azimuth.csv，同一时刻按 10° 分区。','方位角从全局 +X 向 +Z 量取。']);
create('峰值位置不变时，应力方向的变化也能使峰值升高');
lead('八度罕遇地震第 3 对记录，54.550 s。法兰外区同一积分点，方位角 319.896°。');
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
 ['塔壁调整与\n相邻法兰受力','邢国华等（2025）识别了风震作用下的薄弱塔段，并比较了超高性能混凝土替换方案。','保持法兰不变，比较相邻塔壁加厚前后的整圈应力。混凝土减拉时，外区应力仍可能升高。两种情形分别来自同一位置的应力方向变化和最大应力点向对侧转移。']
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
