"use strict";
/* One current manuscript source for homepage and editor. Historical sources stay available. */
(function(){
 const api=window.JYThesisInline;
 if(!api||api.showCurrent)return;
 const legacyShow=api.show;
 const SOURCE="./editor-data/manuscript-advisor-v31.json";
 // Intrinsic width / height reserves the figure before lazy loading on chapter jumps.
 const aspect={
  "ch1-integrated-20261206-004": 1.9230769,
  "ch1-integrated-20261206-012": 0.7072503,
  "ch1-integrated-20261206-018": 1.1468591,
  "adv31-ch1-route-fig": 1.34,
  "r57-dimensioned-front-elevation": 0.4014337,
  "r16-cdp-figure": 1.6153846,
  "r57-prestress-anchorage-detail": 1.794702,
  "v11-mesh": 1.5483871,
  "b0219": 1.6089494,
  "b0237": 2.6428571,
  "b0240": 1.4927798,
  "ml18-fig9": 1.0483871,
  "ml18-fig10": 2.1134503,
  "a18-modal-fig": 1.6744186,
  "r53-mode-profile": 2.1372119,
  "reset-m-fit": 0.7310632,
  "reset-m-odb": 0.728972,
  "b0332": 1.8847943,
  "b0335": 1.7188953,
  "b0341": 1.7188953,
  "b0344": 0.8821605,
  "b0346": 0.9534609,
  "b0349": 1.7188953,
  "b0351": 1.673172,
  "b0354": 1.7188953,
  "wind36-v9-freq": 2.4634146,
  "wind-r11-006": 0.831143,
  "wind-r11-002": 1.834188,
  "wind-r11-004": 2.5623529,
  "wind-r21-fig6": 2.1124744,
  "wind36-v9-uvw": 1.6666667,
  "wind36-v9-kaimal": 2.5,
  "v8-012": 2.407767,
  "v8-022": 2.679659,
  "wind-r14-005": 1.9919192,
  "wind-r14-007": 1.7941771,
  "wind-r14-009": 2.0,
  "wind-r11-008": 1.8837209,
  "wind36-v9-sync": 1.4705882,
  "wind36-v9-stat": 2.8947368,
  "wind36-v9-psd": 3.0,
  "r55-rna-009": 1.4666667,
  "b0384": 1.9535135,
  "v11-validation": 1.5497896,
  "v25-wind-load-interface": 1.8,
  "eq-r10-010": 0.9571734,
  "eq-r10-012": 0.9571734,
  "eq-r10-016": 1.7621551,
  "eq-r10-024": 1.5938544,
  "s2-wind-fig": 2.4418605,
  "s2-seis-fig": 2.043956,
  "a18-moment-fig": 1.8888889,
  "v32-highwind-fig": 2.9090909,
  "v33-tower-fig": 1.5081967,
  "v33-seismic-fig": 1.5081967,
  "v34-rna-map-fig": 2.4761905,
  "v35-contribution-fig": 1.6666667,
  "r53-spectrum-fig": 2.286578,
  "deg26-8": 2.8947368,
  "results-4-2": 1.2301656,
  "v11-displacement1": 1.1268618,
  "v11-displacement2": 1.5017112,
  "v11-acceleration1": 1.1268618,
  "v11-acceleration2": 1.5017112,
  "ed10-fig-5-1": 2.0421456,
  "v17-designfig": 2.3076923,
  "v18-phasefig": 1.2857143,
  "v20-intensity": 2.4242424,
  "s3-height-fig": 1.7288136,
  "ar18-strength-fig": 2.1621622,
  "r52-spectrum": 1.8640674,
  "r53-wind-native": 1.5372218,
  "r53-eq-native": 1.5372218,
  "r54-height-fig": 1.2020922,
  "pairwind-plot": 1.1626617,
  "reuse17-flange-fig1": 2.4510638,
  "reuse17-flange-fig2": 2.4510638,
  "reuse17-flange-fig3": 2.4510638,
  "ret17-profile-fig": 1.4772727,
  "ret17-plastic-fig": 1.4772727,
  "ir17-fig6": 1.9574468,
  "ir17-fig7": 1.9574468,
  "ir17-fig8": 1.9574468,
  "native18-6": 1.2857143,
  "r52-anchor": 1.7222222,
  "r53-flange-history": 1.5877414,
  "r53-joint-native": 1.2857143,
  "r53-anchor-peeq": 2.6121134
};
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
   if(window.katex){try{window.katex.render(b.equation_latex,formula,{throwOnError:true,displayMode:true,output:"htmlAndMathml",trust:false});}catch(error){formula.textContent=b.equation_latex;formula.classList.add("equation-render-error");console.error("CURRENT_EQUATION_ERROR",b.id,error.message);}}
   else{formula.textContent=b.equation_latex;formula.classList.add("equation-render-error");}
   line.append(formula,label);wrap.append(line);return wrap;
  }
  if(b.figure_asset){
   const fig=E("figure","thesis-inline-figure"),img=E("img"),caption=E("figcaption","",b.text||b.figure_caption_match||"");
   const mirrors={"ch1-integrated-20261206-012":"dong-fig2.jpg","ch1-integrated-20261206-018":"xing-fig9.png"};
   const local=mirrors[b.id];
   const url=new URL(local?"./thesis-figures/V31-R52-06/"+local:b.figure_asset,location.href);
   if(!["http:","https:"].includes(url.protocol))throw Error("Unsafe figure source: "+b.id);
   if(aspect[b.id])img.style.aspectRatio=String(aspect[b.id]);
   img.src=url.href;img.alt=b.text||b.figure_caption_match||b.id;img.loading="lazy";img.decoding="async";
   img.addEventListener("error",()=>{wrap.dataset.figureStatus="failed";caption.append(document.createTextNode("［原图加载失败，未使用替代图］"));});
   img.addEventListener("load",()=>{wrap.dataset.figureStatus="loaded";});
   const link=E("a","original-figure");
   link.href=url.href;link.target="_blank";link.rel="noopener";
   link.title="在新窗口放大查看原图";
   if(local==="dong-fig2.jpg")link.classList.add("word-crop");
   link.append(img);
   if(local){
    const credit=E("a","original-credit","出版方原图 ↗");
    credit.href=b.figure_asset;credit.rel="noopener";credit.target="_blank";caption.append("　",credit);
   }
   fig.append(link,caption);wrap.append(fig);return wrap;
  }
  const kind={h1:"h2",h2:"h3",h3:"h4"}[b.kind];
  const node=E(kind||"p",kind?"thesis-"+kind:b.kind==="caption"?"caption":"",b.text||"");
  if(b.kind==="text" && /^\[\d+\]/.test(b.text))node.className="reference-row";
  if(b.kind==="text" && b.text?.includes("\n")){
   for(const part of b.text.split(/\n+/).filter(Boolean))wrap.append(E("p","",part));
  }else wrap.append(node);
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
  if(version!=="V31-R52-09-T1")throw Error("发布正在切换，请刷新后再读");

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
  const toolbar=E("nav","reader-jump");
  toolbar.setAttribute("aria-label","论文阅读导航");
  const select=E("select");
  select.setAttribute("aria-label","跳转至章节或小节");
  const begin=E("button","","回到题名");begin.type="button";
  const go=node=>{
   if(!node)return;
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
   button.type="button";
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
  content.replaceChildren(title,toolbar,abstracts,body);
  content.dataset.manuscriptSource=SOURCE;
  content.dataset.manuscriptVersion=version;
  content.dataset.sourceSha256=digest||"unavailable";
  content.dataset.blockCount=content.querySelectorAll("[data-block-id]").length;
  content.dataset.renderState="complete";
  const scrollables=[...body.querySelectorAll(".thesis-table-wrap,.current-equation-formula")];
  const resize=new ResizeObserver(()=>{
   if(!body.isConnected){resize.disconnect();return;}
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
  const navItems=new Map([...select.options].map(o=>[o.value,document.getElementById("current-"+o.value)]));
  let scheduled=false;
  const sync=()=>{
   if(!toolbar.isConnected){window.removeEventListener("scroll",sync);return;}
   if(scheduled || toc.open || !toolbar.offsetWidth)return;
   scheduled=true;
   requestAnimationFrame(()=>{
    let value=front[4].id;
    for(const [id,node] of navItems){if(!node||node.getBoundingClientRect().top>175)break;value=id;}
    select.value=value;scheduled=false;
   });
  };
  window.addEventListener("scroll",sync,{passive:true});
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
