from playwright.sync_api import sync_playwright
from pathlib import Path
import json,time,sys,hashlib
base=sys.argv[1]
folder=Path(sys.argv[2]);folder.mkdir(exist_ok=True,parents=True)
with sync_playwright() as p:
 br=p.chromium.launch(headless=True,args=['--disable-background-networking','--disable-extensions','--disable-crash-reporter','--disable-breakpad','--disable-gpu','--disk-cache-dir='+str(folder.resolve()/'cache')])
 pg=br.new_page(viewport={'width':1440,'height':960})
 errors=[];resp=[]
 pg.on('pageerror',lambda err:errors.append(str(err)[:180]))
 pg.on('response',lambda r:resp.append([r.status,r.url.split('thesis-studio/')[-1]]) if r.status>=400 else None)
 pg.on('console',lambda e:print('error',e.text[:108],flush=True) if e.type=='error' and 'Failed to load resource' not in e.text else None)
 a=pg.goto(base+'index.html?check='+str(time.time_ns())+'#thesis',wait_until='domcontentloaded',timeout=85000)
 print('site',a.status,flush=True)
 pg.locator('#thesis-reader [data-render-state]').first.wait_for(state='attached',timeout=135000)
 pg.wait_for_function("['complete','failed'].includes(document.querySelector('.current-thesis-content')?.dataset.renderState)",timeout=135000)
 print(pg.locator('.current-thesis-content').evaluate('e=>[e.dataset,e.innerText.slice(0,105)]'),flush=True)
 if pg.locator('.current-thesis-content').get_attribute('data-render-state')=='failed':raise ValueError()
 pg.wait_for_function('document.querySelectorAll("#publication-status-note nav a").length===5',timeout=30000)
 pg.wait_for_timeout(550)
 pg.screenshot(path=folder/'top.png')
 pg.evaluate('document.querySelectorAll("#thesis-reader img").forEach(i=>i.loading="eager")')
 pg.wait_for_function('Array.from(document.querySelectorAll("#thesis-reader img")).every(i=>i.complete)',timeout=135000)
 pg.evaluate('document.fonts.ready')
 out=pg.evaluate('''()=>{const h=document.querySelector("#thesis-reader"),q=s=>Array.from(h.querySelectorAll(s)),data={...h.querySelector(".current-thesis-content").dataset};return {data,
 chapters:q(".thesis-chapter-section").length,blocks:q("[data-block-id]").length,unique:new Set(q("[data-block-id]").map(x=>x.dataset.blockId)).size,
 images:q("figure img").length,bad:q("figure img").filter(i=>!i.naturalWidth).map(i=>i.src),tables:q("table").length,formulas:q(".current-equation .katex").length,
 references:q(".reference-row").length,mirrors:q(".original-credit").length,rows:q(".edition-toc-list button").length,downloads:document.querySelectorAll('#publication-status-note nav a').length,
 errors:q(".equation-render-error").map(i=>i.innerText),toc:q(".reader-jump select option").length}}''')
 print(json.dumps(out,ensure_ascii=False),flush=True)
 samples=[]
 for w,h in [(1440,960),(390,844),(320,708),(820,980)]:
  pg.set_viewport_size({'width':w,'height':h})
  pg.evaluate('window.scrollTo({top:0,behavior:"instant"})')
  pg.wait_for_timeout(240)
  if w==390:pg.screenshot(path=folder/'phone.png')
  dat=pg.evaluate('''()=>{let q=s=>Array.from(document.querySelectorAll("#thesis-reader "+s));return {width:innerWidth,outerOverflow:document.documentElement.scrollWidth-innerWidth, blocksOverflow:q(".current-manuscript-block").filter(e=>e.scrollWidth>e.clientWidth+2).map(e=>e.id).slice(0,7),formulaClip:q(".current-equation-formula").filter(e=>e.scrollHeight>e.clientHeight+1).length,wideTables:q(".thesis-table-wrap").filter(e=>e.scrollWidth>e.clientWidth+2).length}}''')
  print(dat,flush=True);samples.append(dat)
  if w not in [390,1440]:continue
  for i,sel in enumerate(['.current-equation','.thesis-table.wide','[data-block-id="r54-height-gradient"]','img[src*="dong-fig2"]']):
   l=pg.locator('#thesis-reader '+sel).first
   if not l.count():continue
   l.evaluate('n=>window.scrollTo({top:window.scrollY+n.getBoundingClientRect().top-181,behavior:"instant"})')
   pg.wait_for_timeout(310)
   pg.screenshot(path=folder/(str(w)+'-'+str(i)+'.png'))
  select=pg.locator('#thesis-reader .reader-jump select')
  key=pg.locator('#manuscript-chapter-03 [data-block-id]').first.get_attribute('data-block-id')
  select.select_option(key)
  pg.wait_for_timeout(400)
  dat['headingTop']=pg.locator('#current-'+key).bounding_box()['y']
  assert 114<dat['headingTop']<185,dat
 out['alt_mismatches']=pg.locator('#thesis-reader figure').evaluate_all('nodes=>nodes.filter(n=>n.querySelector("img")?.alt!==n.querySelector("figcaption")?.firstChild.textContent.trim()).length')
 assert out['alt_mismatches']==0
 out['viewports']=samples
 pg.set_viewport_size({'width':1440,'height':960})
 pg.goto(base+'index.html#overview',wait_until='domcontentloaded',timeout=60000)
 pg.wait_for_timeout(750)
 pg.screenshot(path=folder/'home.png')
 print('errors',errors,'failures',resp[:12],flush=True)
 out['errors_js']=errors
 out['http_errors']=resp
 assert out['data']['sourceSha256']=='c095582e09daf116f99e8b5ebed8f60dcfe7893a3d9623e9a9d2da4362afd7be'
 out['ok']=not (errors or out['bad'] or out['errors']) and all(out[k]==v for k,v in dict(chapters=6,blocks=1066,unique=1066,images=88,tables=79,formulas=66,references=79,mirrors=2,rows=109,downloads=5,toc=111).items()) and all(not (s['blocksOverflow'] or s['formulaClip'] or s['outerOverflow']) for s in samples)
 (folder/'browser.json').write_text(json.dumps(out,indent=2,ensure_ascii=False),'utf8')
 br.close()
 assert out["ok"]
