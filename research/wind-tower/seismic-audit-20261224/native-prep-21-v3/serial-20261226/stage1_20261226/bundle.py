from pathlib import Path as P
import json,hashlib,zipfile,sys
def sha(p):
 h=hashlib.sha256()
 with P(p).open('rb') as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 return h.hexdigest()
def pack(which,items):
 prefix='stage1_20261226_'+which
 target=P(prefix+'.zip');items=sorted(set(items))
 assert all(p.is_file() and p.parent==P('.') for p in items)
 if not target.exists():
  with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as f:
   for p in items:f.write(p)
 with zipfile.ZipFile(target) as f:
  assert set(f.namelist())==set(map(str,items))
  for p in items:
   with f.open(p.name) as z:
    h=hashlib.sha256()
    for b in iter(lambda:z.read(1<<20),b''):h.update(b)
    assert h.hexdigest()==sha(p)
 parts=[]
 with target.open('rb') as z:
  while True:
   chunk=z.read(24000000)
   if not chunk:break
   if target.stat().st_size>24000000:
    p=P(target.name+'.%03d'%(len(parts)+1))
    if not p.exists():p.write_bytes(chunk)
   else:p=target
   assert sha(p)==hashlib.sha256(chunk).hexdigest()
   parts.append(dict(name=p.name,sha256=sha(p),bytes=len(chunk)))
 info=dict(key='stage1_20261226',name=target.name,sha256=sha(target),bytes=target.stat().st_size,parts=parts,files={p.name:sha(p) for p in items},verified=True)
 P(prefix+'.json').write_text(json.dumps(info,indent=2),encoding='utf8')
 print(target,info['bytes'],len(parts))
if __name__=='__main__':
 assert __debug__ and 'analysis complete' in P('analyse.out').read_text() and 'VALIDATED' in P('check.log').read_text()
 files=[p for g in ['*.csv','*.py','*.md','*.svg','*.pdf','*.ps1'] for p in P().glob(g) if p.name!='run_pulse.ps1']
 files+=[P(f) for f in ['pulse_manifest.json','pulse_history.json','native_evidence.json','check.log','sweep.log','reviewed.out','after.out','analyse.out']]
 pack('report',files)
 pack('pulse',[P(f) for f in ['pulse_native_logs.zip','rna_X.npy','rna_Z.npy','stress_X.npy','stress_Z.npy','pulse_history.json','pulse_manifest.json','read.log','read_pulse.py','validate.py','direction.py']])