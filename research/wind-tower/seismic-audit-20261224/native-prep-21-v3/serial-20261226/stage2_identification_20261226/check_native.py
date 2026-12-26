"""Verify native logs and hashes. Do not infer acceptance of physics from JOB COMPLETED."""
import sys,re,json,hashlib
from pathlib import Path as P
assert __debug__ and P.cwd().drive.upper()=='D:'
def hashfile(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
def txt(p):return p.read_text(encoding='utf8',errors='replace')
def warn(path):
 return [re.sub(r'line \d+:','line N:',s.strip()) for s in txt(path).splitlines() if s.strip().startswith('***WARNING:')]
ref=warn(P('../stage1_synthesis_20261226/run_dc.dat'))
assert len(ref)==12
def verify(folder,sha,files):
 f=P(folder);assert not (f/'run.lck').exists() and hashfile(f/'run.inp')==sha
 dc='ANALYSIS DATACHECK COMPLETE';done='THE ANALYSIS HAS COMPLETED SUCCESSFULLY'
 assert dc in txt(f/'run_dc.dat') and 'Abaqus JOB run_dc COMPLETED' in txt(f/'dc.log')
 assert done in txt(f/'run.sta') and 'Abaqus JOB run COMPLETED' in txt(f/'solve.log')
 assert warn(f/'run_dc.dat')==warn(f/'run.dat')==ref
 for n in ('run_dc.dat','run_dc.msg','run.dat','run.msg'):
  assert not re.search(r'^\s*\*\*\*ERROR',txt(f/n),flags=re.M)
 s=txt(f/'run.msg')
 assert 'Abaqus 2025' in s and all(re.search(r'^\s*0\s+'+v,s,re.M) for v in ('WARNING MESSAGES DURING ANALYSIS','ERROR MESSAGES'))
 files='run.inp run.odb run_dc.dat run_dc.msg dc.log run.sta run.msg run.dat solve.log'.split()+files
 return dict(abaqus='2025',native=done,dc=dc,warning_headers_normalized=ref,analysis_warnings=0,errors=0,console_free_lists='free lists' in txt(f/'solve.log').lower(),wallclock_standard_s=int(re.findall(r'^\s*WALLCLOCK TIME \(SEC\)\s*=\s*(\d+)',s,re.M)[-1]),hashes={x:hashfile(f/x) for x in files},auxiliary={x:dict(sha256=hashfile(f/x),size=(f/x).stat().st_size) for x in ['run.sim','run_dc.odb'] if (f/x).is_file()})
if sys.argv[1]=='C96':
 assert 'READ_OK 6' in txt(P('reader.out'))
 data=verify('.',json.loads(txt(P('c31_input.json')))['new_sha256'],['reader.out','C96/initial.npz','C96/critical.npz']+sorted(x.as_posix() for x in P('C96').glob('*_dS.npy')))
 name='c31_evidence.json'
elif sys.argv[1]=='pt':
 jobs=json.loads(txt(P('pt_input.json')))['jobs']
 data={k:verify(k,v['sha256'],['initial.npz','local.npz','extract.log']) for k,v in jobs.items()}
 name='pt_evidence.json'
with open(name,'x') as f:json.dump(data,f,indent=2)
print(name,'OK')
