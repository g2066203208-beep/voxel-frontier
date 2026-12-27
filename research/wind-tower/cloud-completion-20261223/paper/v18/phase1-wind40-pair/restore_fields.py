"""Restore archived ZIP payload(s) and verify each retained file. Does not extract or execute any solver input."""
from pathlib import Path as P
from zipfile import ZipFile
from hashlib import sha256
import json,os
def digest(f):
 h=sha256()
 with f.open('rb') as src:
  for b in iter(lambda:src.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def check(x):
 name=x['name']
 if P(name).name!=name:raise ValueError(name)
 f=P(name)
 if f.stat().st_size!=x['bytes'] or digest(f)!=x['sha256']:raise ValueError(f)
 return f
def verify():
 a=json.loads(P('archive_index.json').read_text('utf8'))
 files={}
 for group in a:
  vols=[check(x) for x in group['upload']]
  nam=group['name']
  if P(nam).name!=nam:raise ValueError(nam)
  if len(vols)>1 and not P(nam).exists():
   tmp=P(nam+'.tmp')
   with tmp.open('xb') as dst:
    for v in vols:
     with ZipFile(v) as z:dst.write(z.read('payload.bin'))
   if digest(tmp)!=group['sha256']:raise RuntimeError('Joined hash mismatch')
   tmp.rename(nam)
  f=check(group)
  with ZipFile(f) as z:
   if z.testzip() is not None:raise RuntimeError('Zip CRC failure')
   for member in z.namelist():
    content=z.read(member)
    if member=='fields_index.json':
     descriptor=json.loads(content)['artifacts']
    else:
     if member in files:raise ValueError(member)
     files[member]=dict(sha256=sha256(content).hexdigest(),bytes=len(content))
 if files!=descriptor:raise RuntimeError('Contents mismatch')
 print('All %d groups / %d archived files verified'%(len(a),len(files)))
if __name__=='__main__':verify()
