"""Retain the signed frame histories, geometric indexing and source receipts for
the older completed jobs. Input files are under the historical J31 folder.
"""
from pathlib import Path as P
import hashlib,sys,io,zipfile,json,csv
import numpy as np
def js(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def hashfile(f):
 with P(f).open('rb')as a:return hashlib.file_digest(a,'sha256').hexdigest()
def check(z):
 with zipfile.ZipFile(z)as a:assert a.testzip() is None
def save(k):
 assert k in ('R4B','I4B','G324','G624','C96B')
 r=P('..');d=P('saved')/k;meta=js(d/'readback.json');info=js(r/(k+'_odb.json'));run=js(r/(k+'_run.json'))
 assert meta['verified_original_hash'] and meta['raw_sha256']==info['sha256'] and meta['input_sha256']==run['deck'] and run['passed']
 dest=d.parent/(k+'_assets.zip');receipt=dest.with_suffix('.json')
 if receipt.exists():
  assert hashfile(dest)==js(receipt)['sha256'];print('already complete',k,flush=True);return
 assert not dest.exists()
 raw=r/k/'run.odb';assert not raw.with_suffix('.lck').exists() and raw.stat().st_size==meta['raw_bytes']
 files={};large=[]
 with zipfile.ZipFile(dest.with_suffix('.work'),'w',compression=zipfile.ZIP_DEFLATED,compresslevel=4,allowZip64=True)as z:
  def add(f,label):
   files[label]=dict(sha256=hashfile(f),size=f.stat().st_size)
   z.write(f,label,compress_type=zipfile.ZIP_STORED if f.suffix in ('.npz','.zip')else zipfile.ZIP_DEFLATED)
  add(d/'readback.json','native/readback.json')
  add(r/(k+'_odb.json'),'native/original.json')
  for f,h in meta['files'].items():
   a=d/f
   assert hashfile(a)==h
   if f.endswith('_solid.zip')and a.stat().st_size>1000:
    large.append(dict(path=a.as_posix(),bytes=a.stat().st_size,sha256=h,key=k+'_'+a.name));continue
   if a.suffix=='.npz':
    with np.load(a)as m:
     for n,b in m.items():assert np.isfinite(b).all()
   add(a,'outputs/'+f)
  if k in ('I4B','R4B'):
   a=r/(k+'_local.npz')
   assert hashfile(a)==info['archive_sha256']
   with np.load(a,allow_pickle=False)as u:
    for key in 'CSFP':
     x=u[key+'_d'];assert len(x)==541 and np.isfinite(x).all() and np.isfinite(u[key+'_G']).all()
   large.append(dict(path=a.as_posix(),bytes=a.stat().st_size,sha256=info['archive_sha256'],key=a.name))
  else:
   old=r/(k+'_data')
   assert js(old/'receipt.json')==info
   add(old/'base.npz','joint/base.npz')
   with np.load(old/'base.npz')as b:
    for key in 'CSFP':
     for tag in ['Gravity_','PT_BALANCE_']:assert np.isfinite(b[tag+key]).all()
   for step,item in info['step'].items():
    f=old/step
    with np.load(d/(step+'_rings.npz'))as rfile:assert np.max(abs(rfile['time_s']-np.load(f/'time.npy')))<1e-6
    for key in ('time','C','S','P','F'):
     a=f/(key+'.npy');x=np.load(a,mmap_mode='r')
     assert len(x)==item['frames']
     for j in range(0,len(x),20):assert np.isfinite(x[j:j+20]).all()
     if key=='F':
      large.append(dict(path=a.as_posix(),bytes=a.stat().st_size,sha256=hashfile(a),key=k+'_'+step+'_F.npy'))
     else:add(a,'joint/'+step+'/'+a.name)
  z.writestr('sha256.json',json.dumps(dict(files=files,bulk=large),indent=2))
 check(dest.with_suffix('.work'));dest.with_suffix('.work').rename(dest)
 manifest=dict(code=k,original=meta['raw_sha256'],sha256=hashfile(dest),bytes=dest.stat().st_size,bulk=large,full_checks=True)
 receipt.write_text(json.dumps(manifest,indent=1)+'\n')
 print(k,manifest['bytes'],len(large),flush=True)
if __name__=='__main__':
 for k in sys.argv[1:]:save(k)
