"use strict";
/* Jiayu Thesis Workbench — current source + browser patches, shared live print renderer.
 * In-browser edits are local until the owner explicitly publishes with GitHub credentials.
 * The token is held only in the active in-memory dialog; never saved to storage.
 */
(()=>{
const $=id=>document.getElementById(id);
const LEGACY=new URLSearchParams(location.search).get('version')==='legacy';
const SOURCE=LEGACY?'./editor-data/manuscript-v8-bem.json':'./editor-data/manuscript-advisor-v31.json';
const PDF='./downloads/10MW-thesis-v8r9-he28-20261123.pdf';
const WORD_PARTS=Array.from({length:15},(_,i)=>'./downloads/10MW-thesis-v8r9-he28-20261123.part'+String(i+1).padStart(2,'0')+'.bin');
const DRIVE_WORD='https://docs.google.com/document/d/1KbJ-KUWdEdQsmjow1yFd4Vb40icm7bWL/edit';
const REMOTE='https://api.github.com/repos/g2066203208-beep/voxel-frontier/contents/public/thesis-studio/editor-data/'+(LEGACY?'owner-published-draft.json':'owner-published-draft-advisor-v31.json');
const REMOTE_PUBLIC='./editor-data/'+(LEGACY?'owner-published-draft.json':'owner-published-draft-advisor-v31.json');
const STORE_KEY=LEGACY?'jy-thesis-word-editor-v1':'jy-thesis-advisor-v31';
const DB_NAME=LEGACY?'jy-thesis-editor':'jy-thesis-editor-advisor-v31';
const state={source:null,chapter:'03',patches:{},versions:[],baseSha:'',lastSaved:0,dirty:false,db:null,remoteSha:null,search:'',focusBlock:null};
let saveTimer=null,toastTimer=null;
const E=(tag,className,text)=>{const el=document.createElement(tag);if(className)el.className=className;if(text!==undefined)el.textContent=String(text);return el;};
const fmt=t=>new Date(t).toLocaleString('zh-CN',{hour12:false});
const blocks=()=>state.source?.chapters.flatMap(c=>c.blocks)||[];
const originals=new Map();
function toast(message){const t=$('toast');t.textContent=message;t.hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>t.hidden=true,3600);}
function status(message,dirty=false){const target=$('save-state');target.lastChild.textContent=message;target.querySelector('.save-dot').style.background=dirty?'#e6bb79':'#8dc7a9';}
function sourceText(b){return b.kind==='table'?b.rows:b.text;}
function valueFor(b){const patch=state.patches[b.id];return patch?patch.value:sourceText(b);}
function equal(a,b){return JSON.stringify(a)===JSON.stringify(b);}
function getChapter(id){return state.source.chapters.find(c=>c.id===id);}
function dirtyCount(){return Object.keys(state.patches).length;}
function updateCounter(){$('edit-counter').textContent=dirtyCount()+'处修改';}
function prepare(){originals.clear();state.source.chapters.forEach(c=>c.blocks.forEach(b=>originals.set(b.id,b)));}
async function openDB(){return new Promise(resolve=>{if(!('indexedDB' in window))return resolve(null);try{const req=indexedDB.open(DB_NAME,1);req.onupgradeneeded=()=>{if(!req.result.objectStoreNames.contains('kv'))req.result.createObjectStore('kv');};req.onsuccess=()=>resolve(req.result);req.onerror=()=>resolve(null);}catch{resolve(null);}})}
async function readStore(key){if(state.db){try{return await new Promise((resolve,reject)=>{const q=state.db.transaction('kv','readonly').objectStore('kv').get(key);q.onsuccess=()=>resolve(q.result);q.onerror=()=>reject(q.error);});}catch{}}
 try{const x=localStorage.getItem(STORE_KEY+':'+key);return x?JSON.parse(x):null;}catch{return null;}}
async function writeStore(key,data){if(state.db){try{await new Promise((resolve,reject)=>{const txn=state.db.transaction('kv','readwrite');txn.objectStore('kv').put(data,key);txn.oncomplete=resolve;txn.onerror=()=>reject(txn.error);});return true;}catch{}}
 try{localStorage.setItem(STORE_KEY+':'+key,JSON.stringify(data));return true;}catch{return false;}}
async function persist(){clearTimeout(saveTimer);saveTimer=null;state.lastSaved=Date.now();const data={schema:1,base_sha256:state.baseSha,manuscript_version:paperVersion(),patches:state.patches,chapter:state.chapter,saved_at:state.lastSaved};const ok=await writeStore('draft',data);if(ok){state.dirty=false;status('已自动保存 · 本机');$('autosave-time').textContent='本地保存 '+fmt(state.lastSaved);}else{status('浏览器存储失败，请立即导出',true);toast('自动保存失败：请使用「导出修改备份」');}}
function scheduleSave(){schedulePreview();state.dirty=true;status('正在保存草稿…',true);updateCounter();clearTimeout(saveTimer);saveTimer=setTimeout(persist,480);}
function changeBlock(id,value){const orig=originals.get(id);if(!orig)return;if(equal(sourceText(orig),value))delete state.patches[id];else state.patches[id]={value};if(orig.kind==='h1'){renderNav();const c=getChapter(state.chapter);if(c)$('current-chapter').textContent=chapterTitle(c);}scheduleSave();}
function renderNav(){const nav=$('chapter-list');nav.replaceChildren();for(const ch of state.source.chapters){const b=E('button','chapter-btn'+(ch.id===state.chapter?' selected':''));b.type='button';b.dataset.chapter=ch.id;const num=E('span','chapter-no',ch.id==='front'?'序':ch.id);const title=E('span','chapter-name',ch.id==='front'?'前置内容':chapterTitle(ch).replace(/^第.{1,3}章\s*/,''));const meta=E('span','chapter-meta',ch.blocks.length+'段');b.append(num,title,meta);b.addEventListener('click',()=>navigate(ch.id));nav.append(b);} $('nav-count').textContent=state.source.chapters.length+'部分';}
function pasteText(e){e.preventDefault();const txt=(e.clipboardData||window.clipboardData).getData('text/plain');document.execCommand('insertText',false,txt);}
function makeEditable(block,value,className,onInput){const el=E('div',className,value);el.contentEditable='true';el.setAttribute('role','textbox');el.setAttribute('aria-label','可编辑论文正文');el.setAttribute('spellcheck','false');el.dataset.block=block.id;el.addEventListener('paste',pasteText);el.addEventListener('input',()=>onInput(el.innerText.replace(/\r/g,'')));el.addEventListener('focus',()=>{state.focusBlock=block.id;});return el;}
function blockNode(b){const value=valueFor(b),changed=!!state.patches[b.id];if(b.kind==='table'){
  const wrap=E('div','table-wrap'+(changed?' edited':''));wrap.dataset.block=b.id;const table=E('table');(value||[]).forEach((row,ri)=>{const tr=E('tr');row.forEach((v,ci)=>{const cell=E('td','',v);cell.contentEditable='true';cell.setAttribute('role','textbox');cell.setAttribute('aria-label',`第${ri+1}行第${ci+1}列表格单元格`);cell.addEventListener('paste',pasteText);cell.addEventListener('input',()=>{const source=valueFor(b);const edited=source.map(a=>a.slice());edited[ri][ci]=cell.innerText;changeBlock(b.id,edited);wrap.classList.toggle('edited',!!state.patches[b.id]);});tr.append(cell);});table.append(tr);});wrap.append(table);return wrap;
 }
 const wrap=E('div','paper-block kind-'+b.kind+(changed?' edited':''));wrap.dataset.block=b.id;
 if(b.equation_latex){
  const line=E('div','v7-equation');
  const formula=E('span','v7-formula');
  if(window.katex)window.katex.render(b.equation_latex,formula,{throwOnError:false,displayMode:true});
  else formula.textContent=b.equation_latex;
  line.append(formula,E('span','v7-equation-number','（'+b.equation_label+'）'));
  wrap.append(line);return wrap;
 }

 if(b.figure_asset){const fig=E('figure','thesis-inline-figure');const img=E('img');img.src=b.figure_asset;img.alt=b.figure_caption_match||String(value);img.loading='lazy';img.dataset.figure=(String(value).match(/^图\d+-\d+/)||[b.id])[0];fig.append(img);wrap.append(fig);}
 const edit=makeEditable(b,value,'editable',next=>{changeBlock(b.id,next);wrap.classList.toggle('edited',!!state.patches[b.id]);});wrap.append(edit);
 if(b.has_math||b.has_media)wrap.append(E('div','media-note','本段含图件或公式，请与历史原稿核对。'));
 return wrap;
}
function navigate(id,focus=null){const c=getChapter(id);if(!c)return;state.chapter=id;$('current-chapter').textContent=chapterTitle(c);const headBlock=c.id==='front'?null:c.blocks.find(b=>b.kind==='h1');const visibleHead=headBlock?valueFor(headBlock):c.title;const chapterHeading=$('chapter-heading');chapterHeading.textContent=visibleHead;chapterHeading.contentEditable=headBlock?'true':'false';chapterHeading.setAttribute('spellcheck','false');chapterHeading.onpaste=headBlock?pasteText:null;chapterHeading.oninput=headBlock?()=>changeBlock(headBlock.id,chapterHeading.innerText):null;$('chapter-foot').textContent=id==='front'?'前置内容':'第'+id+'章';$('chapter-subtitle').textContent=`本部分共${c.blocks.length}个可核对文本/表格区块。点击任何段落即可在线修改；修改实时保存在本浏览器。`;
 const host=$('document-body'),frag=document.createDocumentFragment();for(const b of c.blocks){if(headBlock&&b.id===headBlock.id)continue;frag.append(blockNode(b));if(c.id==='front'&&b.id==='b0010'){appendLiveTOC(frag);break;}}host.replaceChildren(frag);renderNav();$('editing-scroll').scrollTop=0;
 history.replaceState(null,'',location.pathname+(id==='front'?'#front':'#chapter-'+id));
 if(focus){requestAnimationFrame(()=>{const target=Array.from(host.querySelectorAll('[data-block]')).find(el=>el.dataset.block===focus);if(target){target.scrollIntoView({behavior:'smooth',block:'center'});target.classList.add('selected-search');setTimeout(()=>target.classList.remove('selected-search'),2400);}});}
 scheduleChapterOnly();updatePreview(focus||(id==='front'?'front':'chapter-'+id));}
function scheduleChapterOnly(){const last=state.lastSaved;if(last&&!state.dirty){clearTimeout(saveTimer);saveTimer=setTimeout(persist,1000);}}
function fullText(b){const v=valueFor(b);return b.kind==='table'?v.flat().join(' '):String(v);}
function search(query){const q=query.trim().toLowerCase(),wrap=$('results-wrap'),out=$('search-results');out.replaceChildren();wrap.hidden=!q;if(!q)return;const matches=[];for(const ch of state.source.chapters){for(const b of ch.blocks){const text=fullText(b);if(text.toLowerCase().includes(q))matches.push({ch,b,text});}}$('search-count').textContent=matches.length+'处';matches.slice(0,80).forEach(({ch,b,text})=>{const btn=E('button','result');const where=E('b','',ch.id==='front'?'前置内容':ch.id+'章');const excerpt=E('small','',text.length>96?text.slice(0,96)+'…':text);btn.append(where,excerpt);btn.onclick=()=>navigate(ch.id,b.id);out.append(btn);});if(matches.length>80)out.append(E('p','foot-title','仅显示前80项结果'));}
function modal(title){$('modal-title').textContent=title;$('modal-body').replaceChildren();$('modal').hidden=false;return $('modal-body');}
function closeModal(){$('modal').hidden=true;}
function paragraph(parent,text,cls=''){parent.append(E('p',cls,text));}
function link(parent,label,url,download=false){const a=E('a','dialog-link',label);a.href=url;if(download)a.download='';else{a.target='_blank';a.rel='noopener noreferrer';}parent.append(a);return a;}
function button(parent,label,callback,cls=''){const b=E('button',cls,label);b.type='button';b.addEventListener('click',callback);parent.append(b);return b;}
function saveBlob(fileName,blob){const url=URL.createObjectURL(blob),a=E('a');a.href=url;a.download=fileName;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),5000);}
function exportJSON(){saveBlob('10MW混塔论文_在线修订备份_'+new Date().toISOString().slice(0,10)+'.json',new Blob([JSON.stringify({schema:1,base_sha256:state.baseSha,source:state.source.source,patches:state.patches,exported_at:new Date().toISOString()},null,2)],{type:'application/json'}));toast('已导出可恢复的修改备份');}

function renderPaper(source,patches,chapterId,assetURL,mathHTML){
 const esc=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
 const val=b=>patches[b.id]?.value??(b.kind==="table"?b.rows:b.text);
 const txt=v=>esc(v).replace(/\n/g,"<br>");
 const attr=b=>' id="'+esc(b.id)+'" data-block="'+esc(b.id)+'"';
 const chapterHead=c=>c.blocks.find(b=>b.kind==="h1");
 const toc=(source.chapters||[]).filter(c=>c.id!=="front").flatMap(c=>c.blocks.filter(b=>["h1","h2","h3"].includes(b.kind)));
 const title=val(source.chapters.find(c=>c.id==="front").blocks.find(b=>b.id==="b0002"));
 const css=`@page{size:A4;margin:35mm 32mm}
*{box-sizing:border-box}html{background:#e9eeed;color:#111}body{width:min(100%,210mm);margin:0 auto;background:white;padding:24px 24px 40px;font-family:"Times New Roman","SimSun","Songti SC","Noto Serif CJK SC",serif;font-size:12pt;line-height:20pt;overflow-wrap:anywhere;font-weight:400}
h1,h2,h3{font-family:"SimHei","Heiti SC","Noto Sans CJK SC",sans-serif;font-weight:700;line-height:1.45;break-after:avoid;page-break-after:avoid}h1{text-align:center;font-size:18pt;margin:22pt 0 16pt}h2{font-size:16pt;margin:16pt 0 8pt}h3{font-size:14pt;margin:12pt 0 6pt}p{margin:0;text-align:justify;text-indent:2em;white-space:normal;orphans:2;widows:2}.cover{text-align:center;min-height:180mm;display:flex;flex-direction:column;justify-content:center;gap:22pt}.cover p{text-indent:0;text-align:center}.cover .school{font-size:24pt;font-weight:700;line-height:1.45}.cover .degree{font-size:21pt;line-height:1.5;font-weight:700}.cover .paper-title{font-size:18pt;line-height:1.55;font-weight:700}.cover .date{font-size:14pt;margin-top:32pt}
.paper-unit{margin-bottom:16pt}.front-part{margin:15pt 0}.keywords{text-indent:0;margin-top:10pt}.ref{text-indent:-2em;padding-left:2em;font-size:10.5pt;line-height:16pt;text-align:left}.toc-entry{display:block;color:inherit;text-decoration:none;text-align:left;margin:2pt 0;line-height:18pt}.toc-h1{font-weight:700}.toc-h2{padding-left:1em}.toc-h3{padding-left:2em}
figure{margin:10pt 0 12pt;text-align:center;break-inside:avoid;page-break-inside:avoid}figure img{display:block;max-width:100%;max-height:170mm;height:auto;object-fit:contain;margin:0 auto}figcaption,.caption{text-align:center;font-size:10.5pt;line-height:16pt;margin:5pt 0;text-indent:0;break-after:avoid;page-break-after:avoid}
.table-wrap{margin:6pt 0 12pt;max-width:100%}table{width:100%;border-collapse:collapse;border-top:1.4pt solid #111;border-bottom:1.4pt solid #111;font-size:10.5pt;line-height:15pt;table-layout:auto}thead{display:table-header-group}thead th{font-weight:700;border-bottom:.7pt solid #111}td,th{padding:3pt 4pt;vertical-align:top;text-align:left;word-break:normal;overflow-wrap:anywhere}tr{break-inside:avoid;page-break-inside:avoid}.wide-table{font-size:9pt;line-height:13pt}.equation{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:6pt;margin:7pt 0;break-inside:avoid;page-break-inside:avoid}.equation-math{min-width:0;overflow-x:auto;text-align:center}.equation-math .katex-display{margin:0}.equation-number{white-space:nowrap;font-size:11pt}.equation-fallback{font-size:10pt;white-space:pre-wrap;color:#555;overflow-wrap:anywhere}.note{color:#666;font-size:10pt;text-indent:0;line-height:15pt}
@media screen and (min-width:770px){body{padding:35mm 32mm;min-height:297mm;box-shadow:0 0 10px #0002}}@media screen and (max-width:500px){body{padding:16px;font-size:10.5pt;line-height:17pt}h1{font-size:16pt}h2{font-size:14pt}h3{font-size:12pt}table{font-size:9pt;line-height:13pt}td,th{padding:2pt}.wide-table{font-size:8pt;line-height:11pt}.table-wrap{overflow-x:auto}.cover{min-height:70vh}}
@media print{html,body{background:white}body{width:auto;max-width:none;padding:0;margin:0;font-size:12pt;line-height:20pt;box-shadow:none}.paper-unit,.front-part{break-before:page;page-break-before:always;margin:0}.paper-unit:first-child,.cover:first-child{break-before:auto;page-break-before:auto}.cover{min-height:205mm;break-after:auto}.equation-math{overflow:visible}h1{margin-top:0}.table-wrap{overflow:visible}.note{display:none}}`;
 function block(b){
  const v=val(b);
  if(b.kind==="table"){
   if(!Array.isArray(v)||!v.length)return "";
   return '<div class="table-wrap"'+attr(b)+'><table'+(v[0].length>6?' class="wide-table"':'')+'><thead><tr>'+v[0].map(c=>'<th scope="col">'+txt(c)+'</th>').join("")+'</tr></thead><tbody>'+v.slice(1).map(r=>'<tr>'+r.map(c=>'<td>'+txt(c)+'</td>').join("")+'</tr>').join("")+'</tbody></table></div>';
  }
  if(b.equation_latex){
   let rendered="";
   try{rendered=mathHTML(b.equation_latex)||"";}catch{}
   if(!rendered)rendered='<div class="equation-fallback">'+esc(b.equation_latex)+'（公式渲染不可用）</div>';
   return '<div class="equation"'+attr(b)+'><div class="equation-math">'+rendered+'</div><span class="equation-number">'+esc(b.equation_label?"（"+b.equation_label+"）":v)+'</span></div>';
  }
  if(b.figure_asset){const url=assetURL(b.figure_asset);return '<figure'+attr(b)+'>'+(url?'<img src="'+esc(url)+'" alt="'+esc(v)+'">':'<p class="note">图件地址不可用</p>')+'<figcaption>'+txt(v)+'</figcaption></figure>';}
  if(["h1","h2","h3"].includes(b.kind))return '<'+b.kind+attr(b)+'>'+txt(v)+'</'+b.kind+'>';
  const cls=b.kind==="caption"||b.kind==="figure"?'caption':b.style==="参考文献"?'ref':/^(关键词|Keywords)\s*[:：]/i.test(String(v))?'keywords':'';
  return '<p'+attr(b)+(cls?' class="'+cls+'"':'')+'>'+txt(v)+'</p>';
 }
 function front(c){
  let out='<section class="cover" id="front">';
  const coverClass={b0000:"school",b0001:"degree",b0002:"paper-title",b0008:"date"};
  let inCover=true;
  for(const b of c.blocks){
   if(inCover&&coverClass[b.id]){out+='<p'+attr(b)+' class="'+coverClass[b.id]+'">'+txt(val(b))+'</p>';continue;}
   if(inCover){out+='</section>';inCover=false;}
   if(b.id==="b0010"){
    out+='<section class="front-part">'+block(b);
    for(const t of toc){const tag=chapterId==="front"?"div":"a";out+='<'+tag+' class="toc-entry toc-'+t.kind+'"'+(tag==="a"?' href="#'+esc(t.id)+'"':'')+'>'+txt(val(t))+'</'+tag+'>';}
    out+='</section>';break;
   }
   if(b.kind==="h1"){if(b.id!=="b0138")out+='</section>';out+='<section class="front-part">'+block(b);}else out+=block(b);
  }
  if(inCover)out+='</section>';
  return out;
 }
 let content="";
 for(const c of source.chapters.filter(c=>!chapterId||c.id===chapterId)){
  if(c.id==="front"){content+=front(c).replace('<section class="front-part"><h1 id="b0010"','</section><section class="front-part"><h1 id="b0010"');continue;}
  content+='<section class="paper-unit" id="chapter-'+esc(c.id)+'">'+(chapterHead(c)?'':'<h1>'+esc(c.title)+'</h1>')+c.blocks.map(block).join("")+'</section>';
 }
 const katexCSS=assetURL("./vendor/katex/katex.min.css");
 return '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+esc(title)+'</title>'+(katexCSS?'<link rel="stylesheet" href="'+esc(katexCSS)+'">':'')+'<style>'+css+'</style></head><body>'+content+'</body></html>';
}
function paperVersion(){return state.source?.online_revision?.version||'当前文稿';}
function chapterTitle(c){if(c.id==='front')return c.title;const h=c.blocks.find(b=>b.kind==='h1');return h?String(valueFor(h)):c.title;}
function assetURL(path){try{const u=new URL(path,location.href);return /^https?:$/.test(u.protocol)?u.href:'';}catch{return '';}}
function paperHTML(chapterId=null){return renderPaper(state.source,state.patches,chapterId,assetURL,latex=>window.katex?window.katex.renderToString(latex,{throwOnError:false,displayMode:true,trust:false,strict:'ignore'}):'');}
let previewTimer=null,previewChapter=null,fullPreviewUrl=null,previewKey=null,previewSerial=0,previewPending=null;
function positionPreview(){
 const frame=$('pdf-frame'),p=previewPending;
 if(!frame||!p)return;
 try{
  const d=frame.contentDocument,w=frame.contentWindow;
  if(!d?.body||d.body.dataset.previewSerial!==String(p.serial))return;
  if(p.target){const el=d.getElementById(p.target);if(!el)return;el.scrollIntoView({block:'start',behavior:'instant'});}
  else w.scrollTo(0,p.pos);
  previewPending=null;
 }catch{}
}
function updatePreview(target=null){
 clearTimeout(previewTimer);previewTimer=null;if(!state.source)return;
 const frame=$('pdf-frame');if(!frame)return;
 const version=paperVersion(),count=dirtyCount(),chapterChanged=previewChapter!==state.chapter;
 const key=JSON.stringify(state.patches);
 if(!target&&chapterChanged)target=state.chapter==='front'?'front':'chapter-'+state.chapter;
 let pos=0;try{pos=frame.contentWindow.scrollY||0;}catch{}
 previewChapter=state.chapter;
 const small=$('preview-version')||document.querySelector('.preview-bar small');
 if(small)small.textContent=version+' · 全文 · '+(count?count+'处草稿修改':'当前正文');
 const label=$('manuscript-version')||document.querySelector('.left-top .eyebrow');
 if(label)label.textContent='MANUSCRIPT · '+version;
 frame.title='当前论文全文排版预览 · '+version;
 if(previewKey===key){
  if(target){previewPending={serial:previewSerial,target,pos};positionPreview();}
  return;
 }
 previewKey=key;
 const serial=++previewSerial;
 previewPending={serial,target:target||previewPending?.target||null,pos};
 frame.onload=()=>positionPreview();
 frame.srcdoc=paperHTML().replace('<body>','<body data-preview-serial="'+serial+'">');
 // Resolve navigation without requiring every remote figure to finish loading.
 let attempts=0;
 const locate=()=>{if(serial!==previewSerial||!previewPending)return;positionPreview();if(previewPending&&++attempts<80)setTimeout(locate,100);};
 locate();
}
function schedulePreview(){clearTimeout(previewTimer);previewTimer=setTimeout(()=>updatePreview(),350);}
function fullPreviewLink(){if(!state.source)return '';if(fullPreviewUrl)URL.revokeObjectURL(fullPreviewUrl);fullPreviewUrl=URL.createObjectURL(new Blob([paperHTML()],{type:'text/html;charset=utf-8'}));return fullPreviewUrl;}
function openFullPreview(){const url=fullPreviewLink();if(!url)return;const a=E('a');a.href=url;a.target='_blank';a.rel='noopener';document.body.append(a);a.click();a.remove();}
function appendLiveTOC(host){const wrap=E('div','live-toc');wrap.append(E('p','media-note','目录随正文标题自动更新；正式页码在终稿分页后核定。'));for(const c of state.source.chapters.filter(c=>c.id!=='front'))for(const b of c.blocks.filter(b=>['h1','h2','h3'].includes(b.kind))){const line=E('button','toc-line toc-'+b.kind,String(valueFor(b)));line.type='button';line.addEventListener('click',()=>navigate(c.id,b.id));wrap.append(line);}host.append(wrap);}
async function resetToPublished(){if(!confirm('保存当前草稿快照，然后读取当前网站发布稿？'))return;await snapshot();state.patches=(await loadPublishedDraft())||{};await persist();navigate(state.chapter);toast('已读取当前网站发布正文；本机修改已保存为快照');}

function asMarkdown(ch){const lines=[];if(ch.id!=='front'&&!ch.blocks.some(b=>b.kind==='h1'))lines.push('# '+chapterTitle(ch),'');for(const b of ch.blocks){const v=valueFor(b);if(ch.id==='front'&&b.id==='b0010'){lines.push('# '+v,'');for(const c of state.source.chapters.filter(c=>c.id!=='front'))for(const h of c.blocks.filter(x=>['h1','h2','h3'].includes(x.kind)))lines.push(' '.repeat(h.kind==='h1'?0:h.kind==='h2'?2:4)+'- '+valueFor(h));lines.push('');break;}if(b.kind==='table'){if(!v.length)continue;const esc=c=>String(c).replace(/\|/g,'\\|').replace(/\n/g,' ');lines.push('| '+v[0].map(esc).join(' | ')+' |','| '+v[0].map(()=>'---').join(' | ')+' |');v.slice(1).forEach(row=>lines.push('| '+row.map(esc).join(' | ')+' |'));lines.push('');}else{const mark=b.kind==='h1'?'# ':b.kind==='h2'?'## ':b.kind==='h3'?'### ':'';if(b.figure_asset)lines.push('!['+v+']('+new URL(b.figure_asset,location.href).href+')','');if(b.equation_latex)lines.push('$',b.equation_latex,'$','');lines.push(mark+v,'');if(b.has_math||b.has_media)lines.push('<!-- 该段原Word包含非文字对象：须参照原稿 -->','');}}return lines.join('\n');}
function exportMarkdown(all=false){const cs=all?state.source.chapters:[getChapter(state.chapter)];saveBlob('10MW混塔论文_'+(all?'全部章节':'章节'+state.chapter)+'_编辑稿.md',new Blob([cs.map(asMarkdown).join('\n\n---\n\n')],{type:'text/markdown;charset=utf-8'}));toast('已下载Markdown编辑稿');}
function exportHTML(){saveBlob('混合式风力机塔筒论文_'+paperVersion()+'_当前全文.html',new Blob([paperHTML()],{type:'text/html;charset=utf-8'}));toast('已导出当前全文；浏览器打开后可打印为PDF');}
async function snapshot(){await persist();const versions=await readStore('versions:'+state.baseSha)||[];versions.unshift({id:Date.now(),saved_at:new Date().toISOString(),patches:JSON.parse(JSON.stringify(state.patches)),count:dirtyCount()});state.versions=versions.slice(0,15);await writeStore('versions:'+state.baseSha,state.versions);toast('版本快照已保存，可从历史记录恢复');}
function viewHistory(){const body=modal('本地修订历史');paragraph(body,'修改自动保存；手动快照保存独立历史版本，最多保留15个。全部历史只在当前浏览器中。');if(!state.versions.length)paragraph(body,'暂无历史快照。');state.versions.forEach((v,i)=>{const d=E('div','version-item');d.append(E('b','',fmt(v.id)+' · '+v.count+'处修改'));button(d,'恢复此版本',async()=>{if(!confirm('恢复将替换当前编辑草稿。建议先导出JSON备份。确定继续？'))return;state.patches=JSON.parse(JSON.stringify(v.patches));closeModal();navigate(state.chapter);await persist();toast('已恢复历史版本');});body.append(d);});button(body,'立即保存当前快照',async()=>{await snapshot();viewHistory();},'primary');button(body,'保存快照并恢复当前发布正文',async()=>{closeModal();await resetToPublished();});readStore('legacy-draft').then(old=>{if(old&&old.base_sha256!==state.baseSha){paragraph(body,'检测到旧版论文母本的草稿，已与新版隔离保留，不会被自动覆盖。');button(body,'下载旧版草稿备份JSON',()=>{const data={...old,legacy_backup:true,exported_at:new Date().toISOString()};saveBlob('10MW混塔论文_旧版草稿_升级前备份.json',new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));});}});}
function viewExport(){const body=modal('导出与下载 · '+paperVersion());paragraph(body,'当前正文与右侧预览采用同一排版。全文预览包含本机草稿修改；可用浏览器打印为PDF。历史文件不是当前版。');button(body,'打开当前全文预览 / 打印PDF',openFullPreview,'primary');button(body,'导出当前全文 HTML',exportHTML);button(body,'导出全部章节 Markdown',()=>exportMarkdown(true));button(body,'导出当前章节 Markdown',()=>exportMarkdown(false));button(body,'导出修改备份 JSON（可恢复）',exportJSON);paragraph(body,'历史档案','fineprint');link(body,'历史 V25（PDF）','./downloads/10 MW级预应力分节混合塔架风震响应及干接缝验算边界研究.pdf',true);link(body,'历史母本 PDF',PDF,true);link(body,'2026-11-21历史Word备份（Google Drive；需访问权限）',DRIVE_WORD);paragraph(body,'重排后的当前稿尚未生成新版原生Word，HTML不是正式DOCX。正式送审页码、页眉页脚、院校扉页与字体需按研究生院模板另行核验。','fineprint');}
function viewSource(){const b=modal('当前论文与版本信息'),s=state.source.source;paragraph(b,'当前发布母本：'+paperVersion()+'；本机叠加修改 '+dirtyCount()+' 处。');paragraph(b,'历史Word来源：'+s.name);paragraph(b,'Word原件 SHA256：');b.append(E('code','',s.sha256));paragraph(b,'右侧始终显示当前完整论文，左侧章节导航自动定位；全文预览、HTML导出均从当前正文与草稿生成。纸张分页、正式页眉页脚及封面字段仍需学校模板校核。');button(b,'保存快照并恢复当前发布正文',resetToPublished);link(b,'查看历史母本 PDF',PDF,true);}
async function publishDialog(){const body=modal('GitHub 授权发布与读取');paragraph(body,'普通编辑只保存在本机。此功能可将当前修改同步至网站公开GitHub仓库，跨设备读取，但内容对所有人可见。需要你自己的细粒度GitHub访问令牌（仅授予该仓库 Contents 写权限）。');paragraph(body,'令牌不写入浏览器本地存储，也不会上传到论文文件中。网页为静态页面，没有自动登录或后台协作服务。','fineprint');const label=E('label','','GitHub访问令牌（仅本次操作）');body.append(label);const field=E('input');field.type='password';field.placeholder='github_pat_…';field.autocomplete='off';body.append(field);const notice=E('p','fineprint','公开发布会把当前论文修改内容作为JSON提交到公共仓库的main分支；提交后任何人都可以阅读。');body.append(notice);const confirmWrap=E('label');confirmWrap.style.display='flex';confirmWrap.style.gap='8px';confirmWrap.style.alignItems='center';const check=E('input');check.type='checkbox';check.style.width='auto';check.style.margin='0';confirmWrap.append(check,E('span','','我同意将当前草稿修改公开发布至GitHub'));body.append(confirmWrap);button(body,'发布当前草稿到GitHub（公开）',async()=>{const token=field.value.trim();if(!token||!check.checked){toast('请提供GitHub令牌并明确确认公开发布');return;}await persist();const backup={schema:1,base_sha256:state.baseSha,manuscript_version:paperVersion(),patches:state.patches,exported_at:new Date().toISOString(),warning:'PUBLIC DRAFT: latest manuscript edits; not independently verified scientific results'};const btn=body.querySelector('.primary');btn.disabled=true;btn.textContent='正在核验远端版本并提交…';try{const headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'};
 let sha=state.remoteSha;
 if(sha===null){const rr=await fetch(REMOTE+'?ref=main',{headers,cache:'no-store'});if(rr.status===200){const existing=await rr.json();sha=existing.sha;}else if(rr.status!==404)throw Error('读取远端失败 HTTP '+rr.status);}
 const payload={message:'docs(thesis): publish browser-edited manuscript snapshot '+new Date().toISOString().slice(0,19),content:base64Unicode(JSON.stringify(backup)),branch:'main'};if(sha)payload.sha=sha;
 const res=await fetch(REMOTE,{method:'PUT',headers:{...headers,'Content-Type':'application/json'},body:JSON.stringify(payload)});const result=await res.json();if(!res.ok)throw Error('GitHub拒绝发布 '+res.status+': '+(result.message||'未知错误'));
 state.remoteSha=result.content.sha;closeModal();status('已提交GitHub公开草稿');toast('GitHub提交成功；网站部署仍须等待Pages完成');}
 catch(e){toast(e.message);btn.disabled=false;btn.textContent='重试发布（先核对权限与冲突）';}
 },'primary');button(body,'读取网站现有公开草稿',async()=>{try{const r=await fetch(REMOTE_PUBLIC+'?v='+Date.now(),{cache:'no-store'});if(!r.ok)throw Error('当前网站尚无已发布草稿');const data=await r.json();if(data.base_sha256!==state.baseSha||(data.manuscript_version&&data.manuscript_version!==paperVersion()))throw Error('公开稿与当前母本版本不同，已拒绝覆盖');if(!confirm('读取公开稿会覆盖本机当前未发布的编辑，请先导出备份。继续？'))return;state.patches=data.patches||{};await persist();closeModal();navigate(state.chapter);toast('已读取网站已发布版本');}catch(e){toast(e.message);}});}
function base64Unicode(s){const bytes=new TextEncoder().encode(s);let result='';const step=4096;for(let i=0;i<bytes.length;i+=step){result+=String.fromCharCode(...bytes.subarray(i,i+step));}return btoa(result);}
async function loadZip(){if(window.JSZip)return window.JSZip;await new Promise((resolve,reject)=>{const scr=E('script');scr.src='./vendor/jszip.min.js';scr.onload=resolve;scr.onerror=()=>reject(Error('Word导出组件无法加载，请使用JSON备份导出'));document.head.append(scr);});return window.JSZip;}
const W_NS='http://schemas.openxmlformats.org/wordprocessingml/2006/main';
function replaceXmlText(parent,newText,doc){let nodes=Array.from(parent.getElementsByTagNameNS(W_NS,'t'));
 if(!nodes.length){let target=parent;if(parent.localName==='tc'){target=Array.from(parent.children).find(n=>n.localName==='p');if(!target){target=doc.createElementNS(W_NS,'w:p');parent.append(target);}}
 const run=doc.createElementNS(W_NS,'w:r');const t=doc.createElementNS(W_NS,'w:t');t.setAttribute('xml:space','preserve');t.textContent=newText;run.append(t);target.append(run);return;}
 const parts=nodes.map(n=>n.textContent),old=parts.join('');if(old===newText)return;
 let prefix=0;while(prefix<old.length&&prefix<newText.length&&old[prefix]===newText[prefix])prefix++;
 let suffix=0;while(suffix<old.length-prefix&&suffix<newText.length-prefix&&old[old.length-1-suffix]===newText[newText.length-1-suffix])suffix++;
 const middle=newText.slice(prefix,newText.length-suffix);let offset=0,inserted=false;
 for(let i=0;i<nodes.length;i++){const text=parts[i],end=offset+text.length;
 const left=text.slice(0,Math.max(0,Math.min(text.length,prefix-offset)));
 const suffixStart=old.length-suffix;
 const right=text.slice(Math.max(0,Math.min(text.length,suffixStart-offset)));
 let content=left;
 if(!inserted&&(end>prefix||i===nodes.length-1)){content+=middle;inserted=true;}
 content+=right;nodes[i].textContent=content;nodes[i].setAttribute('xml:space','preserve');offset=end;}
}
function patchDocxXml(xml){const parser=new DOMParser(),doc=parser.parseFromString(xml,'application/xml');if(doc.getElementsByTagName('parsererror').length)throw Error('Word原稿XML无法解析');const body=doc.getElementsByTagNameNS(W_NS,'body')[0];if(!body)throw Error('缺少Word正文XML');const children=Array.from(body.children);let applied=0,warnings=[];
 for(const [id,change] of Object.entries(state.patches)){const orig=originals.get(id);if(!orig){warnings.push('缺失区块 '+id);continue;}const el=children[orig.word_body_index];if(!el){warnings.push('定位区块失败 '+id);continue;}if(orig.kind==='table'){
 if(el.localName!=='tbl'){warnings.push('表格顺序不匹配 '+id);continue;}
 const rows=Array.from(el.children).filter(x=>x.localName==='tr');change.value.forEach((row,ri)=>{if(!rows[ri])return;const cells=Array.from(rows[ri].children).filter(x=>x.localName==='tc');row.forEach((text,ci)=>{if(!cells[ci])return;const old=(orig.rows?.[ri]||[])[ci];if(text!==old)replaceXmlText(cells[ci],text,doc);});});applied++;
 }else{if(el.localName!=='p'){warnings.push('段落顺序不匹配 '+id);continue;}if(orig.has_math||orig.has_media){warnings.push('含复杂图件或公式的段落需人工核查 '+id);}replaceXmlText(el,change.value,doc);applied++;}}
 return {xml:new XMLSerializer().serializeToString(doc),applied,warnings};}
async function exportHostedDOCX(){
  if(state.source.online_revision)return toast('当前修订稿尚未生成对应原生Word。请导出当前HTML或Markdown；历史Word不代表当前正文。');
  status('正在下载工作室原版Word（约40 MB）…',true);
  try{
    const chunks=new Array(WORD_PARTS.length);
    let completed=0;
    await Promise.all(Array.from({length:4},(_,worker)=>(async()=>{
      for(let i=worker;i<WORD_PARTS.length;i+=4){
        const response=await fetch(WORD_PARTS[i],{cache:'force-cache'});
        if(!response.ok)throw Error('下载原版Word分片'+String(i+1)+'失败，HTTP '+response.status);
        chunks[i]=await response.arrayBuffer();
        completed++;
        status('正在读取Word原稿 '+completed+'/'+WORD_PARTS.length+'…',true);
      }
    })()));
    const blob=new Blob(chunks,{type:'application/vnd.openxmlformats-officedocument.wordprocessingml.document'});
    if(blob.size!==state.source.source.bytes)throw Error('下载文件不完整：预期'+state.source.source.bytes+'字节，实际'+blob.size+'字节');
    const original=new File([blob],'原版完整论文.docx',{type:blob.type});
    await exportDOCX(original);
  }catch(error){
    status('原版Word下载失败 · 草稿未丢失',true);
    toast(error.message+'；可使用本地原版Word导出');
  }
}
async function exportDOCX(file){if(!file)return;if(state.source.online_revision){$('word-file').value='';return toast('当前正文结构已与历史Word母本不同，不能将局部改写冒充完整新版DOCX。请导出当前HTML或Markdown；历史原件保留。');}const name=file.name.toLowerCase();if(!name.endsWith('.docx'))return toast('请选择.docx原格式文件');status('正在生成修订版Word…',true);try{const JSZip=await loadZip();const buffer=await file.arrayBuffer();const digest=await crypto.subtle.digest('SHA-256',buffer);const sha=Array.from(new Uint8Array(digest),x=>x.toString(16).padStart(2,'0')).join('');if(sha!==state.baseSha)throw Error('选取的Word不是本编辑器的原始母本，已拒绝写入以防段落错位。请使用2026-11-21精修版Word。');const zip=await JSZip.loadAsync(buffer);const source=zip.file('word/document.xml');if(!source)throw Error('所选文件不是有效Word DOCX');const xml=await source.async('string');const result=patchDocxXml(xml);zip.file('word/document.xml',result.xml);const output=await zip.generateAsync({type:'blob',compression:'DEFLATE',compressionOptions:{level:5}});saveBlob('10MW混塔论文_在线修改版_'+new Date().toISOString().slice(0,10)+'.docx',output);status('Word已生成 · 请复核排版');toast(`Word已导出，已写入${result.applied}处修改${result.warnings.length?'；部分复杂对象请核验':''}`);}catch(e){status('Word导出失败 · 草稿仍在本机');toast(e.message);}finally{$('word-file').value='';}}
async function loadPublishedDraft(){
 try{
  const response=await fetch(REMOTE_PUBLIC+'?rev=20261123',{cache:'no-store'});
  if(!response.ok)return null;
  const data=await response.json();
  if(data.schema!==1||data.base_sha256!==state.baseSha||(data.manuscript_version&&data.manuscript_version!==paperVersion())||!data.patches||typeof data.patches!=='object')return null;
  const result={};
  for(const [id,patch] of Object.entries(data.patches)){
   const original=originals.get(id);
   if(!original)continue;
   if(original.kind==='table'){if(!Array.isArray(patch?.value)||patch.value.length!==original.rows.length||!patch.value.every((row,i)=>Array.isArray(row)&&row.length===original.rows[i].length&&row.every(v=>typeof v==='string')))continue;}else if(typeof patch?.value!=='string')continue;
   result[id]={value:patch.value};
  }
  return result;
 }catch(error){console.warn('公开校订稿不可读取，沿用原始母本和本地修改',error);return null;}
}
async function init(){try{const response=await fetch(SOURCE,{cache:'no-store'});if(!response.ok)throw Error('论文Word文本数据不可读取，HTTP '+response.status);const sourceBytes=await response.arrayBuffer();state.source=JSON.parse(new TextDecoder().decode(sourceBytes));if(!state.source.chapters||![7,8].includes(state.source.chapters.length))throw Error('论文章节源不完整');state.baseSha=state.source.online_revision?Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',sourceBytes)),x=>x.toString(16).padStart(2,'0')).join(''):state.source.source.sha256;prepare();state.db=await openDB();const published=await loadPublishedDraft();if(published)state.patches=published;const saved=await readStore('draft');if(saved&&saved.base_sha256===state.baseSha){state.patches={...(published||{}),...(saved.patches||{})};state.chapter=saved.chapter||'03';state.lastSaved=saved.saved_at||0;}else if(saved&&saved.base_sha256&&saved.base_sha256!==state.baseSha){await writeStore('legacy-draft',saved);const oldVersions=await readStore('versions');if(oldVersions?.length)await writeStore('legacy-versions',oldVersions);toast('已保留旧版论文修改，请到「历史版本」下载升级前备份。');}state.versions=await readStore('versions:'+state.baseSha)||(saved?.base_sha256===state.baseSha?await readStore('versions'):null)||[];const m=location.hash.match(/^#chapter-(\d\d)$/);if(m&&getChapter(m[1]))state.chapter=m[1];if(location.hash==='#front')state.chapter='front';if(!getChapter(state.chapter))state.chapter=state.chapter==='07'&&getChapter('06')?'06':'03';renderNav();navigate(state.chapter);$('source-status').textContent=(state.source.online_revision?.version||'Word来源')+' · 正文指纹 '+state.baseSha.slice(0,16)+'… · '+state.source.chapters.length+'部分';status('已载入 '+paperVersion()+' · 草稿自动保存');$('autosave-time').textContent=state.lastSaved?'上次保存 '+fmt(state.lastSaved):'尚未修改';updateCounter();}
 catch(e){$('chapter-heading').textContent='加载失败';$('chapter-subtitle').textContent=e.message;status('文稿导入失败',true);console.error(e);}}
$('search').addEventListener('input',e=>search(e.target.value));
$('search').addEventListener('keydown',e=>{if(e.key==='Escape'){e.currentTarget.value='';search('');}});
$('history-button').addEventListener('click',viewHistory);
$('cloud-button').addEventListener('click',publishDialog);
$('export-menu').addEventListener('click',viewExport);
$('snapshot-button').addEventListener('click',snapshot);
$('source-button').addEventListener('click',viewSource);
$('preview-open').addEventListener('click',e=>{e.preventDefault();openFullPreview();});
$('pdf-toggle').addEventListener('click',()=>{if(window.matchMedia('(max-width:990px)').matches){openFullPreview();return;}document.body.classList.toggle('hide-preview');$('pdf-toggle').setAttribute('aria-pressed',String(!document.body.classList.contains('hide-preview')));});
$('focus-button').addEventListener('click',()=>{document.body.classList.toggle('focus');$('focus-button').textContent=document.body.classList.contains('focus')?'退出专注':'专注模式';});
$('word-file').addEventListener('change',e=>exportDOCX(e.target.files[0]));
$('modal-close').addEventListener('click',closeModal);
$('modal').addEventListener('click',e=>{if(e.target===$('modal'))closeModal();});
document.addEventListener('keydown',e=>{if(e.key==='Escape'){closeModal();return;}if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='s'){e.preventDefault();persist();toast('草稿已保存在当前浏览器');}else if(e.key==='/'&&!['INPUT','TEXTAREA'].includes(document.activeElement.tagName)&&!document.activeElement.isContentEditable){e.preventDefault();$('search').focus();}});
window.addEventListener('beforeunload',()=>{if(state.dirty){try{localStorage.setItem(STORE_KEY+':draft',JSON.stringify({schema:1,base_sha256:state.baseSha,patches:state.patches,chapter:state.chapter,saved_at:Date.now()}));}catch{}}});
init();
})();