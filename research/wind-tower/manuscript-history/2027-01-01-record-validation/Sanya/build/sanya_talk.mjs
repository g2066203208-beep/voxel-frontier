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
const e=await loadJSON('talk_data');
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
 ['怎样判断改动是否有效？','在同一荷载下，分别加厚钢塔底节和混凝土顶节。\n比较钢塔底节、法兰内外区和混凝土顶节的应力。']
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

create('三段风、九类地震及两种起震时间');
table('三类荷载的取值及方法',[
 ['荷载','取值','计算方法'],
 ['单风','11.4 m/s 正常湍流风\n25 m/s 极端湍流风\n50 m/s 停驻湍流极端风','前两段为运行风，第三段为停驻风。\n各取约 600 s 的风荷载时程。'],
 ['单震','六、七、八度\n多遇、设防、罕遇','每个地震水准取 7 对双水平记录，\n按三档强度调幅，共 63 组输入。'],
 ['风震组合','风开始后第 30 s 或 300 s 起震，\n保留风与地震各自的方向和相位。','逐时计算弯矩和应力，分别查找峰值。\n三段风各有 126 个组合时段。'],
 ['设计系数对照','《高耸结构设计标准》第 3.0.8 条\n风效应乘 1.4 × 0.7，水平地震乘 1.3。','对两个水平方向的弯矩分量分别乘系数，\n再按时间合成。']
],38,109,[187,503,514],[56,123,110,113,117],{pt:15.5,align:['left','left','left'],pad:10});
end('各构造先用直接输入的算例核对时程重建，再用同一批风和地震比较应力变化。');
info('三段风用于比较不同机组状态。风模型按《风力发电机组 设计要求》，正常与极端湍流及极端风速模型分别对应 NTM、ETM、EWM。地震输入共 21 对、14 个事件。长周期谱的固定方向复核中，九类有五类超过本研究采用的 20% 偏差线，均作为研究输入。重现期描述超越概率，分项系数用于设计效应对照。 20 年内至少一次超过 5 年一遇和 10 年一遇风速的概率分别为 98.85% 和 87.84%。',[gb+'GB 50135—2019《高耸结构设计标准》表 3.0.8，风力发电塔，仅计水平地震作用。','PROTOCOL.md、WIND_MOMENT.md。']);

create('原塔风震组合弯矩峰值为 132.425 MN·m');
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

create('378 个风震组合时段中，只有 2 个时段四处同时达峰');
lead('分别查找钢塔底节、法兰内外区、混凝土顶节的峰值。若四处读数都达到各自峰值的 99%，即可选用同一时刻的云图。');
table('四处分区同期应力',[
 ['风震组合','时段数','取塔顶位移\n最大时刻','取顶节外圈转角差\n最大时刻','能找到合适的\n单个时刻','至少需要\n两帧'],
 ...['W11','W25','W50','WE'].map((g,i)=>{let r=e.time_coverage.find(z=>z.group===g);return [['11.4 m/s 正常湍流','25 m/s 极端湍流','50 m/s 停驻极端风','三类风合计'][i],r.n,r.topU,r.C31_rotation,r.possible,r.impossible]})
],38,160,[254,124,195,253,190,188],[83,70,70,70,70],{pt:15.5,align:['left','center','center','center','center','center'],pad:9,hot:['4,2','4,3','4,4','4,5']});
text('样本','每段风分别配 63 组地震输入，取第 30 s 和第 300 s 两个起震时刻。',38,535,1204,62,17,false,'left');
end('先查各区峰值，再选云图。即使允许低估 1%，仍有 26 个组合时段需要保留两个时刻。');
info('第五列指遍历所有已计算时刻，能够找到符合条件的共同时间。塔顶和外圈转角差都可用的有 17 个，仅塔顶 1 个，仅转角差 302 个，另有 32 个需要找其他时刻。1% 只用于评价取图误差。',['A90_outcomes.csv，总应力分母，容差 1%。逐时记录见 A90_time_choices.csv。','SAME_TIME.md。每段波形多次调幅，时段数不代表独立事件数。']);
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

create('单独加厚一侧塔壁，另一侧与法兰怎样变化？');
lead('采用同一段风和地震输入，分别计算改前与改后的峰值。表列配对差中位数，单位为 MPa。');
table('增厚方案在三类荷载下的比较',[
 ['调整部位','荷载','钢塔底节','法兰内区','法兰外区','混凝土顶节'],
 ...['S90','B90'].flatMap(code=>['wind','all_E','WE'].map((sub,j)=>[code==='S90'?'钢壁下缘增至 40 mm':'混凝土中部增加 10 mm',['单风 3 段','单震 63 组','风震 378 段'][j],...e.stresses.map(k=>chg(e.grps[code][sub][k][2]))]))
],38,154,[285,178,183,178,178,202],[58,62,62,62,62,62,62],{pt:15.5,hot:['3,2','3,4','6,4','6,5'],pad:8});
end('378 个风震时段中，加厚钢壁后有 348 个法兰外区峰值升高，加厚混凝土壁后有 233 个升高。');
info('钢塔底节下缘由约 39 mm 增至 40 mm，上缘保持 38 mm。混凝土顶节中部由 457 mm 增至 467 mm，两端不变。两项分别增加 671 kg 钢材和 564 kg 混凝土。表内钢件为等效应力，混凝土为最大主应力。各峰值按对应时程单独搜索，正值表示应力上升。若只计增幅超过 0.1 MPa 的时段，分别为 310 和 222 个。',['S90_paired_groups.csv、B90_paired_groups.csv，wind、all_E、WE 三行。','EXTENSION.md 与 WALL_MECHANICS.md。']);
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
create('钢壁加厚与混凝土壁加厚的降应力原因不同');
lead('横轴为轴力和弯矩算出的名义应力变化，纵轴为有限元应力峰值变化。每个点对应一个风震时段。');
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
create('混凝土顶节加厚后，法兰外区最大应力的位置改变了 180°');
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
info('本页为顶节沿周向、径向、竖向划分 48、2、4 个单元的结果。原塔两点只差 0.479 MPa。加厚后，一侧降低，另一侧升高，改变了两处的先后次序。图中横轴取扇区中线，右表取真实积分点角度。沿全圆周复查才能识别这种转移。',['B90_E_rival_points.csv，E_8D07，单元 13674 和 13782 的第 6 积分点。B90_E_azimuth.csv，同一时刻按 10° 分区。','方位角从全局 +X 向 +Z 量取。']);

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
