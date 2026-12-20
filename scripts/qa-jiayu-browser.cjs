#!/usr/bin/env node
"use strict";
const assert=require("node:assert/strict");
const path=require("node:path");
const fs=require("node:fs");
const {chromium}=require("playwright");
const URL_SITE=process.env.STUDIO_BASE_URL||"https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/";
const out=path.join(process.cwd(),"artifacts","ui");
fs.mkdirSync(out,{recursive:true});
async function main(){
 const browser=await chromium.launch({headless:true,args:["--no-sandbox","--disable-dev-shm-usage"]});
 const page=await browser.newPage({viewport:{width:1440,height:900},deviceScaleFactor:1});
 const fail=[];
 page.on("pageerror",e=>{const trace=e.stack||e.message;fail.push("PAGE_ERROR "+trace);console.error("CHROMIUM_PAGE_ERROR",trace)});
 page.on("response",r=>{
  if(r.status()===404&&r.url().includes(new URL(URL_SITE).pathname))fail.push("MISSING_ASSET "+r.url());
 });
 const response=await page.goto(URL_SITE,{waitUntil:"domcontentloaded",timeout:60000});
 assert.equal(response.status(),200,"site HTTP 200");
 await page.locator("#module-grid .module-card").first().waitFor({timeout:30000});
 const originalButtons=page.locator(".doc-access[data-open-document]");
 assert.equal(await originalButtons.count(),3,"three original document reader entries on homepage");
 assert.deepEqual((await originalButtons.evaluateAll(nodes=>nodes.map(x=>x.dataset.openDocument))).sort(),["he-thesis","jiayu-eia","jiayu-gov"],"each original document entry retains correct identity");
 console.log("HOME_ORIGINALS_OK",await originalButtons.count(),"all research access entries",await page.locator(".doc-access").count());
 assert.equal((await page.locator(".metric-grid").count()),0,"remove vanity metrics");
 assert.equal((await page.locator(".original-source-preview").count()),0,"no distracting embedded PDF thumbnails on homepage");
 await page.locator("#featured-figures .figure-card").first().waitFor({timeout:18000});
 const homePictures=await page.locator("#featured-figures .figure-card img").count();
 assert.ok(homePictures>=2,"homepage must actually display scientific figures, not blank cards");
 await page.screenshot({path:path.join(out,"jiayu-home-desktop.png"),fullPage:true});
 // T091 direct original-data views: no GitHub navigation/download required.
 await page.locator('button[data-view="evidence"]').click();
 await page.locator("#evidence-view").waitFor({state:"visible",timeout:15000});
 await page.waitForFunction(()=>["complete","failed"].includes(document.querySelector("#evidence-reader")?.dataset.renderState),null,{timeout:60000});
 const sourceErrors=await page.locator("#evidence-reader .evidence-error").allTextContents();
 assert.equal(await page.locator("#evidence-reader").getAttribute("data-render-state"),"complete","original sources render or explicitly disclose known absence; unexpected load errors: "+JSON.stringify(sourceErrors));
 assert.equal(await page.locator("#evidence-reader .evidence-error").count(),0,"no swallowed source fetch/table errors");
 const evidenceResponse=await page.request.get(new URL("./primary-data/manifest.json",URL_SITE).href);
 assert.ok(evidenceResponse.ok(),"original data manifest accessible");
 const evidenceManifest=await evidenceResponse.json();
 assert.equal(evidenceManifest.datasets.length,9,"nine archived source datasets retained");
 const expectedEvidenceIds=[...evidenceManifest.datasets.map(x=>x.id),"esm-full","model-92"].sort();
 const evidenceArticles=page.locator("#evidence-reader .evidence-record-full[data-evidence-id]");
 assert.equal(await evidenceArticles.count(),11,"nine source datasets plus waveform and model parameter archive rendered inline");
 assert.deepEqual((await evidenceArticles.evaluateAll(nodes=>nodes.map(x=>x.dataset.evidenceId))).sort(),expectedEvidenceIds,"all original dataset identities present exactly once");
 const era5Record=page.locator('#evidence-reader [data-evidence-id="era5-wind-bins"]');
 assert.equal(await era5Record.locator(".evidence-table tbody tr").count(),31,"ERA5 source bin table has exactly 31 rows; other source tables counted separately");
 const era5Note=evidenceManifest.datasets.find(x=>x.id==="era5-wind-bins").note;
 assert.ok((await era5Record.innerText()).includes(era5Note),"ERA5 original provenance and derived-data limitation are displayed verbatim");
 assert.ok(/184080/.test(era5Note.replace(/,/g,""))&&era5Note.includes("不是原始"),"derived 31-bin statistics are not falsely described as the complete raw ERA5 archive");
 await page.screenshot({path:path.join(out,"jiayu-era5-original-data.png"),fullPage:false});
 const esmRecord=page.locator('#evidence-reader [data-evidence-id="esm-full"]');
 await esmRecord.scrollIntoViewIfNeeded();
 if(!evidenceManifest.waveform.src){assert.equal(await esmRecord.locator('[data-evidence-availability="unarchived"]').count(),1,"missing full waveform is visibly disclosed, not fabricated");}
 const esmFigure=esmRecord.locator(".thesis-inline-figure img").first();
 await esmFigure.waitFor({timeout:25000});
 await esmFigure.scrollIntoViewIfNeeded();
 await page.waitForFunction(()=>{
   const x=document.querySelector('#evidence-reader [data-evidence-id="esm-full"] .thesis-inline-figure img');
   return x&&x.complete&&x.naturalWidth>300;
 },null,{timeout:30000});
 await page.screenshot({path:path.join(out,"jiayu-real-esm-3component-original.png"),fullPage:false});
 await page.locator('button[data-view="thesis"]').click();
 await page.locator("#thesis-view").waitFor({state:"visible",timeout:15000});
 await page.locator('#publication-status-note[data-revision="V31-R52-09"]').waitFor({timeout:15000});
 assert.equal(await page.locator('#publication-status-note nav a[href^="./downloads/V31-R52-09/"]').count(),5);
 await page.locator('#publication-status-note summary').click();
 assert.ok((await page.locator("#publication-status-note").innerText()).includes("匿名审阅稿，待师生核定"),"current review state is visible and does not relabel historical downloads as current");
 await page.locator('#thesis-reader .current-thesis-content[data-render-state="complete"]').waitFor({timeout:30000});
 assert.equal(await page.locator("#thesis-reader .thesis-chapter-section[data-chapter]").count(),6,"six canonical current chapters");
 const canonicalResponse=await page.request.get(new URL("./editor-data/manuscript-advisor-v31.json",URL_SITE).href);
 assert.ok(canonicalResponse.ok(),"canonical editor manuscript accessible");
 const canonicalBytes=await canonicalResponse.body();
 const canonical=JSON.parse(canonicalBytes.toString("utf8"));
 const canonicalHash=require("node:crypto").createHash("sha256").update(canonicalBytes).digest("hex");
 assert.equal(await page.locator("#thesis-reader .current-thesis-content").getAttribute("data-source-sha256"),canonicalHash,"homepage and editor read identical JSON bytes");
 const releaseResponse=await page.request.get(new URL("./review-status.json",URL_SITE).href);
 assert.ok(releaseResponse.ok());
 const release=await releaseResponse.json();
 assert.equal(release.source_sha256,canonicalHash);
 assert.equal(release.revision,canonical.online_revision.version);
 assert.equal(release.downloads.find(x=>x.href.endsWith("/Thesis.pdf")).detail,"157 页");
 assert.match(release.downloads.find(x=>x.href.endsWith("/Advisor.pdf")).detail,/^3 页/);
 assert.equal(await page.locator('#publication-status-note details a[href$="ADVISOR_REQUIREMENTS_MASTER.csv"]').count(),1);
 const sixChapters=canonical.chapters.filter(c=>["01","02","03","04","05","06"].includes(c.id));
 assert.equal(await page.locator("#thesis-reader .thesis-all-chapters .current-manuscript-block").count(),sixChapters.reduce((n,c)=>n+c.blocks.length,0),"all canonical blocks rendered, not old markdown excerpts");
 await page.locator('#thesis-reader .reader-jump select').selectOption(sixChapters[2].blocks[0].id);
 assert.ok(Math.abs((await page.locator('#manuscript-chapter-03').boundingBox()).y)<170,"chapter 3 scroll target");
 const currentChapter3=page.locator('#manuscript-chapter-03 .thesis-full-article');
 assert.ok((await currentChapter3.innerText()).length>12000,"complete current chapter 3 shown");
 const allBlocks=canonical.chapters.flatMap(c=>c.blocks);
 assert.equal(allBlocks.length,1066,"V31-R52-09 source block count");
 const frontTOC=canonical.chapters.find(c=>c.id==="front").blocks.slice(11);
 const headings=sixChapters.flatMap(c=>c.blocks.filter(b=>["h1","h2","h3"].includes(b.kind)));
 assert.equal(headings.length,109);
 assert.deepEqual(frontTOC.map(b=>b.text.trim()),headings.map(b=>b.text.trim()),"source TOC matches current headings");
 const selector="#thesis-reader .current-thesis-content";
 const rendered=page.locator(selector);
 assert.equal(await rendered.getAttribute("data-manuscript-version"),canonical.online_revision.version);
 assert.equal(await rendered.locator("[data-block-id]").count(),allBlocks.length);
 for(const [target,count] of [[".katex",66],["figure img",88],["table",79],[".reference-row",79],[".edition-toc-list button",109]]){
  assert.equal(await rendered.locator(target).count(),count,target);
 }
 const pairedTable=rendered.locator('[data-block-id="pairwind-main"] tbody tr');
 assert.equal(await pairedTable.count(),6,"six wind conditions");
 assert.ok((await pairedTable.last().innerText()).includes("1.1138"),"19.202 m/s 1ETM acceleration");
 const plot=rendered.locator('[data-block-id="pairwind-plot"] img');
 const pairedURL=new URL("./thesis-figures/V31-R52-09/paired.png",URL_SITE).href;
 assert.equal(await plot.getAttribute("src"),pairedURL);
 const plotResponse=await page.request.get(pairedURL);
 assert.ok(plotResponse.ok(),"paired plot exists");
 assert.equal(require("node:crypto").createHash("sha256").update(await plotResponse.body()).digest("hex"),"c252f7912236ea0ece8e28c84f337b1455ed0a8dcd30facc7151bfee60167d79");
 assert.equal(await rendered.locator(".edition-toc-list button").filter({hasText:"4.6.8 "}).count(),1);
 const gradient=await rendered.locator('[data-block-id="r54-height-gradient"]').innerText();
 assert.ok(gradient.includes("109.55 m")&&gradient.includes("5.39%"),"matched height result");
 assert.ok((await rendered.locator('[data-block-id="r54-height-phase"]').innerText()).includes("16.93%"),"matched acceleration change");
 const blockTexts=await rendered.locator(".thesis-all-chapters .current-manuscript-block").evaluateAll(els=>Object.fromEntries(els.map(e=>[e.dataset.blockId,e.textContent.replace(/\s/g,"")])));
 for(const b of sixChapters.flatMap(c=>c.blocks)){
  if(!b.equation_latex&&b.kind!=="table"&&b.text)assert.ok(blockTexts[b.id].includes(b.text.replace(/\s/g,"")),"source text for "+b.id);
 }
 assert.equal(await page.locator("#thesis-reader .equation-render-error").count(),0,"canonical equations render without suppressed errors");
 await page.locator('#thesis-reader [data-thesis-mode="historical"]').click();
 await page.locator('#thesis-reader .current-thesis-content[data-render-state="historical"]').waitFor({timeout:30000});
 assert.equal(await page.locator('#thesis-reader .thesis-full-article[data-source="loaded"]').count(),6,"all six original historical chapters remain separately readable");
 await page.locator('#thesis-reader [data-thesis-mode="current"]').click();
 await page.locator('#thesis-reader .current-thesis-content[data-render-state="complete"]').waitFor({timeout:30000});
 await page.locator('#thesis-reader .reader-jump select').selectOption(sixChapters[2].blocks[0].id);
 assert.ok(Math.abs((await page.locator('#manuscript-chapter-03').boundingBox()).y)<170,"chapter 3 scroll target");
 await page.screenshot({path:path.join(out,"jiayu-six-chapter-thesis-inline.png"),fullPage:false});
 await page.locator('button[data-view="windResource"]').click();
 const catalogResponse=await page.request.get(new URL("./data/catalog.json",URL_SITE).href);
 assert.ok(catalogResponse.ok(),"registered module source catalog available");
 const catalog=await catalogResponse.json();
 const windModule=catalog.modules.find(x=>x.id==="windResource");
 assert.ok(windModule,"registered wind-resource module exists");
 const tableSource=(windModule.links||[]).find(x=>x.kind!=="template"&&/\.(csv|tsv)$/i.test(x.url)&&x.url.includes("/voxel-frontier/blob/"));
 assert.ok(tableSource,"wind-resource module retains its original registered data table");
 const sourceDocument=page.locator('#module-view .record-source-workspace[data-module="windResource"] .record-document').filter({has:page.locator(".record-heading h2",{hasText:tableSource.label})});
 await sourceDocument.waitFor({timeout:30000});
 await sourceDocument.locator('.record-table tbody tr').first().waitFor({timeout:40000});
 assert.equal(await sourceDocument.getAttribute("data-source"),"loaded","registered research table actually fetched and rendered inline");
 assert.ok((await sourceDocument.locator('.record-table tbody tr').count())>=1,"original registered rows render without obsolete card navigation");
 await page.screenshot({path:path.join(out,"jiayu-research-source-inline.png"),fullPage:false});
 await page.locator('button[data-view="literature"]').click();
 await page.locator("#journal-original-pages .journal-page").first().waitFor({timeout:30000});
 assert.equal(await page.locator("#journal-original-pages .journal-paper").count(),8,"six development papers and two legally archived comparators");
 assert.equal(await page.locator("#journal-original-pages .journal-page").count(),40,"18+22 genuine PDF page images inline");
 assert.equal(await page.locator("#journal-original-pages .journal-paper").filter({has:page.locator(".journal-page")}).count(),2,"only two CC BY papers have full page images");
 assert.equal(await page.locator("#journal-original-pages a").count(),0,"journal original-page reader never navigates away");
 const firstJ=page.locator("#journal-original-pages .journal-original-sheet").first();
 await firstJ.scrollIntoViewIfNeeded();
 await page.waitForFunction(()=>{
  const n=document.querySelector("#journal-original-pages .journal-original-sheet");
  return n&&n.complete&&n.naturalWidth>300;
 },null,{timeout:30000});
 await page.screenshot({path:path.join(out,"jiayu-full-licensed-paper-page.png"),fullPage:false});
 await page.locator("#all-reference-corpus .corpus-file").first().waitFor({timeout:30000});
 assert.equal(await page.locator("#all-reference-corpus .corpus-file").count(),81,"all 81 archived reference records in page");
 assert.equal(await page.locator("#all-reference-corpus .corpus-open").count(),79,"79 existing PDF original sources individually accessible");
 assert.equal(await page.locator("#all-reference-corpus .corpus-master-row").count(),163,"all 163 academic bibliography records directly shown");
 assert.equal(await page.locator("#all-reference-corpus .corpus-scan-card").count(),395,"395 source sheets displayed without pagination");
 assert.equal(await page.locator("#all-reference-corpus a").count(),0,"complete corpus requires no links/downloads");
 await page.locator('#all-reference-corpus .corpus-file[data-ref="L040"] .corpus-open').click();
 await page.waitForFunction(()=>{
  const status=document.querySelector("#corpus-pdf-status")?.textContent||"";
  return status.includes("PDF.js已读取")||status.includes("失败");
 },null,{timeout:30000}).catch(()=>{});
 const pdfState=await page.locator("#corpus-pdf-status").innerText();
 console.log("REAL_ORIGINAL_PDF_STATUS",pdfState);
 if(!pdfState.includes("PDF.js已读取")){
  await page.screenshot({path:path.join(out,"jiayu-reference-pdf-failure-diagnostic.png"),fullPage:false});
  const detail=await page.locator("#corpus-pdf-pages").innerText();
  throw Error("Original indexed PDF not rendering: "+pdfState+" // "+detail.slice(0,700));
 }
 assert.ok((await page.locator("#corpus-pdf-pages .corpus-pdf-page").count())>=2,
   "real PDF continuous pages created after load");
 await page.locator("#corpus-pdf-page-1 canvas").waitFor({timeout:45000});
 assert.ok((await page.locator("#corpus-pdf-pages .corpus-pdf-page").count())>=2,
   "every genuine publisher PDF page has own position in continuous viewer");
 assert.equal(await page.locator("#corpus-fulltext-reader a").count(),0,
   "selected complete PDF pages have no external navigation or download anchor");
 await page.screenshot({path:path.join(out,"jiayu-81-archived-papers-inline.png"),fullPage:false});
 console.log("FULL_REFERENCE_CORPUS_OK: 81 PDF records, 79 indexed originals, 163 citations, 395 original sheets, PDF.js first real page rendered");
 await page.locator('button[data-view="overview"]').click();

 await page.locator('[data-open-document="jiayu-gov"]').click();
 await page.locator("#figures-view").waitFor({state:"visible",timeout:10000});
 await page.locator("#joint-atlas-gallery .atlas-journal-card").first().waitFor({timeout:30000});
 assert.equal(await page.locator("#joint-atlas-gallery .atlas-journal-card").count(),5,"five licensed journal originals are inlined");
 assert.equal(await page.locator("#joint-atlas-papers .atlas-paper").count(),24,"all 24 horizontal-joint papers displayed in original atlas");
 assert.equal(await page.locator("#atlas-complete-grid .atlas-file-card").count(),541,"all 541 archived original images rendered without pagination");
 assert.equal(await page.locator("#joint-atlas a").count(),0,"journal atlas has no offsite links or download anchors");
 assert.equal(await page.locator("#atlas-complete a").count(),0,"full original image reader has no navigation/download links");
 assert.equal(await page.locator("#joint-atlas .atlas-bibliography").getAttribute("open"),"","24 paper records expanded without click");
 const firstJournal=page.locator("#joint-atlas-gallery .atlas-journal-img").first();
 await firstJournal.scrollIntoViewIfNeeded();
 await page.waitForFunction(()=>{
  const x=document.querySelector("#joint-atlas-gallery .atlas-journal-img");
  return x?.complete&&x.naturalWidth>0;
 },null,{timeout:30000});
 assert.ok((await firstJournal.evaluate(x=>x.naturalWidth))>0,"pinned Springer original PNG actually loads");
 await page.screenshot({path:path.join(out,"jiayu-joint-original-inline.png"),fullPage:false});
 console.log("INLINE_ATLAS_OK: 5 journal figures, 24 papers, 541 complete image cards, original PNG decoded, no atlas links");
 assert.equal((await page.locator("#reader-doc-list .reader-doc").count()),3,"all PDF sources in reader");
 await page.waitForFunction(()=>{
  const canvas=document.getElementById("reader-canvas");
  const status=document.getElementById("reader-status");
  return canvas&&canvas.width>100&&canvas.height>100&&status&&status.textContent.includes("页");
 },null,{timeout:60000}).catch(async e=>{
  console.log("READER_STATUS",await page.locator("#reader-status").innerText());
  console.log("FALLBACK_NOTE",await page.locator("#reader-fallback-note").innerText());
  throw e;
 });
 let pageCount=await page.locator("#reader-total").innerText();
 console.log("PDF_READER_OK gov pages",pageCount);
 assert.ok(pageCount.includes("/"),"reader pagination visible");
 await page.locator("#reader-next").click();
 await page.waitForFunction(()=>document.getElementById("reader-page")?.value==="2",null,{timeout:15000});
 await page.locator("#reader-zoom-in").click();
 await page.waitForTimeout(500);
 assert.notEqual(await page.locator("#reader-zoom-label").innerText(),"适合宽度");
 await page.locator("#reader-text-mode").click();
 await page.locator("#reader-reflow").waitFor({state:"visible",timeout:15000});
 await page.locator("#reader-text-mode").click();
 await page.locator('#reader-doc-list .reader-doc[data-id="he-thesis"]').click();
 await page.waitForFunction(()=>{
  const status=document.getElementById("reader-status")?.textContent||"";
  const h=document.getElementById("reader-title")?.textContent||"";
  const stage=document.getElementById("reader-stage");
  const count=Number((document.getElementById("reader-total")?.textContent||"").replace(/[^0-9]/g,""));
  const canvas=document.getElementById("reader-canvas");
  return h.includes("何泽瑜")&&stage?.dataset.documentId==="he-thesis"&&count>=20
    &&/^第 \d+ \/ \d+ 页/.test(status)
    &&canvas?.width>100&&canvas.style.visibility==="visible";
 },null,{timeout:60000}).catch(async e=>{
  console.log("HE_READER_DIAGNOSTIC",await page.locator("#reader-title").innerText(),
    await page.locator("#reader-status").innerText(),
    await page.locator("#reader-total").innerText(),
    await page.locator("#reader-stage").getAttribute("data-document-id"));
  await page.screenshot({path:path.join(out,"jiayu-he-reader-failure-diagnostic.png"),fullPage:false});
  throw e;
 });
 await page.screenshot({path:path.join(out,"jiayu-reader-desktop.png"),fullPage:false});
 console.log("PDF_READER_OK genuine He thesis pages",await page.locator("#reader-total").innerText());
 // Modern public complete gallery has exactly 541 inline original cards, not hidden legacy paged UI.
 assert.equal(await page.locator("#atlas-complete-grid .atlas-file-card").count(),541);
 await page.locator("#atlas-complete-search").fill("RotD");
 assert.ok((await page.locator("#atlas-complete-grid .atlas-file-card").count())>0,"visible original figure search works");
 await page.locator("#atlas-complete-search").fill("");
 await page.screenshot({path:path.join(out,"jiayu-gallery-desktop.png"),fullPage:false});
 const mobile=await browser.newPage({viewport:{width:390,height:844},deviceScaleFactor:1});
 await mobile.goto(URL_SITE,{waitUntil:"domcontentloaded",timeout:60000});
 await mobile.locator("#module-grid .module-card").first().waitFor({timeout:30000});
 const size=await mobile.evaluate(()=>({scroll:document.documentElement.scrollWidth,visible:document.documentElement.clientWidth}));
 assert.ok(size.scroll-size.visible<=7,"mobile has no horizontal overflow: "+JSON.stringify(size));
 await mobile.screenshot({path:path.join(out,"jiayu-home-mobile.png"),fullPage:true});
 for(const [hash,section,asset] of [
  ["#literature","#all-reference-corpus","jiayu-literature-mobile.png"],
  ["#thesis","#thesis-reader","jiayu-thesis-mobile.png"],
  ["#evidence","#evidence-reader","jiayu-evidence-mobile.png"]
 ]){
   await mobile.goto(URL_SITE+hash,{waitUntil:"domcontentloaded",timeout:60000});
   await mobile.locator(section).waitFor({state:"visible",timeout:40000});
   const widths=await mobile.evaluate(()=>({scroll:document.documentElement.scrollWidth,
     viewport:document.documentElement.clientWidth,
     sheet:document.querySelector("main")?.scrollWidth||0}));
   assert.ok(widths.scroll-widths.viewport<=7,
     "390px mobile "+hash+" horizontal overflow: "+JSON.stringify(widths));
   await mobile.screenshot({path:path.join(out,asset),fullPage:false});
 }

 if(fail.length)throw Error("Browser errors:\n"+fail.slice(0,15).join("\n"));
 console.log("JIAYU_BROWSER_QA_PASS: homepage, PDF.js page render, navigation, zoom, text, He source, journal originals, full inline image atlas, gallery paging, 390px mobile");
 await browser.close();
}
main().catch(e=>{console.error(e);process.exit(1);});
