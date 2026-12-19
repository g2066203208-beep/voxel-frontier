"""Re-typeset four labels on the model projection without changing any mesh primitive.
Use the archived R57_model_plate.svg as input and a PNG destination as second argument.
"""
from pathlib import Path
import sys,hashlib,json,re
from playwright.sync_api import sync_playwright
f,out=map(Path,sys.argv[1:3]);out.parent.mkdir(exist_ok=True,parents=True)
s=f.read_text('utf-8-sig')
x=s
for a in ('749','1082'):
 for old,new in [(470,486),(449,470)]:
  k=f'<text x="{a}" y="{old}"'
  assert x.count(k)==1
  x=x.replace(k,k.replace(str(old),str(new)))
def strip(s):return re.sub(r'<text .*?</text>','',s)
assert strip(s)==strip(x) and re.findall(r'<text [^>]*>(.*?)</text>',s)==re.findall(r'<text [^>]*>(.*?)</text>',x)
with sync_playwright() as p:
 b=p.chromium.launch(channel='msedge',headless=True)
 page=b.new_page(viewport={'width':1440,'height':930},device_scale_factor=2)
 page.set_content('<!doctype html><meta charset=utf-8><body style="margin:0">'+x+'</body>')
 page.evaluate('document.fonts.ready')
 page.screenshot(path=str(out),scale='device')
 b.close()
print('source',hashlib.sha256(f.read_bytes()).hexdigest(),'output',hashlib.sha256(out.read_bytes()).hexdigest())

