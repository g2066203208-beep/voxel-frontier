"use strict";
/* One current manuscript source for homepage and editor. Historical sources stay available. */
(function(){
 const api=window.JYThesisInline;
 if(!api||api.showCurrent)return;
 const legacyShow=api.show;
 const SOURCE="./editor-data/manuscript-advisor-v31.json";
 const chapterIds=["01","02","03","04","05","06"];
 function E(tag,cls,text){const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=String(text);return n;}
 function currentBlock(b){
  const wrap=E("div","current-manuscript-block");
  wrap.dataset.blockId=b.id;wrap.dataset.blockKind=b.kind;wrap.id="current-"+b.id;
  if(b.kind==="table"){
   const scroll=E("div","thesis-table-wrap"),table=E("table","thesis-table");
   const rows=b.rows||[];
   if(rows.length){const head=E("thead"),tr=E("tr");for(const x of rows[0])tr.append(E("th","",x));head.append(tr);table.append(head);}
   const body=E("tbody");for(const row of rows.slice(1)){const tr=E("tr");for(const x of row)tr.append(E("td","",x));body.append(tr);}
   table.append(body);scroll.append(table);wrap.append(scroll);return wrap;
  }
  if(b.equation_latex){
   const line=E("div","current-equation"),formula=E("div","current-equation-formula"),label=E("span","current-equation-label",b.equation_label?"（"+b.equation_label+"）":"");
   formula.dataset.latex=b.equation_latex;
   if(window.katex){try{window.katex.render(b.equation_latex,formula,{throwOnError:true,displayMode:true,output:"htmlAndMathml",trust:false});}catch(error){formula.textContent=b.equation_latex;formula.classList.add("equation-render-error");console.error("CURRENT_EQUATION_ERROR",b.id,error.message);}}
   else{formula.textContent=b.equation_latex;formula.classList.add("equation-render-error");}
   line.append(formula,label);wrap.append(line);return wrap;
  }
  if(b.figure_asset){
   const fig=E("figure","thesis-inline-figure"),img=E("img"),caption=E("figcaption","",b.text||b.figure_caption_match||"");
   const url=new URL(b.figure_asset,location.href);
   if(!["http:","https:"].includes(url.protocol))throw Error("Unsafe figure source: "+b.id);
   img.src=url.href;img.alt=b.figure_caption_match||b.text||b.id;img.loading="lazy";img.decoding="async";
   img.addEventListener("error",()=>{wrap.dataset.figureStatus="failed";caption.append(document.createTextNode("［原图加载失败，未使用替代图］"));});
   img.addEventListener("load",()=>{wrap.dataset.figureStatus="loaded";});
   fig.append(img,caption);wrap.append(fig);return wrap;
  }
  const kind={h1:"h2",h2:"h3",h3:"h4"}[b.kind];
  const node=E(kind||"p",kind?"thesis-"+kind:b.kind==="caption"?"caption":"",b.text||"");
  node.style.whiteSpace="pre-line";wrap.append(node);
  if(b.has_math||b.has_media)wrap.append(E("small","thesis-source-line","此区块原稿含非文字对象；未取得独立图件或公式时不生成替代内容。"));
  return wrap;
 }
 async function loadCurrent(content){
  content.dataset.renderState="loading";
  const response=await fetch(SOURCE,{cache:"no-store"});if(!response.ok)throw Error("当前论文 HTTP "+response.status);
  const bytes=await response.arrayBuffer();const doc=JSON.parse(new TextDecoder().decode(bytes));
  const chapters=doc.chapters.filter(c=>chapterIds.includes(c.id));
  if(chapters.map(c=>c.id).join(",")!==chapterIds.join(","))throw Error("当前六章目录不完整");
  const digest=crypto.subtle?Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),x=>x.toString(16).padStart(2,"0")).join(""):null;
  const version=doc.online_revision?.version||"当前在线稿";
  const sourceLine=E("p","thesis-source-line","当前正文来源："+SOURCE+" · 版本 "+version+(digest?" · SHA256 "+digest:""));
  sourceLine.dataset.currentSource=SOURCE;
  const toolbar=E("nav","thesis-chapter-tabs"),body=E("div","thesis-all-chapters");toolbar.setAttribute("aria-label","当前六章正文目录");
  let total=0;
  for(const c of chapters){
   const section=E("section","thesis-chapter-section");section.id="manuscript-chapter-"+c.id;section.dataset.chapter=c.id;
   const article=E("article","thesis-full-article");article.dataset.source="current";article.dataset.chapter=c.id;
   for(const b of c.blocks){if(!b.id)throw Error("Missing canonical block ID in chapter "+c.id);article.append(currentBlock(b));total++;}
   section.append(article);body.append(section);
   const button=E("button","thesis-chapter-tab",c.title);button.type="button";button.dataset.chapter=c.id;
   button.onclick=()=>section.scrollIntoView({behavior:"smooth",block:"start"});toolbar.append(button);
  }
  content.replaceChildren(sourceLine,toolbar,body);content.dataset.manuscriptSource=SOURCE;content.dataset.manuscriptVersion=version;content.dataset.sourceSha256=digest||"unavailable";content.dataset.blockCount=String(total);content.dataset.renderState="complete";
 }
 async function show(container){
  if(!container)return;
  const controls=E("nav","thesis-version-controls"),current=E("button","thesis-chapter-tab","当前修订正文"),historical=E("button","thesis-chapter-tab","历史六章原稿"),editor=E("a","thesis-chapter-tab","编辑当前正文");
  current.type=historical.type="button";current.dataset.thesisMode="current";historical.dataset.thesisMode="historical";editor.href="./manuscript-workbench.html";
  controls.setAttribute("aria-label","当前正文与历史档案切换");controls.append(current,historical,editor);
  const status=E("p","thesis-source-line"),content=E("div","current-thesis-content");container.replaceChildren(controls,status,content);
  let version=0;
  async function select(mode){
   const request=++version;current.disabled=true;historical.disabled=true;container.dataset.thesisMode=mode;
   current.setAttribute("aria-pressed",String(mode==="current"));historical.setAttribute("aria-pressed",String(mode==="historical"));
   const note=document.getElementById("publication-status-note");if(note)note.hidden=mode==="historical";
   status.textContent=mode==="current"?"当前在线工作稿，与编辑器使用同一正文源；历史Word/PDF不是本轮导出。":"当前阅读的是历史六章原稿，保留来源原貌，不代表当前修订结论。";
   content.replaceChildren(E("p","thesis-loading","读取正文…"));content.dataset.renderState="loading";
   try{if(mode==="current")await loadCurrent(content);else{delete content.dataset.manuscriptSource;await legacyShow(content);if(request===version)content.dataset.renderState="historical";}}
   catch(error){if(request===version){content.replaceChildren(E("p","evidence-error","正文读取失败："+error.message));content.dataset.renderState="failed";}console.error("CURRENT_MANUSCRIPT_ERROR",error);}
   finally{if(request===version){current.disabled=false;historical.disabled=false;}}
  }
  current.onclick=()=>select("current");historical.onclick=()=>select("historical");await select("current");
 }
 api.showLegacy=legacyShow;api.showCurrent=show;api.show=show;
 const style=E("style");style.textContent=".thesis-version-controls{display:flex;flex-wrap:wrap;gap:.5rem;margin-bottom:.6rem}.thesis-version-controls button[aria-pressed=true]{font-weight:700;border-color:#287b79}.current-thesis-content{min-width:0;max-width:100%}.current-manuscript-block{min-width:0;max-width:100%;overflow-wrap:anywhere}.current-equation{display:flex;gap:.6rem;align-items:center;max-width:100%;margin:.6rem 0}.current-equation-formula{min-width:0;flex:1;overflow-x:auto}.current-equation-label{flex:none}.current-manuscript-block .caption{text-align:center}.current-manuscript-block .thesis-table-wrap{overflow-x:auto;max-width:100%}.current-manuscript-block .katex-display{margin:.4rem 0}.equation-render-error{color:#8a3426}";document.head.append(style);
})();
