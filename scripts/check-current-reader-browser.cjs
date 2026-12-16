"use strict";
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const {chromium}=require('playwright');
const base=process.env.STUDIO_BASE_URL||'http://127.0.0.1:8765/public/thesis-studio/';
const out=path.join(process.cwd(),'artifacts','ui');fs.mkdirSync(out,{recursive:true});
(async()=>{
 const browser=await chromium.launch({headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});
 const page=await browser.newPage({viewport:{width:1440,height:900}});const messages=[];let report={};
 page.on('pageerror',e=>messages.push({type:'pageerror',message:e.message}));
 page.on('console',m=>{if(m.type()==='error')messages.push({type:'console',message:m.text()});});
 try{
  await page.goto(base,{waitUntil:'domcontentloaded',timeout:60000});
  await page.locator('#module-grid .module-card').first().waitFor({timeout:30000});
  await page.locator('button[data-view="thesis"]').click();
  await page.waitForFunction(()=>['complete','failed'].includes(document.querySelector('#thesis-reader .current-thesis-content')?.dataset.renderState),null,{timeout:40000});
  const current=page.locator('#thesis-reader .current-thesis-content');
  const response=await page.request.get(new URL('./editor-data/manuscript-advisor-v31.json',base).href);assert.ok(response.ok());
  const bytes=await response.body(),source=JSON.parse(bytes.toString('utf8')),digest=crypto.createHash('sha256').update(bytes).digest('hex');
  const all=source.chapters.filter(c=>/^0[1-6]$/.test(c.id)).flatMap(c=>c.blocks);
  report={render_state:await current.getAttribute('data-render-state'),canonical_sha256:digest,shown_sha256:await current.getAttribute('data-source-sha256'),expected_blocks:all.length,shown_blocks:await current.locator('[data-block-id]').count(),equation_errors:await current.locator('.equation-render-error').evaluateAll(nodes=>nodes.map(n=>({block:n.closest('[data-block-id]').dataset.blockId,latex:n.dataset.latex,text:n.textContent}))),expected_equations:all.filter(b=>b.equation_latex).length,shown_equations:await current.locator('[data-latex]').count(),expected_figures:all.filter(b=>b.figure_asset).length,shown_figures:await current.locator('figure img').count()};
  await current.locator('figure img').evaluateAll(nodes=>nodes.forEach(n=>{n.loading='eager';}));
  await page.waitForFunction(()=>Array.from(document.querySelectorAll('#thesis-reader .current-thesis-content figure img')).every(n=>n.complete),null,{timeout:60000});
  report.failed_figures=await current.locator('figure img').evaluateAll(nodes=>nodes.filter(n=>n.naturalWidth===0).map(n=>({src:n.src,block:n.closest('[data-block-id]').dataset.blockId})));
  await page.locator('#current-v36-shaft-limit').scrollIntoViewIfNeeded();
  await page.screenshot({path:path.join(out,'current-thesis-corrected-metrics.png'),fullPage:false});
  await page.locator('#manuscript-chapter-05').scrollIntoViewIfNeeded();
  await page.screenshot({path:path.join(out,'current-thesis-chapter5-scope.png'),fullPage:false});
  assert.equal(report.render_state,'complete',JSON.stringify(messages));
  assert.equal(report.shown_sha256,digest);assert.equal(report.shown_blocks,report.expected_blocks);assert.equal(report.shown_equations,report.expected_equations);assert.equal(report.shown_figures,report.expected_figures);
  assert.deepEqual(report.equation_errors,[],'explicit canonical equation rendering');assert.deepEqual(report.failed_figures,[],'all current linked figures decode');
  await page.locator('#thesis-reader [data-thesis-mode="historical"]').click();
  await page.locator('#thesis-reader .current-thesis-content[data-render-state="historical"]').waitFor({timeout:40000});
  report.historical_loaded=await page.locator('#thesis-reader .thesis-full-article[data-source="loaded"]').count();assert.equal(report.historical_loaded,6);
  const editor=await browser.newPage({viewport:{width:1440,height:900}});
  await editor.goto(new URL('./manuscript-workbench.html#chapter-03',base).href,{waitUntil:'domcontentloaded',timeout:60000});
  await editor.waitForFunction(()=>document.querySelector('#source-status')?.textContent.includes('正文指纹'),null,{timeout:40000});
  report.editor_status=await editor.locator('#source-status').innerText();
  assert.ok(report.editor_status.includes(digest.slice(0,16)),report.editor_status);
  const editedBlock=editor.locator('.paper-block[data-block="v36-shaft-limit"]');
  assert.equal(await editedBlock.count(),1,'exact canonical editor block wrapper');
  assert.ok((await editedBlock.innerText()).includes('1.2552%'));
  await editedBlock.scrollIntoViewIfNeeded();
  await editor.screenshot({path:path.join(out,'current-editor-source-match.png'),fullPage:false});await editor.close();
  report.status='PASS';console.log('CURRENT_READER_BROWSER_PASS',JSON.stringify(report));
 }catch(error){report.status='FAIL';report.failure=String(error);try{await page.screenshot({path:path.join(out,'current-reader-failure.png'),fullPage:false});}catch{}console.error('CURRENT_READER_BROWSER_FAIL',JSON.stringify(report));throw error;}
 finally{report.console_messages=messages;fs.writeFileSync(path.join(out,'current-reader-report.json'),JSON.stringify(report,null,2));await browser.close();}
})().catch(error=>{console.error(error);process.exit(1);});
