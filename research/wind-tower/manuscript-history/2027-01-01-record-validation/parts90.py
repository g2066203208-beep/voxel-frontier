"""Prepare fixed size pieces on D for verified file transfer. Original files unchanged."""
from pathlib import Path as P
import json,hashlib,sys
def split(f):
 assert P.cwd().drive=='D:'and f.resolve().is_relative_to(P('..').resolve())and f.is_file()
 out=P('parts');out.mkdir(exist_ok=True)
 name='_'.join(f.parts[1:]) if f.parts[0]=='saved' and len(f.parts)>2 else f.name
 if f.name=='F.npy':name=f.parts[-3].removesuffix('_data')+'_'+f.parts[-2]+'_F.npy'
 meta=out/(name+'.json')
 part=98000000
 digest=hashlib.sha256();item=dict(source=f.as_posix(),name=name,total=f.stat().st_size,parts=[])
 with f.open('rb')as stream:
  for i,data in enumerate(iter(lambda:stream.read(part),b''),1):
   sha=hashlib.sha256(data).hexdigest();digest.update(data)
   s=out/(name+'.%03d'%i)
   if s.exists():assert hashlib.sha256(s.read_bytes()).hexdigest()==sha
   else:
    with s.open('xb')as target:target.write(data)
   item['parts'].append(dict(path=s.as_posix(),bytes=len(data),sha256=sha))
 item['sha256']=digest.hexdigest()
 assert sum(v['bytes']for v in item['parts'])==item['total']
 if meta.exists():assert json.loads(meta.read_text())==item
 else:meta.write_text(json.dumps(item,indent=1)+'\n')
 print(meta.as_posix(),item['total'],len(item['parts']),flush=True)
for f in sys.argv[1:]:split(P(f))
