from playwright.sync_api import sync_playwright
from pathlib import Path as P
import sys,os,json,re,hashlib
root=P.cwd()
import tempfile
(root/'checks').mkdir(parents=True,exist_ok=True)
parent=P('D:/WT52') if P('D:/WT52').is_dir() else root/'checks'
home=P(tempfile.mkdtemp(prefix='viewcheck_',dir=parent))
for key in ['TEMP','TMP','TMPDIR','HOME','LOCALAPPDATA','APPDATA','USERPROFILE','XDG_CACHE_HOME']:os.environ[key]=str(home)
errors=[];scans=[];imprinted=set()
with sync_playwright() as p:
 exe=next(k for k in [P(p.chromium.executable_path),P('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'),P('C:/Program Files/Google/Chrome/Application/chrome.exe')] if k.exists())
 c=p.chromium.launch_persistent_context(str(home/'profile'),headless=True,executable_path=str(exe),args=['--disable-background-networking','--disable-breakpad','--disable-crash-reporter','--no-first-run','--disk-cache-dir='+str(home/'cache')],offline=True)
 try:
  pg=c.new_page();pg.set_default_timeout(4000)
  pg.on('pageerror',lambda e: errors.append(str(e)))
  pg.set_viewport_size({'width':1366,'height':928})
  pg.goto((root/'钢混结合部_剖面与传力对照.html').as_uri())
  def hit(name,id):
   pg.locator(f'button[data-key="{name}"][data-v="{id}"]').click()
  def check(name):
   pg.evaluate("Promise.all([...document.querySelectorAll('figure img')].map(a=>a.decode()))")
   x=pg.evaluate("""()=>[document.body.scrollWidth-innerWidth,document.querySelector('.grid').scrollWidth-document.querySelector('.grid').clientWidth,document.querySelector('h2').innerText,figs.map(v=>v[0]),document.body.scrollHeight]""")
   assert x[0]==0 and x[1]<=1 and len(x[3])>0,(name,x);scans.append((name,x))
   imprinted.update(x[3])
   if name in ('setup00','t1','t2','t3','t5','t6','t7','pt1','pt3','pt4','pt5'):pg.screenshot(path=str(root/'checks'/('gallery_'+name+'.png')),full_page=True)
  for i in range(3):
   hit('parameter',i)
   for j in range(2):hit('step',j);check('setup'+str(i)+str(j))
  for i in range(1,8):
   hit('tab',i);check('t'+str(i))
   if i==7:
    for j in range(1,6):hit('pt',j);check('pt'+str(j))
   if i<=3:
    for j in range(1,4 if i==1 else 2):hit(['','bear','hole','joint'][i],j);check('t'+str(i)+'b'+str(j))
   pg.locator('button[data-photo="0"]').click();pg.locator('dialog').wait_for()
   pg.keyboard.press('ArrowRight');pg.locator('#stop').click();assert not pg.locator('dialog').is_visible()
  expected=set(json.loads((root/'native_images_index.json').read_text(encoding='utf-8')))
  assert imprinted==expected,(imprinted^expected)
  pg.set_viewport_size({'width':390,'height':855})
  for i in range(8):
   hit('tab',i)
   assert pg.evaluate('document.body.scrollWidth-innerWidth')==0
  assert not errors,errors
  rec={'desktop_comparisons':len(scans),'distinct_pngs':len(imprinted),'mobile_views':8,'dialogs':7,'script_errors':errors,'sha256':hashlib.sha256((root/'钢混结合部_剖面与传力对照.html').read_bytes()).hexdigest()}
  print(rec);(root/'checks'/'gallery_readback.json').write_text(json.dumps(rec,indent=2))
 finally:c.close()