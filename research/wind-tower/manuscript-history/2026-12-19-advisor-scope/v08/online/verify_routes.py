import sys,time,json,hashlib,requests
from pathlib import Path as P
base='https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/'
files=['review-status.json','editor-data/manuscript-advisor-v31.json','editor-data/latest-manuscript.json','index.html','manuscript-workbench.html','current-thesis-reader.js','publication-status.js','manuscript-workbench.js','editor-data/archives/V31-R52-07.json']
root=P('public/thesis-studio')
results={}
for k in range(35):
 for name in files:
  if name in results:continue
  try:
   r=requests.get(base+name+'?check='+str(time.time_ns()),headers={'Cache-Control':'no-cache'},timeout=(10,27))
   if r.ok and r.content==(root/name).read_bytes():
    results[name]=dict(bytes=len(r.content),sha256=hashlib.sha256(r.content).hexdigest())
    print('OK',name,flush=True)
   elif k%3==0:
    print(name,r.status_code,(r.json().get('revision') if name=='review-status.json' and r.ok else 'diff'),flush=True)
  except Exception as e:
   print(type(e).__name__,flush=True)
  if name==files[0] and not results:break
 if len(results)==len(files):break
 time.sleep(10)
P('live').mkdir(exist_ok=True)
P('live/routes.json').write_text(json.dumps(results,indent=2),'utf-8')
assert len(results)==len(files)
print('DEPLOYED',flush=True)

