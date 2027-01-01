from response import *
import zipfile
def verify():
 assert __debug__ and P.cwd().drive=='D:'
 root=P('..').resolve();assert root==P('D:/WT52/J31')
 receipt=js('preserved_old.json')
 remote={v['name']:v for v in receipt['receipts']}
 assert len(remote)==15 and all(v['verified']for v in remote.values())
 prev=js('previous_blobs.json')
 assert len(prev['checked'])==13
 for e in prev['checked']:
  v=(root/e['name']).read_bytes()
  assert len(v)==e['size'] and hashlib.sha1(b'blob '+str(len(v)).encode()+b'\0'+v).hexdigest()==e['sha']
  with zipfile.ZipFile(io.BytesIO(v))as z:assert z.testzip() is None
 out=[]
 for k in ['R4B','I4B','G324','G624','C96B']:
  base=P('saved');x=js(base/k/'readback.json');d=root/k
  src=js(root/(k+'_odb.json'));native=js(root/(k+'_run.json'));packed=js(base/(k+'_assets.json'))
  assert native['passed'] and src['unchanged'] and x['verified_original_hash']
  assert not (d/'run.lck').exists()
  assert packed['full_checks']and src['sha256']==packed['original']==x['raw_sha256']
  assert filehash(d/'run.inp')==x['input_sha256']==native['deck']
  large=packed['bulk'];size=0
  for e in large:
   a=P(e['path']);assert a.resolve().is_relative_to(root)
   assert e['bytes']==a.stat().st_size and e['sha256']==filehash(a)
   if a.name=='F.npy':
    b=np.load(a,mmap_mode='r');assert len(b)==x['step'][a.parent.name]['frames']
   if a.suffix=='.zip':
    with zipfile.ZipFile(a)as f:assert f.testzip()is None
   size+=e['bytes']
  arr=[k+'_states.zip',k+'_assets.zip',k+('_local.npz' if k[0]in 'RI'else'_critical.zip')]
  for a in arr:
   f=root/a if a.endswith('npz')else base/a
   r=remote[a]
   assert f.stat().st_size==r['bytes'] and filehash(f)==r['sha256']
   with f.open('rb')as stream:
    for chunk in r['parts']:
     assert hashlib.sha256(stream.read(chunk['bytes'])).hexdigest()==chunk['sha256']
    assert not stream.read(1)
   with zipfile.ZipFile(f)as z:assert z.testzip()is None
  if k[0]not in 'RI':
   caps=js(base/(k+'_critical.json'))
   assert caps['verified'] and {v['step']:v['frame_count']for v in caps['steps']}=={n:m['frames']for n,m in x['step'].items()}
   assert max(v['max_error_MPa']for v in caps['steps'])<.0001
  f=d/'run.odb'
  assert f.stat().st_size==x['raw_bytes'] and f.resolve()==f and (not f.is_symlink())and not d.is_symlink()
  out.append(dict(case=k,odb_bytes=x['raw_bytes'],odb_sha256=x['raw_sha256'],input_sha256=x['input_sha256'],sources=arr,bulk_bytes_on_D=size,frames=sum(r['frames']for r in x['step'].values()),verified=True))
  print(k,out[-1]['frames'],flush=True)
 dump('old_guard.json',dict(github=prev['sha'],drive=receipt['folder'],jobs=out))
if __name__=='__main__':verify()
