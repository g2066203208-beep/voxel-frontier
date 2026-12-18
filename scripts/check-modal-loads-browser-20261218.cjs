"use strict";
const fs=require('node:fs'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const {chromium}=require('playwright');
const base=process.env.STUDIO_BASE_URL||'http://127.0.0.1:8765/public/thesis-studio/';
(async()=>{
 const out='artifacts/modal-loads';fs.mkdirSync(out,{recursive:true});
 const browser=await chromium.launch({headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});
 const page=await browser.newPage({viewport:{width:1440,height:1000},reducedMotion:'reduce'});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));let receipt={};
 try{
  await page.goto(base,{waitUntil:'domcontentloaded',timeout:60000});
  await page.locator('button[data-view="thesis"]').click();
  await page.locator('#thesis-reader .current-thesis-content[data-render-state="complete"]').waitFor({timeout:60000});
  await page.addStyleTag({content:'html,body,*{scroll-behavior:auto!important;transition:none!important;animation:none!important}'});
  const response=await page.request.get(new URL('editor-data/manuscript-advisor-v31.json',base).href);assert.ok(response.ok());
  const bytes=await response.body(),doc=JSON.parse(bytes.toString('utf8')),sha=crypto.createHash('sha256').update(bytes).digest('hex');
  assert.equal(await page.locator('#thesis-reader .current-thesis-content').getAttribute('data-source-sha256'),sha);
  const blocks=doc.chapters.flatMap(c=>c.blocks);const ids=doc.online_revision.modal_loads_20261218.added_block_ids;
  assert.equal(ids.length,20);assert.ok(ids.every(id=>blocks.some(b=>b.id===id)));
  const sel=id=>page.locator('#thesis-reader [data-block-id="'+id+'"]');
  assert.equal(await sel('ml18-table').locator('tbody tr').count(),4);
  assert.ok((await sel('ml18-table').innerText()).includes('98.71'));
  assert.ok((await sel('ml18-table').innerText()).includes('99.74'));
  assert.equal(await sel('ml18-equation').locator('.katex').count(),1);
  assert.equal(await sel('ml18-equation').locator('.equation-render-error').count(),0);
  assert.equal(await sel('ml18-load-table').locator('tbody tr').count(),8);
  assert.ok((await sel('ml18-combination-head').innerText()).includes('3.6.3'));
  for(const id of ['ml18-table','ml18-equation','ml18-fig9','ml18-fig10','ml18-load-table']){
   const block=sel(id);await block.scrollIntoViewIfNeeded();
   for(const img of await block.locator('img').all())await img.evaluate(async e=>{e.loading='eager';await e.decode();});
   await page.evaluate(()=>document.fonts.ready);await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
   await page.waitForTimeout(250);await block.screenshot({path:out+'/'+id+'.png',animations:'disabled'});
  }
  receipt={status:'PASS',canonical_sha256:sha,visible_mode_rows:4,load_case_rows:8,formula_rendered:true,added_blocks:ids.length,source_reuse:true,page_errors:errors};
  assert.deepEqual(errors,[]);console.log('MODAL_LOADS_BROWSER_PASS',JSON.stringify(receipt));
 }catch(e){receipt={...receipt,status:'FAIL',message:String(e),page_errors:errors};try{await page.screenshot({path:out+'/failure.png'});}catch{}throw e;}
 finally{fs.writeFileSync(out+'/receipt.json',JSON.stringify(receipt,null,2));await browser.close();}
})().catch(e=>{console.error(e);process.exit(1)});
