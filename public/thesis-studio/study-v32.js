"use strict";
(async () => {
 const base="https://github.com/g2066203208-beep/voxel-frontier/blob/6f2d190434a652b4a2ca68ef72d0c3c71cf538b0/research/wind-tower/manuscript-history/2026-12-30-hybrid-tower/", pdf="./downloads/V32-20261230/Thesis.pdf";
 const kinds={figure:["图","figures","图件登记"],table:["表","tables","表格登记"],equation:["式","equations","公式登记"],reference:["文献","bibliography","参考文献登记"]};
 const $=id=>document.getElementById(id);
 const e=(tag,text="",cls="")=>{
  const el=document.createElement(tag);if(text)el.textContent=text;if(cls)el.className=cls;return el;
 };
 const a=(label,url,cls="",download=false)=>{
  const anchor=e("a",label,cls);anchor.href=url;
  if(download)anchor.download=download;
  else if(/^(?:https?:|\.\/(?:downloads|thesis-figures)\/)/.test(url)){anchor.target="_blank";anchor.rel="noopener";}
  return anchor;
 };
 const extra=label=>{const d=e("details");d.append(e("summary",label));return d;};
 const reader=id=>"./?block="+encodeURIComponent(id)+"#thesis";
 const filter=$("keyword"),chap=$("chap"),results=$("results"),stats=$("count");
 const buttons=[...$("categories").querySelectorAll("button")];
 let kind="figure",focus="";
 let database;
 try{
  const r=await fetch("./editor-data/study-v32.json?v=V32-20261230");
  if(!r.ok)throw Error("HTTP "+r.status);
  database=await r.json();
  for(const b of buttons)if(database[b.dataset.kind].length!==Number(b.querySelector("span").textContent))throw Error("数据不完整");
 }catch(err){
  stats.textContent="暂时无法读取索引，请刷新重试或打开上方排印版。";
  return;
 }
 function showFigure(x,body,actions){
  const file=x.figure_asset,full=x.vector_asset||file;
  const pic=a("",full,"pic"),img=e("img");
  img.width=Number(x.width);img.height=Number(x.height);img.loading="lazy";img.alt=x.title;img.decoding="async";img.src=file;
  pic.append(img);body.append(pic);
  const note=[x.origin,x.units&&"单位　"+x.units,x.width+" × "+x.height+" px",x.docx_ppi+" ppi（Word）"].filter(Boolean);
  body.append(e("p",note.join("　·　"),"context"));
  if(x.notes)body.append(e("p",x.notes,"note"));
  const ext=file.split(".").pop(),name="Fig-"+x.number+".";
  actions.append(a("查看大图",full),a("下载 "+ext.toUpperCase(),file,"",name+ext));
  if(x.vector_asset)actions.append(a("下载 SVG",x.vector_asset,"",name+"svg"));
  if(x.publisher_image)actions.append(a("论文原文",x.inputs),a("出版方原图",x.publisher_image),a("CC BY 4.0","https://creativecommons.org/licenses/by/4.0/"));
  const source=extra(x.program?"数据、绘图程序与文件校验":"图件来源与文件校验");
  const lists=e("div","","data-list");
  if(x.program){
   for(const file of x.inputs.split(" | ").filter(Boolean))lists.append(a(file.split("/").pop(),base+file));
   lists.append(a("绘图程序 · "+x.program.split("/").pop(),base+x.program));
  }
  lists.append(a("归档图件",base+"source/"+x.image),a("图源与许可",base+"source/evidence/illustrations.md"));
  source.append(lists,e("code","SHA-256　"+x.sha256+(x.vector_sha256?"\nSVG　"+x.vector_sha256:"")));body.append(source);
 }
 function showTable(x,body){
  const details=extra("查看表格　"+x.rows+" 行数据 × "+x.cols+" 列");
  const box=e("div","","scroll"),table=e("table"),head=e("thead"),tb=e("tbody");
  table.setAttribute("aria-label",x.title);box.tabIndex=0;
  for(const [i,row] of x.cells.entries()){
   const tr=e("tr");
   for(const val of row){
    const td=e(i?"td":"th",String(val),String(val).length>17?"long":"");
    if(!i)td.scope="col";
    tr.append(td);
   }
   (i?tb:head).append(tr);
  }
  table.append(head,tb);box.append(table);details.append(e("p","可左右滑动查看宽表","swipe"),box);
  if(x.notes)details.append(e("p",x.notes,"note"));
  if(focus)details.open=true;
  body.append(details);
 }
 function showEquation(x,body){
  const el=e("div","","formula");el.tabIndex=0;
  try{window.katex.render(x.latex,el,{displayMode:true,strict:"ignore",trust:false,throwOnError:true});}
  catch{el.append(e("code",x.latex));}
  const source=extra("查看 LaTeX 公式");source.append(e("code",x.latex));body.append(el,source);
 }
 function showReference(x,body,actions){
  const cite=e("p",x.title,"citation");
  body.append(cite,e("p",[x.evidence,x.evidence_note].filter(Boolean).join("　·　"),"note"));
  if(x.source&&/^https?:\/\//.test(x.source))actions.append(a(x.doi?"DOI ↗":"资料来源 ↗",x.source));
  if(x.abstract&&/^https?:\/\//.test(x.abstract)&&x.abstract!==x.source)actions.append(a("摘要 ↗",x.abstract));
  const details=extra("查看正文引用（"+x.cited.length+" 处）"),ol=e("ol","","uses");
  for(const row of x.cited){const li=e("li");li.append(a("§ "+row.section,reader(row.id)),row.excerpt);ol.append(li);}
  if(focus)details.open=true;
  details.append(ol);body.append(details);
 }
 function item(x){
  const row=e("article"),stub=e("aside"),body=e("div"),actions=e("nav","","actions");
  const label=kind==="reference"?"["+x.number+"]":kinds[kind][0]+" "+x.number;
  const anchor=a(label,"?"+kind+"="+x.number+"#index","anchor");
  anchor.title="单独打开"+label;stub.append(anchor);
  if(x.pdfPage)stub.append(a("第 "+x.folio+" 页 ↗",pdf+"#page="+x.pdfPage));
  stub.append(a(kind==="reference"?"文后著录":"转到正文",reader(x.id)));
  row.dataset.number=x.number;row.append(stub,body);
  actions.setAttribute("aria-label",label+"相关链接");
  if(x.section)body.append(e("p",x.section,"context"));
  if(kind!=="reference"&&x.title){
   const en=e("p",(kind==="figure"?"Fig. ":"Table ")+x.number+"  "+x.english,"en");en.lang="en";
   body.append(e("h2",x.title),en);
  }
  ({figure:showFigure,table:showTable,equation:showEquation,reference:showReference})[kind](x,body,actions);
  if(actions.childElementCount)body.append(actions);
  return row;
 }
 const normalize=value=>value.normalize("NFKC").toLowerCase().replace(/[－—–]/g,"-").replace(/\s/g,"");
 const entries={};
 for(const [k,data]of Object.entries(database)){
  entries[k]=data.map(x=>[x,normalize(kinds[k][0]+x.number+" ["+x.number+"] "+[x.title,x.english,x.section,x.origin,x.units,x.notes,x.latex,x.evidence,x.evidence_note,x.doi,x.cells?.flat().join(" "),x.cited?.map(ref=>ref.excerpt).join(" ")].filter(Boolean).join(" "))]);
 }
 function render(){
  for(const b of buttons)b.setAttribute("aria-pressed",String(b.dataset.kind===kind));
  const q=normalize(filter.value),ch=chap.value;
  const visible=entries[kind].filter(([x,t])=>(!focus||x.number===focus)&&(!q||t.includes(q))&&(!ch||(kind==="reference"?x.cited.some(y=>y.section.split(".")[0]===ch):Number(x.chapter)===Number(ch))));
  stats.textContent="显示 "+visible.length+" / "+entries[kind].length+" 项"+(!visible.length?"，请更换筛选条件。":"");
  const list=$("register");list.href=base+"source/evidence/"+kinds[kind][1]+".csv";list.textContent=kinds[kind][2]+" ↗";
  $("reset").textContent=focus?"查看全部":"重置筛选";
  results.replaceChildren(...visible.map(([x])=>item(x)));
 }
 function current(){
  const params=new URLSearchParams(location.search);
  kind=Object.keys(kinds).find(k=>params.has(k))||buttons.find(b=>b.dataset.kind===params.get("type"))?.dataset.kind||"figure";
  focus=params.get(kind)||"";filter.value=params.get("q")||"";chap.value=params.get("ch")||"";
  render();
 }
 function update(push=false){
  focus="";
  const u=new URL(location.href);u.search="";u.hash="index";u.searchParams.set("type",kind);
  if(filter.value)u.searchParams.set("q",filter.value);
  if(chap.value)u.searchParams.set("ch",chap.value);
  history[push?"pushState":"replaceState"](null,"",u);
  render();
  if($("index").getBoundingClientRect().top<0)$("index").scrollIntoView();
 }
 for(const b of buttons)b.onclick=()=>{kind=b.dataset.kind;filter.value="";update(true);};
 chap.onchange=()=>update();
 filter.addEventListener("input",()=>update());
 $("reset").onclick=()=>{filter.value="";chap.value="";update(true);};
 window.addEventListener("popstate",current);
 current();
})();
