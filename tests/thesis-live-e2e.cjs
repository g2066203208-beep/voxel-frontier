const { chromium } = require('playwright');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const path = require('node:path');
const SITE = 'https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/manuscript-workbench.html';
const studio=path.join(__dirname,'../public/thesis-studio');
const metadata=JSON.parse(fs.readFileSync(path.join(studio,'review-status.json'),'utf8'));
assert.match(metadata.current_text,/^editor-data\/manuscript-advisor-v[0-9]+\.json$/);
const sourceBytes=fs.readFileSync(path.join(studio,metadata.current_text));
assert.ok(sourceBytes.equals(fs.readFileSync(path.join(studio,'editor-data/latest-manuscript.json'))),'Latest manuscript must match the named edition');
const source=JSON.parse(sourceBytes.toString('utf8'));
const sourceSha=require('node:crypto').createHash('sha256').update(sourceBytes).digest('hex');
const version = source.online_revision?.version || '当前文稿';
assert.equal(metadata.revision,version,'Current manuscript and reader edition must agree');
assert.equal(metadata.source_sha256,sourceSha,'Current manuscript SHA-256 mismatch');
assert.equal(metadata.download_revision,version,'Word and PDF must match the reader edition');
for(const ext of ['pdf','docx']){
 const file=metadata.downloads.find(f=>f.href.endsWith('Thesis.'+ext));
 assert.equal(file?.href,'./downloads/'+version+'/Thesis.'+ext);
 const bytes=fs.readFileSync(path.join(studio,file.href));
 assert.equal(bytes.length,file.bytes);
 assert.equal(require('node:crypto').createHash('sha256').update(bytes).digest('hex'),file.sha256);
}
const allBlocks = source.chapters.flatMap(c=>c.blocks);
const titleBlock = allBlocks.find(b=>b.id==='b0002');
const delay = n => new Promise(resolve=>setTimeout(resolve,n));
const count = (s,re)=>(s.match(re)||[]).length;
(async()=>{
 const browser=await chromium.launch({headless:true});
 const context=await browser.newContext({acceptDownloads:true,viewport:{width:1600,height:1000}});
 const page=await context.newPage();
 const errors=[]; page.on('pageerror',e=>errors.push(e.message));
 const checks={}; let original=null,marker=null;
 try {
  let online=false;
  for(let k=0;k<30;k++){
   try{
    const response=await page.goto(SITE+'?verify='+Date.now()+'#front',{waitUntil:'domcontentloaded',timeout:20000});
    if(response?.status()===200){
     await page.locator('#chapter-list button[data-chapter="front"]').waitFor({timeout:8000});
     const meta=await page.locator('#source-status').innerText();
     const frame=page.locator('#pdf-frame');
     const raw=await frame.getAttribute('srcdoc')||'';
     const loaded=raw.includes('class="cover"')&&source.chapters.filter(c=>c.id!=='front').every(c=>raw.includes('id="chapter-'+c.id+'"'));
     if(meta.includes(version)&&meta.includes(sourceSha.slice(0,16))&&loaded&&await page.locator('#chapter-list button').count()===source.chapters.length){
      online=true;break;
     }
     console.log('Waiting for expected version and current preview',meta.slice(0,160),loaded);
    }
   }catch(e){console.log('Deployment retry:',e.message.slice(0,200));}
   await delay(10000);
  }
  assert.ok(online,'Expected manuscript version/live-preview deployment not loaded');
  checks.current_version_and_chapter_count=true;
  // Independently verify the downloads shown in the deployed workbench.
  for(const file of metadata.downloads.filter(f=>/\/Thesis\.(pdf|docx)$/.test(f.href))){
   const url=new URL(file.href,SITE).href;
   const href=await page.locator('#release-files a[href="'+file.href+'"]').evaluate(a=>a.href);
   assert.equal(href,url);
   const downloaded=await page.evaluate(async href=>{
    const res=await fetch(href,{cache:'no-store',signal:AbortSignal.timeout(90000)});
    if(!res.ok)throw Error('Download failed: '+href+' HTTP '+res.status);
    const bytes=await res.arrayBuffer();
    const digest=await crypto.subtle.digest('SHA-256',bytes);
    return {length:bytes.byteLength,hash:Array.from(new Uint8Array(digest),x=>x.toString(16).padStart(2,'0')).join('')};
   },href);
   assert.equal(downloaded.length,file.bytes);
   assert.equal(downloaded.hash,file.sha256);
  }
  checks.deployed_word_pdf_sha256=true;
  assert.ok(!(await page.locator('#pdf-frame').getAttribute('src')||'').includes('.pdf'));
  assert.ok((await page.locator('#preview-version').innerText()).includes(version));
  const edit=page.locator('.editable[data-block="b0002"]');
  original=await edit.innerText();
  const preview=page.frameLocator('#pdf-frame');
  assert.equal(await preview.locator('[data-block="b0002"]').innerText(),original);
  assert.equal(await preview.locator('section.cover').count(),1);
  checks.title_and_cover_synced=true;
  assert.equal(await preview.locator('section.paper-unit').count(),source.chapters.filter(c=>c.id!=='front').length);
  assert.equal(await preview.locator('figure img').count(),allBlocks.filter(b=>b.figure_asset).length);
  assert.equal(await preview.locator('table').count(),allBlocks.filter(b=>b.kind==='table').length);
  assert.equal(await preview.locator('.equation').count(),allBlocks.filter(b=>b.equation_latex).length);
  assert.equal(await preview.locator('.equation-math .katex').count(),allBlocks.filter(b=>b.equation_latex).length);
  checks.full_preview_includes_every_chapter_figure_table_equation=true;
  assert.equal(await page.locator('.live-toc .toc-line').count(),source.chapters.filter(c=>c.id!=='front').flatMap(c=>c.blocks.filter(b=>['h1','h2','h3'].includes(b.kind))).length);
  checks.live_toc_from_chapter_headings=true;
  marker='【E2E本机临时编辑-不公开】'+Date.now();
  await edit.fill(original+marker);
  await page.waitForFunction(m=>document.getElementById('pdf-frame')?.contentDocument?.querySelector('[data-block="b0002"]')?.textContent?.includes(m),marker,{timeout:15000});
  await page.getByText('已自动保存 · 本机',{exact:true}).waitFor({timeout:15000});
  checks.live_edit_and_autosave=true;
  await page.reload({waitUntil:'domcontentloaded'});
  await page.locator('.editable[data-block="b0002"]').waitFor({timeout:15000});
  assert.ok((await page.locator('.editable[data-block="b0002"]').innerText()).includes(marker));
  await page.waitForFunction(m=>document.getElementById('pdf-frame')?.contentDocument?.querySelector('[data-block="b0002"]')?.textContent?.includes(m),marker,{timeout:15000});
  checks.reload_retains_edit_and_preview=true;
  await page.locator('#snapshot-button').click();
  await page.locator('#history-button').click();
  await page.locator('#modal-body .version-item').first().waitFor({timeout:15000});
  checks.snapshot_created=true;
  await page.locator('#modal-close').click();
  const sample=source.chapters.find(c=>c.blocks.some(b=>b.figure_asset)&&c.blocks.some(b=>b.equation_latex)&&c.blocks.some(b=>b.kind==='table'));
  if(sample){
   await page.locator('#chapter-list button[data-chapter="'+sample.id+'"]').click();
   const sampleHead=sample.blocks.find(b=>b.kind==='h1');
   await preview.locator('[data-block="'+sampleHead.id+'"]').waitFor({timeout:15000});
   const section=preview.locator('#chapter-'+sample.id);
   assert.equal(await section.locator('figure img').count(),sample.blocks.filter(b=>b.figure_asset).length);
   assert.equal(await section.locator('table').count(),sample.blocks.filter(b=>b.kind==='table').length);
   assert.equal(await section.locator('.equation').count(),sample.blocks.filter(b=>b.equation_latex).length);
   assert.equal(await section.locator('.equation-math .katex').count(),sample.blocks.filter(b=>b.equation_latex).length,'Formula rendering unavailable');
   assert.equal(await preview.locator('section.cover').count(),1);
   assert.equal(await preview.locator('section.paper-unit').count(),source.chapters.filter(c=>c.id!=='front').length);
   await page.waitForFunction(id=>{const f=document.getElementById('pdf-frame'),el=f?.contentDocument?.getElementById('chapter-'+id);return !!el&&Math.abs(el.getBoundingClientRect().top)<150;},sample.id,{timeout:15000});
   checks.chapter_navigation_retains_full_document_and_scrolls=true;
   checks.chapter_navigation_figures_tables_math=true;
   const firstLocal=sample.blocks.find(b=>b.figure_asset?.startsWith('./'));
   if(firstLocal){const img=preview.locator('[data-block="'+firstLocal.id+'"] img');await img.evaluate(el=>{if(el.complete&&el.naturalWidth>0)return;return new Promise((resolve,reject)=>{const timeout=setTimeout(()=>reject(Error('Image load timeout')),15000);el.addEventListener('load',()=>{clearTimeout(timeout);resolve()},{once:true});el.addEventListener('error',()=>{clearTimeout(timeout);reject(Error('Image load failed'))},{once:true});});});checks.sample_local_image_loaded=true;}
  }
  await page.locator('#export-menu').click();
  const dp=page.waitForEvent('download');
  await page.getByRole('button',{name:'导出修改备份 JSON（可恢复）',exact:true}).click();
  const d=await dp; const p1='/tmp/thesis-live-test-backup.json';await d.saveAs(p1);
  assert.ok(JSON.stringify(JSON.parse(fs.readFileSync(p1,'utf8')).patches).includes(marker));
  assert.equal(JSON.parse(fs.readFileSync(p1,'utf8')).base_sha256,sourceSha,'exported patch base is the exact canonical JSON, not historical Word');
  checks.json_contains_edit=true;
  const hp=page.waitForEvent('download');
  await page.getByRole('button',{name:'导出当前全文 HTML',exact:true}).click();
  const h=await hp,p2='/tmp/thesis-live-current.html';await h.saveAs(p2);const html=fs.readFileSync(p2,'utf8');
  assert.ok(html.includes(marker));
  assert.equal(count(html,/<figure id=/g),allBlocks.filter(b=>b.figure_asset).length);
  assert.equal(count(html,/<table(?: |>)/g),allBlocks.filter(b=>b.kind==='table').length);
  assert.equal(count(html,/<div class="equation" id=/g),allBlocks.filter(b=>b.equation_latex).length);
  for(const ch of source.chapters.filter(c=>c.id!=='front')){
   const head=ch.blocks.find(b=>b.kind==='h1');if(head)assert.equal(html.split('id="'+head.id+'"').length-1,1,'Duplicate chapter heading '+head.id);
  }
  checks.html_contains_edit_and_all_figure_table_equation_blocks=true;
  await page.locator('#modal-close').click();
  await page.locator('#chapter-list button[data-chapter="front"]').click();
  await page.locator('.editable[data-block="b0002"]').fill(original);
  await page.waitForFunction(m=>!document.getElementById('pdf-frame')?.contentDocument?.querySelector('[data-block="b0002"]')?.textContent?.includes(m),marker,{timeout:15000});
  await page.getByText('已自动保存 · 本机',{exact:true}).waitFor({timeout:15000});
  await page.reload({waitUntil:'domcontentloaded'});
  await page.locator('.editable[data-block="b0002"]').waitFor({timeout:15000});
  assert.equal(await page.locator('.editable[data-block="b0002"]').innerText(),original);
  checks.local_test_reverted=true;
  assert.equal(errors.length,0,'Browser errors: '+errors.join('; '));
  checks.no_browser_errors=true;
  console.log('LIVE_THESIS_EDITOR_E2E_PASS',JSON.stringify({version,source_sha256:sourceSha,checks,source_title:titleBlock?.text,url:SITE}));
 }catch(e){console.error('LIVE_THESIS_EDITOR_E2E_FAIL',e.stack||String(e));console.error('CHECKS',JSON.stringify(checks));process.exitCode=1;}
 finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
