import json,subprocess as sp,requests,hashlib,re,os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote
import fitz
o=Path(__file__).resolve().parent; g='work/r57repo';sha='0d1807d6ac967b1698af8c94ef569da9330e96b0'
tree=sp.check_output(['git','-C',g,'ls-tree','-rz',sha,'research/wind-tower/references/open-access','research/wind-tower/references/user-provided']).decode().split('\0')
files={}; prefer={}
for z in tree:
 if not z.lower().endswith('.pdf'):continue
 a,p=z.split('\t',1);files.setdefault(a.split()[-1],p)
for f in list(Path('D:/论文').rglob('*.pdf'))+list(Path('work/plate-study').glob('*.pdf')):prefer[f.name.lower()]=f
def get(item):
 h,p=item;name=Path(p).name;cache=o/(h+'.pages');url='https://raw.githubusercontent.com/g2066203208-beep/voxel-frontier/'+sha+'/'+quote(p)
 if cache.exists():return json.loads(cache.read_bytes())
 try:
  if name.lower() in prefer: v=prefer[name.lower()].read_bytes()
  else:
   env=dict(os.environ,GIT_NO_LAZY_FETCH='1');v=sp.run(['git','-C',g,'cat-file','blob',h],env=env,stdout=sp.PIPE,stderr=sp.DEVNULL,timeout=1).stdout
 except Exception:v=b''
 if hashlib.sha1(b'blob '+str(len(v)).encode()+b'\0'+v).hexdigest()!=h:
  try:
   r=requests.get(url,timeout=16);v=r.content;assert hashlib.sha1(b'blob '+str(len(v)).encode()+b'\0'+v).hexdigest()==h
  except Exception:return None
 try:
  doc=fitz.open(stream=v,filetype='pdf');a=dict(id=h,title=name,url=url,pages=[pg.get_text() for pg in doc]);cache.write_text(json.dumps(a,ensure_ascii=False),encoding='utf8');return a
 except Exception:return None
with ThreadPoolExecutor(10) as ex: ns=[a for a in ex.map(get,files.items()) if a]
print('documents',len(ns),'pages',sum(len(a['pages']) for a in ns),flush=True)

