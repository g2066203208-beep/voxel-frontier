"""Read and verify the two original data volumes. --restore writes a new file; never overwrites."""
from pathlib import Path as P
import json,hashlib,zipfile,sys
home=P(__file__).resolve().parent
info=json.loads((home/'restore.json').read_text())
h=hashlib.sha256()
for b in info['blocks']:
 f=home/b['file']
 assert f.parent==home and hashlib.sha256(f.read_bytes()).hexdigest()==b['sha256']
 with zipfile.ZipFile(f) as z:
  assert z.testzip() is None and z.namelist()==['block.bin']
  x=z.read('block.bin')
  assert len(x)==b['bytes'];h.update(x)
assert h.hexdigest()==info['sha256']
if '--restore' in sys.argv:
 p=home/'BEAR56_extracted_tensors.npz'
 with p.open('xb') as fp:
  for b in info['blocks']:
   with zipfile.ZipFile(home/b['file']) as z:fp.write(z.read('block.bin'))
 assert hashlib.sha256(p.read_bytes()).hexdigest()==info['sha256']
print('OK',h.hexdigest())
