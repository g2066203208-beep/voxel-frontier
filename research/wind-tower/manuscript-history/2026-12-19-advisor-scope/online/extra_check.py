import time,json
from playwright.sync_api import sync_playwright
from pathlib import Path as P
import sys
base=sys.argv[1] if len(sys.argv)>1 else 'https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/'
with sync_playwright() as pw:
 br=pw.chromium.launch(channel='msedge',headless=True)
 pg=br.new_page(viewport={'width':1440,'height':930});err=[]
 pg.on('pageerror',lambda e:err.append(str(e)))
 pg.goto(base+'index.html?ts='+str(time.time_ns())+'#thesis',wait_until='domcontentloaded',timeout=85000)
 pg.wait_for_selector('#thesis-reader .current-thesis-content[data-render-state="complete"]',timeout=30000)
 for w in [1440,390,820,320]:
  pg.set_viewport_size({'width':w,'height':850})
  pg.wait_for_timeout(250)
  for i in ['b0311','r54-height-heading','b0800']:
   pg.locator('.reader-jump select').select_option(i)
   pg.wait_for_timeout(330)
   print(w,i,pg.evaluate("""i=>[document.querySelector('.reader-jump').getBoundingClientRect().bottom,document.getElementById("current-"+i).getBoundingClientRect().y,document.querySelector('.reader-jump select').value]""",i),flush=True)
 print('not matched',pg.evaluate("""async()=>{const m=await(await fetch('./editor-data/manuscript-advisor-v31.json')).json();return m.chapters.slice(1).flatMap(c=>c.blocks).filter(b=>!b.equation_latex&&b.kind!=='table'&&b.text && !document.getElementById("current-"+b.id).textContent.replace(/\\s/g,"").includes(b.text.replace(/\\s/g,""))).map(b=>b.id)}"""),flush=True)
 pg.locator('.edition-toc summary').click()
 pg.locator('#current-toc-reset-010').click()
 pg.wait_for_timeout(340)
 print('toc',pg.locator('.reader-jump select').input_value(),flush=True)
 pg.locator('button[data-thesis-mode="historical"]').click()
 pg.wait_for_selector('[data-render-state="historical"]',timeout=55000)
 print('historical',pg.locator('#thesis-reader [data-source=loaded]').count(),flush=True)
 pg.locator('button[data-thesis-mode="current"]').click()
 pg.wait_for_selector('[data-render-state="complete"]',timeout=30000)
 print(pg.locator('.current-thesis-content [data-block-id]').count(),err,flush=True)
 br.close()
