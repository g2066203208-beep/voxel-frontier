"""Private archives only. Verify ZIP members against originals, split at 23 MB. Retain original ODB."""
from pathlib import Path as P
from zipfile import ZipFile,ZIP_DEFLATED
from hashlib import sha256
import json,sys
assert __debug__ and P.cwd().name=='stage2_identification_20261226' and P.cwd().drive.upper()=='D:' and not P('../PAUSE_EQ').exists()
def sha(b):return sha256(b).hexdigest()
def pack(tag,paths):
 name='stage2_identification_20261226_'+tag+'.zip';file=P(name)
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

logs='run_dc.dat run_dc.msg dc.log run.sta run.msg run.dat solve.log'.split()
if sys.argv[1]=='logs':
 files=[P(x) for x in logs+'c31.out c31.err reader.out reader.err c31_deck.py c31_input.json c31_run.ps1 c31_read.py c31_read.ps1 C96/initial.npz C96/critical.npz'.split()]
 files+=sorted(P('C96').glob('*_dS.npy'))
 assert len(files)==23
 pack('logs',files)
elif sys.argv[1]=='report':
 files=[p for p in P().iterdir() if p.is_file() and (p.suffix in ('.csv','.py','.ps1','.md','.svg','.pdf') or p.name.startswith(('pt_','c31_')) and p.suffix=='.json')]
 for sub in ('P99','P101'):
  files.extend(P(sub)/x for x in logs+['initial.npz','local.npz','extract.log'])
 files+=[P('paired.out'),P('paired.err')]
 pack('report',sorted(files))
