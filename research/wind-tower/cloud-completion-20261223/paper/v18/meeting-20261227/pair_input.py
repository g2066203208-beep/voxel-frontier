from pathlib import Path as P
import zipfile as z,json,hashlib,shutil
assert P.cwd().drive=='D:'
r=P('D:/WT52/W98')
out={}
for k in ['A100','IR120']:
 d=r/'static/strain/DMP'/(k+'_SOLVE')
 receipt=json.loads((d/'SOLVE_RECEIPT.json').read_text('utf-8-sig'))
 assert receipt['completed']
 b=k+'_EWM.odb'
 with z.ZipFile(r/(k+'_EWM_native.zip'))as f:
  assert len(f.namelist())==1 and f.namelist()[0].endswith(b)
  if not P(b).exists():
   with f.open(f.namelist()[0]) as src,P(b).open('xb')as dst:shutil.copyfileobj(src,dst,length=1024**2)
 with P(b).open('rb')as fp:assert hashlib.file_digest(fp,'sha256').hexdigest()==receipt['odb_sha256'].lower()
 out[k]={'input':receipt['input_sha256'],'odb':receipt['odb_sha256']}
P('static_sources.json').write_text(json.dumps(out,indent=1))
