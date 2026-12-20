"""Test the published read-only preview in a disposable browser profile, Python + Playwright."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import json,sys,time,hashlib
base=sys.argv[1]
folder=Path(sys.argv[2]);folder.mkdir(exist_ok=True,parents=True)
with sync_playwright() as p:
 br=p.chromium.launch(headless=True,args=['--disable-background-networking','--disable-extensions','--disable-crash-reporter','--disable-breakpad','--disable-gpu','--disk-cache-dir='+str(folder.resolve()/'cache')])
 pg=br.new_page(viewport={'width':1440,'height':930}); errors=[]
 pg.on("pageerror",lambda e:errors.append(str(e)[:160]))
 pg.goto(base+'manuscript-workbench.html?test='+str(time.time_ns())+'#front',timeout=135000,wait_until='domcontentloaded')
 pg.locator('.editable[data-block=b0002]').wait_for(state='visible',timeout=135000)
 pg.wait_for_function("document.getElementById('pdf-frame')?.contentDocument?.querySelectorAll('figure img').length===88",timeout=45000)
 pg.wait_for_timeout(320)
 meta=pg.locator('#source-status').inner_text()
 print('version',meta,flush=True)
 assert 'V31-R52-09' in meta and 'c095582e09daf116' in meta
 front=pg.frame_locator('#pdf-frame')
 counts=[front.locator(v).count()for v in ['figure img','table','.equation .katex','.katex-error','section.paper-unit']]
 assert counts==[88,79,66,0,6],counts
 sizes=[]
 for w in [1440,990,736,652,390,320]:
  pg.set_viewport_size({'width':w,'height':884})
  pg.wait_for_timeout(220)
  if w in [390,1440,320]:pg.screenshot(path=folder/f'editor-{w}.png')
  dims=pg.evaluate("""()=>{const el=document.querySelector('.editable[data-block=b0002]');return {width:innerWidth,bodyOverflow:document.documentElement.scrollWidth-innerWidth,editorOverflow:el.scrollWidth-el.clientWidth,titleLines:new Set([...el.querySelectorAll('span')].map(q=>q.getBoundingClientRect().top)).size}}""")
  print(dims,flush=True);assert dims['bodyOverflow']==0 and dims['editorOverflow']<=1
  sizes.append(dims)
 pg.set_viewport_size({'width':1440,'height':920})
 pg.locator('#chapter-list button[data-chapter="05"]').click()
 pg.wait_for_timeout(700)
 assert '0.417%' in pg.locator('#editing-scroll').inner_text()
 pg.screenshot(path=folder/'chapter-5.png')
 assert not errors,errors
 (folder/'editor.json').write_text(json.dumps(dict(source=meta,preview=dict(zip(['images','tables','formulas','formula_errors','chapters'],counts)),viewports=sizes,errors=errors),indent=2,ensure_ascii=False),'utf8')
 br.close()
