"""Check native inputs and projected arrays before archival. No deletion.
The private archive holds INP and the entire extracted set. The public result
archive holds numeric summaries and trajectories, without personal info.
"""
from pathlib import Path as P
import json,zipfile,hashlib,os,sys,re,csv
def sha(f):
 with f.open('rb')as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def j(f):return json.loads(P(f).read_text(encoding='utf-8-sig'))
def archive(name,files,private):
 target=P('stored')/name
 target.parent.mkdir(exist_ok=True)
 assert not any('private'in str(f) for f in files)
 assert len(files)==len(set(files)) and len(files)>1
 files=sorted(files)
 manifest={str(f.as_posix()):dict(bytes=f.stat().st_size,sha256=sha(f)) for f in files}
 tmp=target.with_suffix('.part')
 if not target.exists():
  with zipfile.ZipFile(tmp,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=2 if private else 5)as z:
   for f in files:
    if not private and f.suffix in ['.json','.csv','.txt']:
     assert not re.search(rb'(?i)DESKTOP-[A-Z0-9]{5}|wxid[_]|github[_]pat[_]|[\\/]Users[\\/]|token[=:]|@gmail',f.read_bytes())
    z.write(f,f.as_posix())
   z.writestr('hashes.json',json.dumps(manifest,indent=1)+'\n')
  print(name,'written',tmp.stat().st_size,flush=True)
 else:tmp=target
 with zipfile.ZipFile(tmp)as z:
  assert set(z.namelist())==set(manifest)|{'hashes.json'}
  assert json.loads(z.read('hashes.json'))==manifest
  for a,meta in manifest.items():
   with z.open(a)as fd:
    assert hashlib.file_digest(fd,'sha256').hexdigest()==meta['sha256']
 if tmp!=target:tmp.rename(target)
 info=dict(name=name,private=private,bytes=target.stat().st_size,sha256=sha(target),files=manifest)
 dest=target.with_suffix('.json')
 if dest.exists():assert j(dest)==info
 else:dest.write_text(json.dumps(info,indent=1)+'\n',encoding='utf-8')
 print(name,'verified',len(files),info['sha256'],flush=True)
def native(c):
 root=P(c+'_extract');h=j(root/'receipt.json')
 assert sha(P(c)/'run.inp')==h['deck'] and h['read_only']
 if c!='A90':assert j(c+'_run.json')['passed']
 assert j(c+'_quality.json')['ok']
 files=[P(c)/'run.inp',P(c+'_input.json'),P(c+'_quality.json'),root/'receipt.json']
 if c=='A90':files.append(P('partial.json'))
 for path,h0 in h['artifacts'].items():
  f=root/path;assert sha(f)==h0;files.append(f)
 if c=='AW90':files.extend([P('alignment.json'),P('AW_to_A.npy')])
 archive('WT52_'+c+'_native.zip',files,True)
def results(c):
 assert j(c+'_quality.json')['ok']
 files=[P(c+'_all_'+x)for x in ['cases.csv','peaks.csv','ledger.csv','profiles.npz']]
 files.extend([P(c+'_'+t)for t in ['operators.npz','sections.csv','levels.csv','modal_transfer.csv','wind_eq_vectors.csv','wind_eq_curves.csv.gz','window_tests.csv']])
 ledger=list(csv.DictReader(open(c+'_all_ledger.csv',encoding='utf-8-sig')))
 assert len(ledger)==len(set(v['key']for v in ledger))==576
 for v in ledger:
  f=P(c+'_history')/(v['key']+'.npz')
  assert sha(f)==v['sha256']
 for gp in ['E','W11','W25','W50']:
  for piece in ['coverage','joint_ticks','overlap','triggers','range','simultaneous','vector_split','stress_split','mode_split']:
   files.append(P(c+'_'+gp+'_'+piece+'.csv'))
  extra=P(c+'_'+gp+'_modal_curves.csv')
  if extra.exists():files.append(extra)
 archive(c+'_readings.zip',files,False)
if __name__=='__main__':
 assert P.cwd().drive=='D:'
 for c in sys.argv[2:]:{'native':native,'results':results}[sys.argv[1]](c)
