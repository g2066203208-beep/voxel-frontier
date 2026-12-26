from pathlib import Path as P
import json,hashlib,re,zipfile
def sha(p):
 h=hashlib.sha256()
 with P(p).open('rb') as f:
  for z in iter(lambda:f.read(4<<20),b''):h.update(z)
 return h.hexdigest()
def load(p):return P(p).read_text(encoding='utf8',errors='replace')
def capture():
 assert not P('run.lck').exists()
 m=load('run.msg')
 warning=lambda f:[q.strip() for q in load(f).splitlines() if q.lstrip().startswith('***WARNING:')]
 w=warning('run_dc.dat'); assert w==warning('run.dat') and len(w)==13
 assert 'ANALYSIS DATACHECK COMPLETE' in load('run_dc.dat') and 'Abaqus JOB run_dc COMPLETED' in load('dc.log')
 assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in load('run.sta') and 'Abaqus JOB run COMPLETED' in load('solve.log')
 assert 'verified native pulse solve' in load('reviewed.out')
 files=['pulse.py','run_pulse_reviewed.ps1','pulse_manifest.json','run.inp','run_dc.dat','run_dc.msg','dc.log','run.sta','run.dat','run.msg','solve.log','reviewed.out']
 out=dict(abaqus=2025,purpose='two unit response functions, no new hazard input',dc=load('dc.log').strip().splitlines()[-1],sta=load('run.sta').strip().splitlines()[-1].strip(),solver=load('solve.log').strip().splitlines()[-1],message_log=m[m.rindex('ANALYSIS SUMMARY'):].splitlines()[-26:],input_warnings=w,sha256={str(f):sha(f) for f in files+['run.odb']})
 assert out['sha256']['run.inp']==json.loads(load('pulse_manifest.json'))['pulse_deck_sha256']
 P('native_evidence.json').write_text(json.dumps(out,indent=2),encoding='utf8')
 if not P('pulse_native_logs.zip').exists():
  with zipfile.ZipFile('pulse_native_logs.zip','x',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
   for f in files+['native_evidence.json']:z.write(f)
 with zipfile.ZipFile('pulse_native_logs.zip') as z:
  assert z.testzip() is None
  for f in files:assert hashlib.sha256(z.read(f)).hexdigest()==out['sha256'][f]
 print('native archive checked',sha('pulse_native_logs.zip'))
if __name__=='__main__':capture()