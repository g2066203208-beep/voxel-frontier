"""Private archives only. Verify ZIP members against originals, split at 23 MB. Retain original ODB."""
from pathlib import Path as P
from zipfile import ZipFile,ZIP_DEFLATED
from hashlib import sha256
import json,sys
assert __debug__ and P.cwd().name=='operating_20261226' and P.cwd().drive.upper()=='D:' and not P('../PAUSE_EQ').exists()
def sha(b):return sha256(b).hexdigest()
def pack(tag,paths):
 name='operating_20261226_'+tag+'.zip';file=P(name)
 files=list(dict.fromkeys(paths));manifest={}
 assert files
 with ZipFile(file,'x',compression=ZIP_DEFLATED,compresslevel=4) as z:
  for f in files:
   assert f.is_file() and not f.is_symlink() and f.suffix.lower() not in ['.inp','.inc','.odb']
   key=f.as_posix().replace('../stage1_20261226/','levels/')
   assert '..' not in key and not f.is_absolute()
   z.write(f,key);manifest[key]=sha(f.read_bytes())
  z.writestr('members.json',json.dumps(manifest,indent=2))
 with ZipFile(file) as z:
  assert z.testzip() is None and all(sha(z.read(k))==h for k,h in manifest.items())
 parts=[];h=sha256()
 with file.open('rb') as fp:
  while True:
   buf=fp.read(23000000)
   if not buf:break
   h.update(buf)
   v=name
   if file.stat().st_size>23000000:
    v+='.%03d'%(len(parts)+1)
    with open(v,'xb') as out:out.write(buf)
   assert sha(P(v).read_bytes())==sha(buf)
   parts.append(dict(name=v,bytes=len(buf),sha256=sha(buf)))
 assert h.hexdigest()==sha(file.read_bytes())
 with open('list_'+tag+'.json','x') as out:json.dump(dict(zip=name,sha256=h.hexdigest(),bytes=file.stat().st_size,members=len(files),parts=parts),out,indent=2)
 print(name,file.stat().st_size,len(files),len(parts),flush=True)
if sys.argv[1]=='logs':
 a=P('../stage1_20261226')
 pack('logs',[P(x) for x in 'build_operating.py run_operating.ps1 run_dc.dat run_dc.msg dc.log solve.log run.dat run.msg run.sta input_review.json native.out native.err readall.err auto_read.ps1 read_operating.py archive_operating.py'.split()]+sorted(P().glob('reuse_*'))+[x for x in sorted(a.glob('levels_*')) if x.suffix not in ('.npz','.npy')]+[a/'monitors.csv'])
else:
 for step in sys.argv[1:]:
  if step=='report':
   pack('report',sorted([x for x in P().iterdir() if x.is_file() and (x.suffix in ('.py','.svg','.md','.pdf') or x.name.startswith('native_') and x.suffix in ('.json','.csv') or x.name in ('history_exact.npz','whole_frames.npz','key.out','readok.out','read0.out','read1.out','read2.out'))]))
  else:
   folder=P(step)
   assert step in ('WE_114_D05','E_D05','W_114') and (folder/'critical.npz').exists()
   files=sorted([x for x in folder.iterdir() if x.suffix in ('.json','.csv','.npz')])
   assert len(files)==12,len(files)
   pack(step,files)
