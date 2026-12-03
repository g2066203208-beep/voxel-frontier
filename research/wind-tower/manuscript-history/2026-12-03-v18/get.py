import requests,zipfile,hashlib,subprocess,concurrent.futures
from pathlib import Path
w=Path('work/v18/external');w.mkdir(exist_ok=True)
def fetch(f):
 p='public/thesis-studio/seismic-archive/records/'+f;h={'EQ03_COR1.zip': 'a0e482a54fe4c2c9c8b7973c6b36424d300fde82', 'EQ05_ZOVE.zip': 'a59dfe30548cc146a25c909aa3f6b8808c6dfd6f', 'EQ06_T1215.zip': '0ca532643c5cda08ea45234ceb99b295d462d052', 'SP02_DSLC.zip': '054fce4c524296cfe4ce478536235305025def64'}[f]
 for u in ['https://g2066203208-beep.github.io/voxel-frontier/'+p[7:],'https://raw.githubusercontent.com/g2066203208-beep/voxel-frontier/11aea12aa65b7cd379f1bdcd49d8da237db9813f/'+p]:
  try:
   b=requests.get(u,timeout=20).content;assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==h;(w/f).write_bytes(b);break
  except Exception:continue
 z=zipfile.ZipFile(w/f);print(f,z.namelist()[:16],flush=True)
with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(fetch,['EQ03_COR1.zip','EQ05_ZOVE.zip','EQ06_T1215.zip','SP02_DSLC.zip']))
