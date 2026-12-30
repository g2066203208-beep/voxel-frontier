"use strict";
/* One current manuscript source for homepage and editor. Historical sources stay available. */
(function(){
 const api=window.JYThesisInline;
 if(!api||api.showCurrent)return;
 const legacyShow=api.show;
// The source keeps typed indices for editing. Present the same subscripts as in Word.
 function scholarlyRuns(text,plain,indexed){
  const re=/[adkgK]_[gABJ]|[A-Za-zα-ω][̃̄]?[ᵢᵣᵤᵥᵦ₀₁₂₅ₓₕₖₗₘₙₚₜⱼ𝓏∥⊥ᴮ]+/gu;
  let start=0;
  for(const m of String(text).matchAll(re)){
   const x=m[0],sp="_̃̄".includes(x[1])?2:1;
   const base=x.slice(0,sp).replace("_","");
   const suffix=x.slice(sp).replace(/ᵦ/g,"b").normalize("NFKC").replace(/∥/g,"‖");
   if(m.index>start)plain(text.slice(start,m.index));
   indexed(base,suffix);start=m.index+x.length;
  }
  if(start<text.length)plain(text.slice(start));
 }

 const SOURCE="./editor-data/manuscript-advisor-v32.json";
 const edition="V32-20261230";
 const destination=(name,value)=>{
  const u=new URL(location.href);
  u.searchParams.delete("section");u.searchParams.delete("block");
  if(value)u.searchParams.set(name,value);
  u.hash="thesis";return u.href;
 };
 const localFile=path=>{
  const url=new URL(path,location.href);
  if(url.origin!==location.origin || !["http:","https:"].includes(url.protocol))throw Error("图件地址无效");
  return url.href;
 };
 function ext(label,url,cls="original-credit"){
  const a=E("a",cls,label);
  a.href=url;a.rel="noopener";a.target="_blank";return a;
 }
 function figureBlock(b,wrap){
  const fig=E("figure","thesis-inline-figure"),img=E("img"),caption=E("figcaption");
  const number=b.text.match(/^图(\d+-\d+)/)[1],url=localFile(b.figure_asset);
  const full=b.vector_asset?localFile(b.vector_asset):url;
  img.width=b.width;img.height=b.height;
  img.style.aspectRatio=b.width+" / "+b.height;
  img.alt=b.text;img.loading="lazy";img.decoding="async";
  img.addEventListener("error",()=>{wrap.dataset.figureStatus="failed";caption.append("　图件加载失败，请重新载入或查看排印版。");});
  img.addEventListener("load",()=>{wrap.dataset.figureStatus="loaded";});
  img.src=url;
  const link=ext("",full,"original-figure");
  link.title=b.vector_asset?"放大查看矢量图":"放大查看原图";
  link.append(img);
  caption.append(E("span","fig-title",b.text));
  if(b.en){const english=E("span","en-caption","Fig. "+number+"  "+b.en);english.lang="en";caption.append(english);}
  const links=E("span","fig-links");
  links.append(ext(b.vector_asset?"矢量图":"查看原图",full));
  const dl=E("a","original-credit","下载 "+b.figure_asset.split(".").pop().toUpperCase());
  dl.href=url;dl.download="Fig-"+number+"."+b.figure_asset.split(".").pop();links.append(dl);
  links.append(ext("图源与说明","./study-v32.html?figure="+number));
  if(b.credit_source){
   links.append(ext("原文",b.credit_source),ext("出版方原图",b.publisher_image),ext("CC BY 4.0","https://creativecommons.org/licenses/by/4.0/"));
  }
  caption.append(links);fig.append(link,caption);wrap.append(fig);return wrap;
 }
 function reference(b,wrap){
  const p=E("p","reference-row");
  const m=b.text.match(/https?:\/\/\S+|(?<=DOI: )10\.\d{4,9}\/\S+/);
  if(!m)p.textContent=b.text;
  else{
   const v=m[0].replace(/[.。]+$/,"");
   p.append(b.text.slice(0,m.index),ext(v,v.startsWith("http")?v:"https://doi.org/"+v,"ref-source"),b.text.slice(m.index+v.length));
  }
  const number=b.text.match(/^\[(\d+)\]/);
  if(number)p.append("　",ext("引文与依据","./study-v32.html?reference="+number[1]+"#index","citation-audit"));
  wrap.append(p);return wrap;
 }
 function crosslinks(body,blocks){
  const index=new Map();
  const elements=new Map([...body.querySelectorAll("[data-block-id]")].map(n=>[n.dataset.blockId,n]));
  for(const b of blocks){
   if(b.kind==="figure"||b.kind==="caption")index.set(b.text.split("　")[0],b.id);
   if(b.kind==="reference")index.set(b.text.split("]")[0]+"]",b.id);
   if(b.equation_label)index.set("式（"+b.equation_label+"）",b.id);
   if(b.kind==="h2"||b.kind==="h3")index.set("第"+b.text.split(" ")[0]+"节",b.id);
  }
  const match=/\[\d+(?:[,\-–]\d+)*\]|(?:图|表)\d+-\d+|式（\d+-\d+）|第\d+(?:\.\d+)+节/g;
  function point(label,id){
   if(!id)return label;
   const a=E("a","thesis-crosslink",label);
   a.href=destination("block",id);a.dataset.target=id;
   a.title="转至"+(elements.get(id)?.innerText?.trim().slice(0,38)||label);
   return a;
  }
  for(const node of body.querySelectorAll('[data-block-kind="text"] > p:not(.reference-row),td,.fig-title')){
   let v=node.textContent,o=0;
   const frag=document.createDocumentFragment();
   for(const m of v.matchAll(match)){
    const label=m[0],prefix=v.slice(0,m.index);
    if(prefix.endsWith("原")||node.classList.contains("fig-title")&&!m.index)continue;
    frag.append(v.slice(o,m.index));
    if(label[0]==="["){
     const s=E(/(?:文献|见|资料|式)$/.test(prefix)||node.tagName==="TD"?"span":"sup");
     for(const token of label.split(/(\d+)/))if(token)s.append(point(token,index.get("["+token+"]")));
     frag.append(s);
    }else frag.append(point(label,index.get(label)));
    o=m.index+label.length;
   }
   if(o){frag.append(v.slice(o));node.replaceChildren(frag);}
  }
 }

 function evidenceNav(body,headings){
  const notes=[
   ["v32-6-end-015","选时与误差",[
    ["等帧数对照","4.6.3"],["联合选段","4.6.4"],["空间遗漏","4.6.5"],["图 4-10","./study-v32.html?figure=4-10#index"],["复算结果","https://github.com/g2066203208-beep/voxel-frontier/blob/6f2d190434a652b4a2ca68ef72d0c3c71cf538b0/research/wind-tower/manuscript-history/2026-12-30-hybrid-tower/results/allocation_verified.csv"]
   ]],
   ["v32-6-end-019","改型与校准",[
    ["加厚区分布","5.4.6"],["校准帧数","5.5.5"],["跨荷载反例","5.5.6"],["表 5-22","./study-v32.html?table=5-22#index"],["文献对照","https://github.com/g2066203208-beep/voxel-frontier/blob/6f2d190434a652b4a2ca68ef72d0c3c71cf538b0/research/wind-tower/manuscript-history/2026-12-30-hybrid-tower/source/evidence/claims.md"]
   ]]
  ];
  for(const [id,topic,refs] of notes){
   const target=body.querySelector("#current-"+id);if(!target)continue;
   const subnav=E("nav","evidence-strip");subnav.setAttribute("aria-label",topic+"的对照材料");
   subnav.append(E("b","",topic));
   for(const [label,key] of refs){
    if(/^[0-9]/.test(key)){
     const link=E("a","",label);
     link.href=destination("section",key);link.dataset.target=headings.find(h=>h.text.startsWith(key+" ")).id;
     subnav.append(link);
    }else subnav.append(ext(label,key,"evidence-anchor"));
   }
   target.append(subnav);
  }
 }

 function inlineIndices(body){
  for(const p of body.querySelectorAll('[data-block-kind="text"] > p:not(.reference-row)')){
   for(const text of [...p.childNodes]){
    if(text.nodeType!==3)continue;
    const nodes=document.createDocumentFragment();
    let found=false;
    scholarlyRuns(text.data,t=>nodes.append(t),(base,suffix)=>{
     const v=E("var","inline-variable",base);
     v.append(E("sub","",suffix));nodes.append(v);found=true;
    });
    if(found)text.replaceWith(nodes);
   }
  }
 }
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
   table.append(body);
   if(rows[0]?.length>=6)table.classList.add("wide");
   if(rows[0]?.length<=3)table.classList.add("descriptive");
   for(const cell of table.querySelectorAll("th"))cell.scope="col";
   scroll.tabIndex=0;
   scroll.append(table);wrap.append(scroll);return wrap;
  }
  if(b.equation_latex){
   const line=E("div","current-equation"),formula=E("div","current-equation-formula"),label=E("span","current-equation-label",b.equation_label?"（"+b.equation_label+"）":"");
   formula.dataset.latex=b.equation_latex;
   if(window.katex){try{window.katex.render(b.equation_latex,formula,{throwOnError:true,displayMode:true,output:"htmlAndMathml",trust:false,strict:"ignore"});}catch(error){formula.textContent=b.equation_latex;formula.classList.add("equation-render-error");console.error("CURRENT_EQUATION_ERROR",b.id,error.message);}}
   else{formula.textContent=b.equation_latex;formula.classList.add("equation-render-error");}
   line.append(formula,label);wrap.append(line);return wrap;
  }
  if(b.figure_asset)return figureBlock(b,wrap);
  if(b.kind==="reference")return reference(b,wrap);
  const kind={h1:"h2",h2:"h3",h3:"h4"}[b.kind];
  const node=E(kind||"p",kind?"thesis-"+kind:b.kind==="caption"?"caption":"",b.text||"");
  if(b.kind==="caption" && b.en){
   const english=E("span","en-caption","Table "+b.text.match(/\d+-\d+/)[0]+"  "+b.en);
   english.lang="en";node.append(english);
  }
  if(b.role==="note"||/^注[　： ]/.test(b.text))wrap.classList.add("table-note");
  if(b.kind==="text" && /^\[\d+\]/.test(b.text))node.className="reference-row";
  if(b.kind==="text" && b.text?.includes("\n")){
   for(const part of b.text.split(/\n+/).filter(Boolean))wrap.append(E("p","",part));
  }else wrap.append(node);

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
  if(version!==edition)throw Error("发布正在切换，请刷新后再读");

  const front=doc.chapters.find(c=>c.id==="front").blocks;
  const headings=chapters.flatMap(c=>c.blocks.filter(b=>["h1","h2","h3"].includes(b.kind)));
  const entries=front.slice(11);
  if(entries.length!==headings.length || entries.some((b,i)=>b.text.trim()!==headings[i].text.trim()))throw Error("目录与正文不一致");
  const stamp=(node,b)=>{
    node.dataset.blockId=b.id;node.dataset.blockKind=b.kind;node.id="current-"+b.id;return node;
  };
  const title=E("header","edition-title");
  const meta=E("div","edition-meta");
  for(const i of [1,0,3])meta.append(stamp(E("span","",front[i].text),front[i]));
  meta.append(E("span","",version));
  title.append(meta,stamp(E("h1","",front[2].text),front[2]));
  const zh=title.querySelector("h1");
  const segments=["风与地震荷载作用下","钢—混凝土混合塔筒","动力响应及结构性能研究"];
  if(zh.textContent===segments.join(""))zh.replaceChildren(...segments.map(t=>E("span","",t)));
  const en=E("div","title-english",doc.title_en);en.lang="en";title.append(en);
  const route=E("nav","result-links");
  route.setAttribute("aria-label","研究内容定位");
  const entriesToVisit=[["4.6","4.6　风震组合选时"],["5.4.6","5.4.6　加厚区应力"],["5.5","5.5　改型校准"],["6.2","6.2　两项创新"]];
  for(const [section,label] of entriesToVisit){
   const el=E("a","",label),target=headings.find(h=>h.text.startsWith(section+" "));
   el.href=destination("section",section);el.dataset.target=target.id;route.append(el);
  }
  title.append(route);
  const toolbar=E("nav","reader-jump");
  toolbar.setAttribute("aria-label","论文阅读导航");
  const select=E("select");
  select.setAttribute("aria-label","跳转至章节或小节");
  const begin=E("button","","回到题名");begin.type="button";
  const go=node=>{
   if(!node||!node.isConnected)return;
   node.scrollIntoView({block:"start",behavior:"instant"});
   node.tabIndex=-1;
   node.focus({preventScroll:true});
  };
  begin.onclick=()=>go(title);
  const toc=E("details","edition-toc");
  toc.append(stamp(E("summary","",front[10].text),front[10]));
  const contents=E("div","edition-toc-list");
  for(const heading of [front[4],front[7],...headings]){
   const line=E("option","",(heading.kind==="h1"?"":heading.kind==="h2"?"　":"　　　")+heading.text);
   line.value=heading.id;select.append(line);
  }
  select.onchange=()=>go(document.getElementById("current-"+select.value));
  entries.forEach((entry,i)=>{
   const target=headings[i],button=stamp(E("button","toc-"+target.kind,entry.text.trim()),entry);
   button.type="button";button.append(E("span","folio",target.folio));
   button.onclick=()=>{
    toc.open=false;select.value=target.id;
    go(document.getElementById("current-"+target.id));
   };
   contents.append(button);
  });
  toc.append(contents);toolbar.append(select,toc,begin);
  toolbar.addEventListener("keydown",event=>{if(event.key==="Escape")toc.open=false;});
  toolbar.addEventListener("focusout",event=>{if(event.relatedTarget&&!toc.contains(event.relatedTarget))toc.open=false;});
  const abstracts=E("article","thesis-full-article abstracts");
  for(const b of front.slice(4,10)){
   const n=currentBlock(b);
   if(["b0141","b0142","b0143"].includes(b.id))n.lang="en";
   if(["b0140","b0143"].includes(b.id))n.classList.add("keyword-line");
   abstracts.append(n);
  }
  const body=E("div","thesis-all-chapters");
  for(const c of chapters){
   const section=E("section","thesis-chapter-section");section.id="manuscript-chapter-"+c.id;section.dataset.chapter=c.id;
   const article=E("article","thesis-full-article");article.dataset.source="current";article.dataset.chapter=c.id;
   for(const b of c.blocks){
    if(!b.id)throw Error("Missing block ID");
    const node=currentBlock(b);
    if(b.kind==="table" && article.lastChild?.dataset.blockKind==="caption"){
     node.querySelector("table").setAttribute("aria-labelledby",article.lastChild.id);
    }
    article.append(node);
   }
   section.append(article);body.append(section);
  }
  crosslinks(body,chapters.flatMap(c=>c.blocks));
  inlineIndices(body);
  evidenceNav(body,headings);
  content.replaceChildren(title,toolbar,abstracts,body);
  content.dataset.manuscriptSource=SOURCE;
  content.dataset.manuscriptVersion=version;
  content.dataset.sourceSha256=digest||"unavailable";
  content.dataset.blockCount=content.querySelectorAll("[data-block-id]").length;
  content.dataset.renderState="complete";
  const scrollables=[...body.querySelectorAll(".thesis-table-wrap,.current-equation-formula")];
  const resize=new ResizeObserver(()=>{
   if(!body.isConnected){resize.disconnect();return;}
   if(!body.offsetWidth)return;
   for(const element of scrollables){
    const overflow=element.scrollWidth>element.clientWidth+2;
    if(!element.closest(".current-manuscript-block").querySelector(".slide-note")){
     const tip=E("small","slide-note",element.matches(".thesis-table-wrap")?"↔ 左右滑动查看完整表格":"↔ 左右滑动查看完整公式");
     element.closest(".current-manuscript-block").prepend(tip);
    }
    element.closest(".current-manuscript-block").querySelector(".slide-note").hidden=!overflow;
    element.tabIndex=overflow?0:-1;
   }
  });
  resize.observe(body);
  const blocks=new Map([...content.querySelectorAll("[data-block-id]")].map(n=>[n.dataset.blockId,n]));
  const sectionById=new Map();
  const bySection=new Map();
  for(const [i,c] of chapters.entries()){
    for(const b of c.blocks){
      let s=null;
      if(b.kind==="h1")s=b.text==="参考文献"?"references":String(i+1);
      else if(b.kind==="h2"||b.kind==="h3")s=b.text.split(" ")[0];
      if(s){bySection.set(s,b.id);sectionById.set(b.id,s);}
    }
  }
  function urlFor(id){const key=sectionById.get(id);return key?destination("section",key):destination("block",id);}
  const jump=id=>{
   if(!id)go(title);
   const n=blocks.get(id);if(!n)return;
   if(content.closest("[hidden]"))return;
   go(n);
   if(headingIds.has(id))select.value=id;
  };
  const headingIds=new Set([...select.options].map(item=>item.value));
  const visit=(id,source)=>{
    if(!document.contains(content))return;
    if(source)history.replaceState(history.state,"",urlFor(source));
    const url=id?urlFor(id):destination("block","");
    if(url!==location.href)history.pushState(null,"",url);
    toc.open=false;
    jump(id);
  };
  const openLocation=()=>{
   if(!toolbar.isConnected){window.removeEventListener("popstate",openLocation);return;}
   if(location.hash!=="#thesis"||content.closest("[hidden]"))return;
   const q=new URLSearchParams(location.search);
   const id=q.get("block")||bySection.get(q.get("section"));
   jump(id);
  };
  content.addEventListener("click",evt=>{
   const a=evt.target.closest("a[data-target]");
   if(!a||evt.button||evt.ctrlKey||evt.metaKey||evt.shiftKey||evt.altKey)return;
   evt.preventDefault();
   visit(a.dataset.target,a.closest(".current-manuscript-block")?.dataset.blockId);
  });
  begin.onclick=()=>visit(null);
  select.onchange=()=>visit(select.value);
  [...contents.children].forEach((item,i)=>{item.onclick=()=>visit(headings[i].id);});
  window.addEventListener("popstate",openLocation);
  const navItems=new Map([...select.options].map(o=>[o.value,blocks.get(o.value)]));
  let scheduled=false;
  const sync=()=>{
   if(!toolbar.isConnected){window.removeEventListener("scroll",sync);return;}
   if(scheduled||toc.open||!toolbar.offsetWidth)return;
   scheduled=true;
   requestAnimationFrame(()=>{
    let value=front[4].id;
    for(const [id,node] of navItems){if(!node||node.getBoundingClientRect().top>177)break;value=id;}
    select.value=value;scheduled=false;
   });
  };
  window.addEventListener("scroll",sync,{passive:true});
  const query=new URLSearchParams(location.search);
  if(location.hash==="#thesis" && (query.get("block")||query.get("section"))){
   // Wait for the font metrics and the horizontal overflow hints before navigating.
   const start=location.href;
   requestAnimationFrame(()=>document.fonts.ready.then(()=>requestAnimationFrame(()=>{
    if(start===location.href&&toolbar.isConnected)openLocation();
   })));
  }
  const dismiss=event=>{
    if(!toolbar.isConnected){document.removeEventListener("pointerdown",dismiss);return;}
    if(!toc.contains(event.target))toc.open=false;
  };
  document.addEventListener("pointerdown",dismiss);
 }
 async function show(container){
  if(!container)return;
  const controls=E("nav","thesis-version-controls"),current=E("button","thesis-chapter-tab","当前修订正文"),historical=E("button","thesis-chapter-tab","历史六章原稿"),editor=E("a","thesis-chapter-tab","编辑当前正文");
  current.type=historical.type="button";current.dataset.thesisMode="current";historical.dataset.thesisMode="historical";editor.href="./manuscript-workbench.html";
  controls.setAttribute("aria-label","当前正文与历史档案切换");controls.append(current,editor,historical);
  const status=E("p","thesis-source-line"),content=E("div","current-thesis-content");container.replaceChildren(controls,status,content);
  let version=0;
  async function select(mode){
   const request=++version;current.disabled=true;historical.disabled=true;container.dataset.thesisMode=mode;
   current.setAttribute("aria-pressed",String(mode==="current"));historical.setAttribute("aria-pressed",String(mode==="historical"));
   const note=document.getElementById("publication-status-note");if(note)note.hidden=mode==="historical";
   status.hidden=mode==="current";
   status.textContent=status.hidden?"":"历史六章原稿，仅作版本对照。点击「当前修订正文」返回本次论文。";
   content.replaceChildren(E("p","thesis-loading","读取正文…"));content.dataset.renderState="loading";
   try{if(mode==="current")await loadCurrent(content);else{for(const k of ["manuscriptSource","manuscriptVersion","blockCount","sourceSha256"])delete content.dataset[k];await legacyShow(content);if(request===version)content.dataset.renderState="historical";}}
   catch(error){if(request===version){content.replaceChildren(E("p","evidence-error","正文读取失败："+error.message));content.dataset.renderState="failed";}console.error("CURRENT_MANUSCRIPT_ERROR",error);}
   finally{if(request===version){current.disabled=false;historical.disabled=false;}}
  }
  current.onclick=()=>select("current");historical.onclick=()=>select("historical");await select("current");
 }
 api.showLegacy=legacyShow;api.showCurrent=show;api.show=show;
})();
