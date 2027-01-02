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
const out=process.argv[2]||'LiangYu_0103_22p';
if(!/^[a-zA-Z0-9_-]+$/.test(out))throw Error('Unsafe stem');
const stagingDir=path.join(workspaceDir,'private',out+'x');
const legacyDir=existsSync('../2026-12-31-joint-validation')?'../2026-12-31-joint-validation':'..';
const FINAL_PPTX=path.join(workspaceDir,'release',out+'.pptx'), R=workspaceDir+'/reference/',F=path.resolve(existsSync('../V33_1/source/figures')?'../V33_1/source/figures':'../2026-12-31-hybrid-tower-v33/source/figures')+'/',I=path.resolve('solver_images')+'/';
await fs.mkdir(stagingDir,{recursive:true});
await fs.mkdir(path.dirname(FINAL_PPTX),{recursive:true});
const loadJSON=async n=>JSON.parse(await fs.readFile(path.join(workspaceDir,'data',n+'.json'),'utf8'));
const e=await loadJSON('extension_final112');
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
 info('上次讨论时，老师问了哪些振型影响结合部受力，也问了应力峰值到底在哪里。先用已有的风震时程比较弯矩，再看张拉预应力筋后，法兰和混凝土如何传力。',['12 月 29 日录音，12:54 至 15:30，23:22 至 26:53。','武汉理工大学校名与校园线描沿用梁羽 12 月 29 日汇报封面。']);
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
}const base=path.resolve('bearing_test_0101')+'/',mref='section_modes_0101/',bref='bearing_test_0101/';
const f=(n,j=3)=>Number(n).toFixed(j).replace('-','−'),pct=(n,j=3)=>f(n,j)+'%',sig=(n,j=3)=>(n>0?'+':'')+f(n,j), metric=(x,y,k)=>sig((y[k]/x[k]-1)*100,2)+'%';
const req=['frequency','mass','section'],rs=['按频率','按有效质量','按截面弯矩'],pairs=['GR','ZR','GB','ZB'];
const sub=(s,x,w,y=150)=>text(s,s,x,y,w,45,17.5,true,'center',textblue);
const mono='原始数据和处理方法见 ';
const caseNames=['原塔','仅移筋','仅加宽承托','两处同时调整'];
const review='接触模型只计算预应力平衡。法兰为弹塑性，混凝土为线弹性。峰值用于识别受力位置，不能用来判定真实开裂。';
await cover();

create('12 月 29 日讨论的问题与本次进展');
table('上次讨论的问题与本次复核结果',[
 ['讨论内容','本次复核结果'],
 ['上次第 23 页的最大应力在哪里？','改动前后都在法兰内区。内区峰值从 350.660 降到 328.886 MPa，\n外区峰值从 147.893 升到 157.047 MPa。'],
 ['50 和 56 m/s 分别是什么风？','50 m/s 为 50 年一遇的湍流极端风参考值。\n56 m/s 为 1 年一遇的稳态极端风速。'],
 ['沿塔高什么位置的加速度最大？','八度三种地震水准共 21 对记录。15 次出现在 123.5 m，\n5 次出现在 135 m，1 次出现在 112.1 m。'],
 ['哪些振型对结合部受力影响较大？','50 m/s 风与八度设防第 5 对记录组合时，第 37、38 阶\n在峰值时刻抵消了 2.314 MN·m 的弯矩。'],
 ['如何解释结合部的局部应力？','法兰预压翘曲受摩擦约束。界面摩擦使开距减小，\n同时向外推压混凝土，顶层出现环向拉应力。']
],38,109,[436,768],[64,101,101,101,101,101],{pt:16,head:17,align:['left','left'],pad:15});
info(['左列按照上次讨论归纳。上次第 23 页的改动包含内环、筋端与材料参数，单靠这组结果无法把变化归因于板厚。','这次把相邻塔壁的改动和承托面的改动分开。前者在风、地震及组合下对照，后者单独看预应力平衡。'],[dec+'12:54 至 15:30、18:25 至 21:46、23:01 至 26:53。','12 月 31 日 P23.md 和本次 A90_E_cases.csv，筛选八度 21 组。',gb+'第 6.3.3.2 节，Ⅰ类机组轮毂高度。']);

create('论文框架与章节安排');
table('论文六章与研究方法',[
 ['章次','章名','研究内容与方法'],
 ['第一章','绪论','比较已有混塔研究中的控制截面与改进方法。'],
 ['第二章','混合塔筒有限元模型建立与验证','核对张拉与自重平衡、一阶频率和振型。\n按位移、加速度及过渡段弯矩分别检查截断误差。'],
 ['第三章','风与地震荷载模型','按风况和地震水准分组，核对长周期反应谱。\n区分设计组合系数与同步时程的输入方法。'],
 ['第四章','风与地震荷载作用下\n混合塔筒动力响应','沿塔高比较位移、加速度和截面弯矩。\n分解各阶振型的贡献，解释控制时刻的变化。'],
 ['第五章','钢—混凝土过渡连接区\n受力性能及结构改进','比较塔壁加厚前后的四区应力及峰值位置。\n改变筋端位置和承托宽度，分析预压传力。'],
 ['第六章','结论与展望','归纳振型选取及结合部构造改进的适用条件。']
],38,104,[118,450,636],[58,69,98,98,98,98,66],{pt:16,head:17,align:['center','left','left'],pad:13,hot:['4,0','5,0']});
info('论文保留现有六章。第四章先确认哪些振型、哪些时刻影响结合部弯矩，第五章再解释钢塔底节、法兰内外区和混凝土顶节的应力变化。',[dec+'15:37 至 18:11、26:55 至 29:07。','1 月 1 日学位论文 V34 六章标题，JAN03_FRAMEWORK.md。']);

const fig34=path.resolve(existsSync('V34/source/figures')?'V34/source/figures':'../2027-01-01-hybrid-tower-v34/source/figures')+'/';
create('整塔动力分析与结合部接触分析的计算条件');
await photo('整机有限元模型',fig34+'a100-native-mesh.png',25,95,413,233);
await photo('钢塔底节、过渡法兰和混凝土顶节网格',fig34+'v18-ch5-006.png',25,385,413,254);
text('整塔图题','10 MW 机组与 158 m 混合塔筒',27,332,409,41,15.5);
text('结合部图题','112 m 处的钢混结合部',25,646,413,41,15.5);
table('两类模型的输入与输出',[
 ['计算内容','模型与荷载'],
 ['一阶弯曲频率','Abaqus 整机模型为 0.149 Hz，OpenFAST 校准梁模型\n为 0.132 Hz。二者上部机组的自由度不同。'],
 ['风荷载','11.4 m/s 正常湍流，25 m/s 极端湍流，\n50 m/s 停驻湍流极端风，各取一段时程。'],
 ['地震作用','六、七、八度各分多遇、设防和罕遇。\n每组 7 对双水平记录，共 21 对记录、3 档调幅。'],
 ['风震组合','风开始 30 s 或 300 s 后施加地震动。\n保留起震时塔筒的位移与速度，时步为 0.005 s。'],
 ['承托面预压','将法兰下表面与混凝土顶面设为可分离接触。\n张拉 36 束预应力筋，读取开距和混凝土应力。']
],459,102,[183,600],[60,107,107,107,107,107],{pt:15.5,head:16,pad:12,align:['center','left']});
info(['本次选阶分析使用三条风时程。上部荷载由 OpenFAST 给出，塔身另施加分布风荷载。整塔一阶 0.149 Hz，OpenFAST 校准梁模型的自由衰减为 0.132 Hz，二者的结构简化和上部自由度有差别。','三档调幅复用同一批波形。同步响应在相同平衡态下由带符号分量恢复，不把两个单项峰值或荷载超越概率相乘。场址谱与设计组合需单独核定。','动力模型的绑定面没有开距。后半部分采用可分离接触，单独研究张拉工序。'],['论文 V34 第 2.5 节、第 3 章，a100-native-mesh.png 与 v18-ch5-006.png。','输入和核对见 section_modes_0101/README.md、native_check.csv 及 bearing_test_0101/all_cases.csv。']);


create('塔顶位移峰值相差 '+pct(Math.abs(e.peak.first30.U_signed_pct))+'，结合部弯矩峰值相差 '+pct(e.peak.first30.abs_pct));
lead('对比前 30 阶与 90 阶。50 m/s 停驻风，30 s 起震，八度设防地震第 5 对水平记录');
sub('结合部弯矩增量（MN·m）随时间（s）的变化',31,686);
sub('各自的峰值和出现时刻',755,486);
ch('峰值附近的双向合弯矩增量','scatter',25,201,687,391,
 ['first30','section','ref90'].map((k,i)=>({name:['前 30 阶','另加第 37、38 阶','90 阶参照'][i],xValues:e.time.t_s.map(z=>+z.toFixed(3)),values:e.time[k].map(y=>+y.toFixed(7)),fill:[orange,teal,blue][i]})),mref+'example.csv，50 m/s 停驻风、30 s 起震、八度设防第 5 对地震记录。横轴时间 s，纵轴弯矩增量 MN·m。',{pt:13,axpt:13,x:{min:93.1,max:93.7,majorUnit:.1,numberFormatCode:'0.0'},y:{min:60,max:80,majorUnit:5},line:3});
table('弯矩峰值对照',[['振型选取','弯矩增量\n（MN·m）','时间\n（s）'],...['first30','mass','section','ref90'].map((k,i)=>[['前 30 阶','加 37、46 阶','加 37、38 阶','90 阶参照'][i],f(e.peak[k].pred_peak),f(e.peak[k].pred_t_s)])],732,209,[196,176,139],[84,72,72,72,72],{pt:15.5,head:15,pad:6,align:['left','center','center'],hot:['3,1','3,2']});
end('第 37、38 阶在 93.395 s 抵消了 2.314 MN·m 的弯矩，峰值时刻与 90 阶一致。');
info(['原塔已有的 378 个组合时段里，塔顶位移峰值与 90 阶的最大相对差不超过 0.038%。表中展示的是弯矩差最大的一个时段。','各条曲线独立取峰。沿 90 阶峰值方向投影，第 37、46 阶合计仅抵消 0.061 MN·m。数字不能直接从不同时间的两个峰值相减得到。'],[mref+'A90_fixed.csv，W50_30_8D05。',mref+'example.csv 和 example.py。']);

create('增选第 37、38 阶后，弯矩峰值差的中位数从 1.662% 降至 0.398%');
lead('原塔均保留前 30 阶，再增选两个振型。按每个风震组合时段与 90 阶结果比较');
sub('弯矩峰值差在给定范围内的时段比例（%）',30,658);
sub('保留 32 个振型时的峰值相对差',709,532);
ch('保留32个振型时弯矩峰值相对差的累计分布','scatter',26,204,658,360,req.map((k,i)=>({name:rs[i],xValues:e.cdf[k].map((v,i)=>i/20),values:e.cdf[k],fill:[blue,orange,teal][i]})),mref+'A90_fixed.csv，原塔 378 个风震时段，横轴为 32 个振型与 90 阶的峰值绝对相对差上限（%），纵轴为不超过该值的时段比例（%）。',{pt:13,axpt:13,x:{min:0,max:6,majorUnit:1},y:{min:0,max:100,majorUnit:20},line:2.9});
text('相对差上限','弯矩峰值相对差上限（%）',34,566,642,35,14.5,false);
table('增选的两个振型与峰值差',[['选法','增加的阶次','中位数','最大值'],...req.map((k,i)=>[[ '频率','有效质量','截面弯矩'][i],['31、32','37、46','37、38'][i],pct(e.abc[k][32].median_abs),pct(e.abc[k][32].max_abs)])],703,213,[124,146,133,137],[77,96,96,96],{pt:15.5,pad:5,hot:['3,2','3,3']});
end('第 38 阶的有效质量比第 46 阶小，对结合部弯矩的静力贡献却是后者的 6.64 倍。');
info(['每个时段先分别取峰，再计算相对于 90 阶的差值绝对值。原塔 378 个组合时段中，按弯矩选阶比连续取阶改善了 357 段，另 21 段变差。','按结合部弯矩选阶时，用单位广义坐标的水平弯矩向量模长乘水平参与系数向量模长，再除以圆频率平方。两阶静力贡献分别为 0.151574 和 0.022831 MN·m/(m/s²)。'],[mref+'curves.csv、A90_modes.csv、pair.csv。','Chopra, 1996，振型贡献系数。Torrielli 等，Engineering Structures，2024，117886。']);

create('按原地震方向计算，四种构造的弯矩峰值差均小于 0.8%');
lead('用 3 个风样、21 对地震记录选出 39 个振型，再检验每种构造的 378 个组合时段。');
sub('四种构造按结合部弯矩选阶',36,574);
sub('原塔的三种选法均保留 39 个振型',650,591);
table('四种构造的最大相对差',[['构造','最大峰值差','最大时程差'],...['A90','B90','S90','T90'].map((k,i)=>[['原塔','混凝土顶节加厚','钢塔底节加厚','两处同时加厚'][i],...e.val[k].map(z=>pct(z))])],36,209,[218,171,196],[66,75,75,75,75],{pt:15.5,head:15,pad:7,align:['left','center','center']});
table('相同数量三种选法',[['选法','最大峰值差','最大时程差'],...req.map((k,i)=>[rs[i],pct(e.abc[k][39].max_abs),pct(e.abc[k][39].max_L2)])],650,209,[188,193,198],[66,100,100,100],{pt:15.5,head:15,pad:7,hot:['2,1','3,2']});
end('原塔按有效质量选阶，峰值最接近 90 阶。按结合部弯矩选阶，整条时程最接近 90 阶。');
info(['以单项荷载的峰值差 1% 为比较线，从 39 个振型开始，继续增选时各组都在这条线以内。这是本研究采用的比较值。','保留前 30 阶，另外依次取第 37、38、57、60、80、59、76、43、40 阶。全时程差为两方向弯矩差的二范数与 90 阶时程二范数之比。','风速为 11.4、25、50 m/s，起震时刻为 30、300 s，21 对地震记录各含 3 档调幅。复用相同风样和地震记录，不将 378 个时段视为独立观测。90 阶为同一模型的比较基准。'],[mref+'transfer.csv、curves.csv、native_check.csv。','Abaqus 模态广义坐标重构，另有四种构造各两条原生时程复核。']);

// These angles rotate the original input pair; each window is counted once.
const ang=await loadJSON('angle'),dref=mref+'direction/',aF=ang.summary[0];
create('只查四个方向，漏掉了 '+aF.peak_missed_by_four+' 个弯矩峰值差超过 1% 的时段');
lead('原塔按频率取前 39 阶，与 90 阶对照。在 378 个组合时段中，四向检出 '+aF.peak_four_gt1+' 段，全周检出 '+aF.peak_lo_gt1+' 段。');
sub('50 m/s 停驻风与七度罕遇第 6 对记录的峰值差（%）',24,668);
sub('前 39 阶与 90 阶的弯矩峰值（MN·m）',710,532);
ch('地震动旋转角与合弯矩峰值相对差','scatter',22,200,668,358,req.map((k,i)=>({name:rs[i],xValues:ang.chart.x,values:ang.chart.y[i],fill:[blue,orange,teal][i]})),dref+'angles.csv，原塔 50 m/s 停驻风，30 s 起震，七度罕遇第 6 对地震动。横轴旋转角度（°），纵轴相对 90 阶的合弯矩增量峰值差百分比，取绝对值。',{pt:13,axpt:12.5,x:{min:0,max:360,majorUnit:60},y:{min:0,max:2.5,majorUnit:.5,numberFormatCode:'0.0'},line:2.8});
text('地震动旋转角','两条水平地震分量共同旋转的角度（°）',24,559,668,40,14,false);
table('同一对地震分量旋转前后的弯矩峰值',[['角度','前 39 阶','90 阶','峰值差'],...ang.rows.map((v,j)=>[f(v[0],j===4?3:0)+'°',f(v[2]),f(v[1]),pct(v[3])])],706,210,[145,140,127,132],[64,62,62,62,62,62],{pt:15,head:15,pad:4,hot:['5,0','5,3']});
end('约 304.708° 时，前 39 阶在 62.925 s 和 108.380 s 的弯矩相等。角度稍变，控制时刻就会改变。');
info(['七度罕遇的双轴组均谱偏差超出项目筛选线，此例用于解释峰时变化。第 10 至 11 页另看满足筛选线的实例。只改变地震方向，保持风向和风速不变。两条地震分量同时旋转，起震时间 30 s，时步 0.005 s。每个角度分别取简化解和 90 阶解的峰值。这里找的是截断误差最大的方向。','图中按频率选取前 39 阶，四个正交方向的最大误差仅 0.778%。约 304.708° 时低估 2.098%。这时有两个几乎等高的峰，间隔 45.455 s。这是两峰高低次序的变化，不能当作响应延迟。','沿 90 阶峰值方向分解遗漏量，风贡献约 +1.032 MN·m，地震贡献约 −0.003 MN·m。地震方向改变了控制时刻，漏掉的弯矩主要来自风。'],[dref+'summary.csv、angles.csv、crossing.csv、projection.csv。','Athanatopoulou, Engineering Structures, 2005, 27(2), 301–312，双水平输入旋转的线性响应关系。']);

create('按结合部弯矩选阶，原塔各方向的峰值差和时程差均小于 1%');
lead('三种选法均保留 39 个振型。以 90 阶为参照，逐一检验原塔 378 个时段内的全部地震方向。');
table('原塔合弯矩峰值、时程和同时满足两个比较值的数量',[['选取振型的依据','最大峰值差','最大时程差','时程差超过 1%\n的时段数','两项均不超过 1%\n的时段数'],...ang.summary.map((r,i)=>[['频率从低到高','水平有效质量','结合部弯矩贡献'][i],pct(r.peak_lo_max_pct),pct(r.L2_lo_max_pct),r.L2_lo_gt1,r.joint_pass+' / '+r.n])],38,174,[254,198,205,246,298],[94,100,100,100],{pt:17,head:16,pad:9,align:['left','center','center','center','center'],hot:['2,1','3,2','3,4']});
end('钢塔底节与混凝土顶节同时加厚后，按弯矩选阶的最大峰值差达到 0.994%，接近 1% 比较值。');
info(['整条时程的差，比较两个水平弯矩分量在相同时刻的差值。按有效质量选阶，原塔最不利的峰值差更小，但有 47 个时段的时程差超过 1%。','针对弯矩选阶，原塔、混凝土顶节加厚、钢塔底节加厚、两处同时加厚的全周最大峰值差分别约 0.979%、0.977%、0.993% 和 0.994%。同一批输入中同时加厚时最接近比较值。','原方向单震按弯矩取 39 阶，原塔时程误差最大仍达 1.917%。这里的判断只针对风震组合时段。1% 是本次数值方法的比较值。90 阶也是计算结果，不能据此断言塔筒实测误差小于 1%。记录多次旋转，只计一次时段。'],[dref+'summary.csv、四种构造的 bounds.csv、recheck.json。',dref+'circle.py 和 direct.py。']);



const pairStudy=await loadJSON('paired'),pa=pairStudy.witness,prf=dref+'spectrum/';
create('按反应谱筛选地震动方向后，四向检查仍漏掉 7 个时段');
lead('每组 7 对地震动共同旋转。两个水平方向、10 个周期的组平均反应谱与目标谱的偏差均须在 20% 以内。');
sub('前 39 阶与 90 阶弯矩峰值差超过 1% 的时段数　四向取 0°、90°、180°、270°',26,1228,149);
table('四向检查与符合双轴组均谱条件的各个方向对比',[
 ['地震输入','时段数','四个方向检出','符合谱条件的方向内检出','漏检数'],
 ...pairStudy.counts.map((row,i)=>[['六度多遇','七度多遇','八度多遇','七度设防','合计'][i],...row])
],40,208,[230,159,250,390,170],[69,62,62,62,62,68],{pt:17.5,head:16.5,pad:7,hot:['5,2','5,3','5,4']});
end('这 7 个时段来自 5 个地震事件。八度多遇第 3 对记录与 50 m/s 停驻风组合时，漏掉的峰值差最大。');
info(['前两页考察全部输入。这页再加一个条件，转动地震动时，两个方向的组均谱同时满足第三章的筛选线。风向、输入倍率和起震时刻固定。各组 7 对记录、3 段风样、2 个起震时刻，每类 42 个时段。','四个方向指 0°、90°、180°、270°。四类在原方向均符合谱条件。每一时段只计一次。原塔的 168 段里，按频率取前 39 阶，四向检出 61 段，在所有符合条件的方向查到 68 段。','六度与八度设防的 84 段只有部分斜向满足谱条件，不参加漏检计数。三类罕遇的 126 段无满足条件的共同转角。20% 为本研究的组均谱筛选线。组均谱满足条件不代表单条记录与目标谱一致。','同样保留 39 个振型，原塔按有效质量选阶时，24 段的时程差超过 1%。按截面弯矩选阶，168 段的最大峰值差约 0.805%，最大时程差约 0.886%。'],[prf+'groups.csv、intervals.csv、by_scenario.csv、summary.csv、verified.json。','第 3.5.4 节。双轴均谱取同组七对记录逐周期、逐轴算术平均，诊断振子阻尼比 5%。']);

create('八度多遇地震与 50 m/s 停驻风下，前后两个弯矩峰的次序改变');
lead('第 3 对记录，30 s 起震。地震动旋转 156°，该组双轴均谱最大偏差 '+pct(pa.max_spectrum_pct)+'，四向最大弯矩峰值差 '+pct(pairStudy.peak4)+'。');
for(const [i,part]of pairStudy.windows.entries()){
 const x=24+625*i;
 const local=pairStudy.local.filter(z=>Number(z.window)===i+1);
 const lo=part.time_s[0],hi=part.time_s[part.time_s.length-1];
 sub((i?'后峰':'前峰')+'　过渡段水平合弯矩增量（MN·m）',x,606,153);
 ch('弯矩时程局部峰'+(i+1),'scatter',x,208,606,290,['ref90','frequency'].map((k,j)=>({name:['90 阶参照','按频率取前 39 阶'][j],xValues:part.time_s,values:part[k],fill:[blue,orange][j]})),prf+'peak_windows.csv，窗口 '+(i+1)+'，横轴为时间（s），纵轴为过渡段合弯矩增量（MN·m）。各窗 41 个原始时刻，未做平滑。',{pt:13,axpt:12,x:{min:lo,max:hi,majorUnit:.05,numberFormatCode:'0.00'},y:{min:43,max:48,majorUnit:1,numberFormatCode:'0'},line:3.6});
 text('时间轴'+i,'时间（s）',x,497,605,38,14,false);
 text('局部峰值'+i,'90 阶 '+f(local[0].local_MNm)+'　　前 39 阶 '+f(local[1].local_MNm),x,541,605,51,17,true,'center',textblue);
}
end('前 39 阶低估 '+pct(pa.freq_abs_pct)+'。按弯矩选 39 个振型，峰值差 '+pct(pa.section_abs_pct)+'，与 90 阶同在 108.380 s 达峰。');
info(['左图是 34.505 s 附近的前峰，右图是 108.380 s 附近的后峰。两图纵轴相同。按频率连续截断时，后峰比前峰削弱得更多，控制时刻从后峰变为前峰。','前 39 阶取峰 46.680 MN·m。90 阶取峰 47.349 MN·m。按截面弯矩选取 39 个振型的峰值为 47.322 MN·m。两处局部峰分别搜索，时间最多相差一个采样步。','在 90 阶峰值时刻投影，遗漏的风致分量为 +1.007 MN·m，地震分量为 −0.001 MN·m。第 57、76 阶的合计投影约 +1.047 MN·m。把这两阶包括在内的两种选法均找回了后峰。','允许区间边界约 155.565° 处峰值差达到约 1.436%。区间内 156° 到 163° 共 8 个整数角的误差都超过 1%。此处用 156°。本例用于检查取阶误差，未作工程设计组合。'],[prf+'recheck_spectra.csv、recheck_peaks.csv、peak_windows.csv、window_maxima.csv、two_peaks.csv、omitted_modes.csv。',prf+'check_inputs.py。由原始地震分量先旋转再卷积复查。']);

create('两侧塔壁加厚，钢塔和混凝土应力降低，法兰外区有升有降');
lead('钢塔底节下缘由约 39 mm 加至 40 mm，混凝土顶节中部由 457 mm 加至 467 mm。法兰不变。');
sub('加厚后与原塔在相同荷载下的应力峰值差中位数（MPa）',31,1210,151);
table('三类荷载下两侧加厚的应力峰值配对变化',[['荷载','时段数','钢塔底节','法兰内区','法兰外区','混凝土顶节'],...['wind','all_E','WE'].map((k,i)=>[['单风','单震','风震组合'][i],[3,63,378][i],...ang.walls[k].map(v=>sig(v))])],36,208,[200,146,219,205,209,227],[72,99,99,99],{pt:16.5,head:16,pad:8,hot:['1,4','2,4','3,4']});
end('378 个风震时段内，两侧塔壁应力峰值均降低，法兰外区峰值有 288 次升高、90 次降低。');
info(['钢件用等效应力，混凝土用最大主应力。每条时程先在各自的平衡场上叠加动力应力分量，再计算应力指标并搜索全域峰值。正号表示加厚后升高。','本表来自 90 阶原网格，未用简化选阶代替钢混局部应力恢复。若把变化量在 0.1 MPa 以内单独列出，法兰外区升高 275 次、降低 28 次、另 75 次变化较小。法兰峰位对网格敏感。'],['T90_paired_groups.csv 的 wind、all_E、WE 组，BOTH_WALLS.md 和论文第 5.4 节。']);
create('两侧塔壁应力降低，法兰外区原峰值处的应力升高 1.542 MPa');
lead('25 m/s 极端湍流风，30 s 起震，七度设防第 7 对记录。云图为加厚后减原塔的同点应力差（MPa）。');
for(const [i,k]of ['S','Fo','Ct'].entries()){
 const x=20+i*418,z=ang.maps[k];
 text('受力分区'+i,['钢塔底节','法兰外区','混凝土顶节'][i]+'　'+f(z.original_second)+' s',x,154,402,45,17);
 await photo('同刻应力差'+i,I+'alterations/'+z.image,x,203,401,240);
 text('该处应力前后数值'+i,f(z.peak0)+' → '+f(z.modified_same)+' MPa',x,464,402,49,16.5,true);
 text('同点差值'+i,sig(z.difference_at_original)+' MPa',x,521,402,54,18.5,true,'center',i===1?orange:teal);
}
end('法兰外区原峰值处升高 1.542 MPa。加厚后峰值提前 0.005 s，两次各自取峰相差 1.543 MPa。');
info(['三图分别取原塔各自达峰的时间，蓝色为降低，红色为升高，各图量程不同。钢塔和法兰看等效应力，混凝土看最大主应力。应力差由相同位置、相同时刻的指标相减。','法兰外区的原控制点在第 13477 号单元第 3 积分点。云图由 Abaqus Viewer 在原网格显示恢复后的应力差，数值取积分点，没有按显示色带倒读。'],['solver_images/alterations/maps_T90.csv 及对应的 W25D07_T90_minus_original 系列。','论文第 5 章同点分析，BOTH_WALLS.md。']);

create('预应力筋拉住法兰内侧，外缘与混凝土承托面分离');
lead('112 m 结合部，混凝土原网格。色标为竖向位移（m），变形倍率为 1');
sub('原塔　最大开距 '+f(e.match.REF.gmax_mm)+' mm',29,600);
sub('筋端外移、承托加宽各 60 mm　最大开距 '+f(e.match.M4.gmax_mm)+' mm',643,619);
await photo('原塔法兰与混凝土之间的开距',base+'native/REF/section_020.png',28,205,598,367);
await photo('联合调整后的法兰与混凝土承托面',base+'native/M4/section_020.png',653,205,598,367);
end('筋端与承托内缘的距离从 235 mm 缩至 115 mm，最大开距减小 63.37%。');
info(['图中右上方是钢塔底节，下方是混凝土顶节。右侧水平楔形空隙是法兰与混凝土之间的开距，左侧贯穿板厚的竖缝是等效孔。','法兰厚 100 mm，屈服输入 315 MPa。按每束作用力乘偏心距除以板条弹性抵抗矩和屈服应力，两处各调 50 mm 时比值为 1.092，各调 60 mm 时为 0.935，以此选取试算步距。','采用四点传力，联合调整采用匹配的孔边网格。两图显示竖向位移，开距数值取全周接触输出。'+review],[bref+'native/REF/section_020.png、native/M4/section_020.png。',bref+'data_matched/end.csv、geometry_matched.json。']);

create('承托加宽后，孔边塑性应变的变化取决于筋端传力方式');
lead('原网格，筋端已外移 60 mm。四点取孔口四角，六点增加两侧中点，每束筋的合力作用点保持不变');
const variants=[['R60','M4'],['R606','M6']];
const matrows=[];
for(const [k,lab,nd]of [['gmax_mm','最大开距（mm）',3],['concrete_max_MPa','混凝土主拉峰值（MPa）',3],['aperture_top_PEEQ','孔边等效塑性应变',6]])
for(const [i,[a,b]]of variants.entries()) matrows.push([lab,['四点','六点'][i],f(e.match[a][k],nd),f(e.match[b][k],nd),metric(e.match[a],e.match[b],k)]);
table('孔边传力方式与变化率',[['指标','传力方式','加宽前','加宽 60 mm 后','变化率'],...matrows],35,161,[337,173,218,265,214],[61,62,62,62,62,62,62],{pt:16,pad:10,align:['left','center','center','center','center'],hot:['5,4','6,4']});
end('开距均减小约 28%。孔边塑性应变在四点模型中降低 25.02%，在六点模型中升高 12.11%。');
info(['这里回到混凝土原网格，孔边单元与仅移筋构造逐点匹配。四点和六点都表示同样的 36 束筋。','这张表的基准是已移筋构造。与各自原塔比较时，两种联合调整的孔边应变都下降。不能把两组基准混用。','原划分有一个六点算例发生严重局部失真，已中止并排除。保持构造不变，仅改孔口网格，四点模型的开距只改变 0.021%，孔边塑性应变却改变 45.39%。因此不单独用这个孔口值选型。'],[bref+'data_matched/end.csv、mesh_footprint.csv、MATCHED.md。',bref+'diagnostics/receipt.json，未完成诊断作业单独保留。']);

create('偏心距同样减小 60 mm，移筋和加宽承托的效果不同');
lead('混凝土顶节沿壁厚分 4 层、沿高度分 8 层。表中列出各构件在预压末态的应力峰值');
const cg=['G0','GR','GB','GM'];
table('预压末态四种构造对照',[['构造变化','偏心距\n（mm）','最大开距\n（mm）','钢塔底节等效应力\n（MPa）','混凝土顶节主拉应力\n（MPa）'],...cg.map((k,i)=>[['原塔','筋端外移 60 mm','承托向内加宽 60 mm','两处各调 60 mm'][i],e.mesh[k].e_mm,f(e.mesh[k].gmax_mm),f(e.mesh[k].steel_peak_MPa),f(e.mesh[k].concrete_max_MPa)])],36,163,[284,160,185,287,289],[91,80,80,80,80],{pt:17,head:16.5,pad:10,align:['left','center','center','center','center'],hot:['2,2','3,4']});
end('同为 175 mm 偏心距，移筋比加宽承托少张开 1.789 mm，主拉应力峰值高 1.800 MPa。');
info(['两种单独调整引起的承托宽度和法兰转动不同。外缘开距要同时考虑内外圈距离与开距沿径向的变化。','这里采用加密后的结果。前面两张法兰剖面用原网格，二者对同一构造的最大开距相差不超过 1.05%。加宽承托使顶端壁厚由 500 mm 增至 560 mm，沿 2.8 m 高度过渡，增加约 2.619 t 混凝土。','两处同时调整相比原塔减小了开距和主拉应力，但最小主应力的绝对值增加 2.30%。'],[bref+'data_fine/end.csv、data_fine/grid.csv。',bref+'GRID.md、README.md。']);

create('主拉应力峰值从外半壁移到内半壁，方向仍沿圆周');
lead('只加密混凝土顶节。以筋端外移 60 mm 为例，左侧朝塔心，色标为环向应力（MPa）');
sub('壁厚分 2 层',27,316);
sub('壁厚分 4 层',354,316);
await photo('混凝土顶节原网格的环向应力',base+'cuts/R60/Hoop_MPa.png',23,209,328,365);
await photo('混凝土顶节细网格的环向应力',base+'cuts/GR/Hoop_MPa.png',353,209,328,365);
table('主拉峰值位置和同点竖向应力',[['峰值处','原网格','加密后'],['高程（m）','111.650','111.825'],['主拉应力（MPa）','9.001','10.328'],['竖向应力（MPa）','−0.892','−1.440'],['与环向夹角','0.077°','0.011°']],696,182,[244,147,153],[69,81,81,81,81],{pt:15.5,pad:7,align:['left','center','center'],hot:['3,2','4,2']});
end('四种构造中，混凝土最大主拉应力方向与环向的夹角都小于 0.31°。在同一位置，混凝土沿竖向受压。');
info(['图取相同扇区，右表为全周峰值。原网格和加密网格的峰值位置不同，不能据此确定真实裂缝起点。','把细网格的四个子单元按初始体积平均应力张量，再取主应力。仅移筋模型的峰值为 8.594 MPa，最高区域仍在外半壁。单点值和同一体积平均值回答的是不同问题。'],[bref+'data_fine/grid.csv、data_fine/hoop.csv、cuts/R60 和 cuts/GR。','Abaqus Viewer 按原始应力张量作环向投影，每单元一个积分点。']);

create('取消界面摩擦后，混凝土顶层由环向受拉转为受压');
lead('移筋构造。表中应力和位移取顶排左起第二个单元，开距取全周最大值');
sub('有摩擦，系数 0.57',20,351);
sub('无摩擦对照',380,324);
await photo('移筋后有摩擦时的环向应力',base+'interface/GR/Hoop_MPa.png',18,201,349,368);
await photo('同一位置取消摩擦后的环向应力',base+'interface/ZR/Hoop_MPa.png',374,201,349,368);
table('高程111.825m同一积分点',[['指标','原摩擦','无摩擦'],['环向应力（MPa）',sig(e.pos.GR.fixed_hoop_MPa),sig(e.pos.ZR.fixed_hoop_MPa)],['径向位移（mm）',sig(e.pos.GR.fixed_dr_mm),sig(e.pos.ZR.fixed_dr_mm)],['最大开距（mm）',f(e.mu.GR.gmax_mm),f(e.mu.ZR.gmax_mm)]],735,196,[225,142,140],[74,97,97,97],{pt:15,pad:5,align:['left','center','center'],hot:['1,1','1,2']});
end('在高程 111.825 m 逐点对照，移筋和加宽承托两种构造各有 192 个积分点，全部由环向受拉转为受压。');
info(['上排从左数第二个单元为原来最大主拉应力所在位置。表中应力和位移取该处，最大开距取全周法兰接触面。','同一位置取消摩擦后，混凝土向内收缩。加宽承托的对照也出现相同变化，原峰值处环向应力从正 8.528 MPa 变为负 7.312 MPa。','无摩擦是为辨认切向力作用设置的极限边界，不能直接当作工程做法。'],[bref+'interface/GR 和 interface/ZR，Abaqus Viewer 等值图。',bref+'data_tangent/paired_top.csv、hoop.csv、end.csv。']);

create('摩擦限制法兰翘曲，同时把径向力传给混凝土');
lead('以承托内缘为参考点，按每束筋折算。摩擦产生的反向力矩在两种构造中均约为 20.62 kN·m');
const muRow=(s,k,dir=e.mu,nd=3)=>[s,...pairs.map(t=>f(dir[t][k],nd))];
table('切向力对外缘开距的影响',[['预压末态','移筋\n原摩擦','移筋\n无摩擦','加宽承托\n原摩擦','加宽承托\n无摩擦'],muRow('竖向力产生的力矩（kN·m）','vertical_per_bundle_kNm'),muRow('径向力产生的力矩（kN·m）','radial_per_bundle_kNm'),['其中，摩擦力矩（kN·m）',...pairs.map(k=>f(ang.tangential[k]))],muRow('局部合力矩（kN·m）','local_couple_per_bundle_kNm'),muRow('法兰最大开距（mm）','gmax_mm'),muRow('混凝土主拉峰值（MPa）','concrete_max_MPa')],36,161,[382,197,197,215,215],[78,58,58,58,58,58,58],{pt:16.5,head:16,pad:9,align:['left','center','center','center','center'],hot:['3,1','3,3','5,2','5,4']});
end('取消摩擦后，两组开距均增大。混凝土主拉峰值下移 0.350 m，方向从环向转至接近竖向。');
info(['以移筋为例，摩擦产生约 20.62 kN·m 的反向力矩。取消摩擦后，这一项消失，竖向力矩仅改变 0.173 kN·m。','合力矩还包含接触法向力与筋力的径向分量。加宽承托的构造中，反向摩擦力矩几乎相同。','全周径向力投影的标量和与整塔水平净力要分开。摩擦传给混凝土的向外作用对应顶层环向拉伸。'],[bref+'data_tangent/radial_actions.csv、end.csv、hoop.csv。',bref+'TANGENT.md，局部力矩分解。']);

create('摩擦系数取 0.25 时，移筋与加宽承托在原峰值处的拉压方向不同');
lead('用摩擦系数 0 和 0.57 的结果线性插值，两种构造原峰值点的环向应力分别在 0.245 和 0.263 附近变号');
const row11=(lab,k,dig=3,sg=true)=>[lab,...['IR','IB'].flatMap(t=>e.p[t][k].map(q=>sg?sig(q,dig):f(q,dig)))];
table('事前插值预测与两组独立预压结果',[
 ['对比指标','移筋\n插值预测','移筋\n有限元结果','加宽承托\n插值预测','加宽承托\n有限元结果'],
 row11('原峰值点环向应力（MPa）','hoop_at_548_MPa'),
 row11('原峰值点径向位移（mm）','dr_at_548_mm',4),
 row11('顶层平均环向应力（MPa）','top_192_mean_hoop_MPa'),
 row11('法兰最大开距（mm）','max_COPEN_mm',3,false)
 ],36,158,[369,193,202,218,224],[84,83,83,83,83],{pt:16.5,head:16,pad:10,align:['left','center','center','center','center'],hot:['1,2','1,4']});
end('两种构造顶层的平均应力均为压应力。逐点核查，移筋后有 96 个点受拉，加宽后 192 个点全部受压。');
info(['取两个插值零点的中点，按原模型输入精度取 0.25。计算前已把四项预测分别写入研究记录。表中正值为受拉或向外，负值为受压或向内。','两次计算均重新求解预压平衡。最上层相同高程有 48 个周向分区，每个分区 4 个积分点。移筋后最外一层平均环向应力为正 0.445 MPa。原峰值点为正 0.037 MPa，接近零。','这次对照检验的是拉压方向，不能把两个插值零点直接作为设计阈值。'],['计算前预测见 GitHub Issue 52 留言 8285091320。',bref+'data_interior/predictions.csv、inventory.csv、points.csv。']);
create('法兰开距逐步减小，混凝土顶节的主拉应力峰值先降后升');
lead('仅移筋构造。同方位最大主应力剖面（MPa），下方数值为全周主拉峰值及其高程');
for(const [i,k]of ['ZR','IR','GR'].entries()){
 const x=24+415*i,z=e.trial[k];
 text('摩擦系数分组'+i,['无摩擦','摩擦系数 0.25','摩擦系数 0.57'][i]+'　开距 '+f(z.max_COPEN_mm)+' mm',x,147,401,44,15.5,true);
 await photo('第'+(i+1)+'组最大主应力积分点剖面',base+'interface/'+k+'/Smax_MPa.png',x+24,193,352,352);
 text('峰值及高程'+i,f(z.peak_s1_MPa)+' MPa　'+f(z.peak_height_m)+' m',x,550,401,52,16.5,true,'center',blue);
}
end('在这三个取值下，移筋与加宽承托两种构造的主拉峰值都先下移 0.350 m，再上移 0.700 m。');
info(['移筋构造在中间取值时，顶层虽然平均受压，更低处仍有 3.802 MPa 的主拉应力。加宽承托的对应峰值为 3.657 MPa，两者高程都是 111.125 m。','在三个已算的边界条件下，开距随摩擦减小而增大，混凝土主拉应力峰值先减后增，最大值所在的积分点也会改变。三个离散取值不用于确定最优摩擦系数。','两项结果的共同点是按实际关注的量决定比较方法。整塔比较时要直接检验结合部弯矩，调整承托时既要看同一点的受力变化，也要在整个混凝土顶节重新搜索最不利位置。'],[bref+'interface/ZR、IR、GR 的 Smax_MPa.png。',bref+'data_interior/hoop.csv、end.csv。']);

create('两项研究结论与下一步验证');
table('研究结果与下一步',[['研究内容','主要结果','下一步验证'],
['整塔振动与\n结合部弯矩','塔顶位移接近时，结合部弯矩仍可能相差 5.805%。\n按截面弯矩选取 39 个振型，四种构造的组合弯矩\n峰值差和时程差均在 1% 以内。','采用独立风样和符合场址谱的\n地震记录，复核所需振型数。\n比较弯矩和局部应力的控制时刻。'],
['塔壁调整与\n承托面传力','两侧塔壁加厚后，法兰外区应力仍可能升高。\n相同偏心距下，移筋使开距更小，加宽承托使\n混凝土主拉峰值更低。','按构造图核对承托范围、填充层\n和筋端位置。用张拉后的变形和\n应变资料校核传力模型。']
],32,124,[207,579,430],[74,181,181],{pt:15.5,head:17,pad:12,align:['center','left','left']});
end('第四章解释哪些振型和时刻控制结合部弯矩。第五章检验改动后，高应力是否转移到相邻构件。');
info(['本次提交讨论的是六章安排、由整体到局部的计算路线，以及两项结果的适用范围。先讲清振型截断和峰时切换，再讨论承托面传力。','这两个结果来自同一座塔的计算。已有研究给出振型贡献和接触分析方法，本文的工作是对照同数量选阶、检验全周误差，区分两种等偏心构造的开距与受拉。仍需单独核对场址资料和实际构造。'],['12 月 29 日录音，26:55 至 29:07。','section_modes_0101/direction/summary.csv、BOTH_WALLS.md、bearing_test_0101/GRID.md 与 INTERIOR.md。']);

await close();

