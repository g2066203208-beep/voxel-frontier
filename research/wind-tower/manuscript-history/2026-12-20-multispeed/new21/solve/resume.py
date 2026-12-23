"""Recover the unchanged model from the last saved Gravity state after memory interruption."""
from pathlib import Path as P
import sys, subprocess, json, os, hashlib
sys.path.insert(0,str(P(__file__).resolve().parent))
from run_job import environment
wd=P(sys.argv[1]).resolve()
env=environment(wd)
msg=(wd/'run.msg').read_text(errors='replace')
sta=(wd/'run.sta').read_text(errors='replace')
assert 'insufficient memory' in msg and 'THE ANALYSIS HAS NOT BEEN COMPLETED' in sta
assert '   2    24' in sta and not (wd/'run.lck').exists() and (wd/'run.res').is_file()
s=(wd/'run.inp').read_bytes()
assert hashlib.sha256(s).hexdigest()==json.loads((wd/'model.json').read_bytes())['sha256']
tail=s[s.index(b'*Step, name=MODAL_30'):]
assert tail.count(b'*Modal Dynamic') in (4,5)
name='cont'
deck=wd/(name+'.inp')
with deck.open('xb') as fh:fh.write(b'*Heading\nRestart after complete gravity state, same modal and loading definitions.\n*Restart, read, step=2\n'+tail)
args=['D:/Abaqus/Commands/abaqus.bat','job='+name,'oldjob=run','input='+name+'.inp','cpus=2','memory=3600 mb','scratch='+str(wd/'temp'),'interactive']
with (wd/(name+'.log')).open('xb') as f:
    rc=subprocess.call(args,env=env,cwd=wd,stdout=f,stderr=subprocess.STDOUT)
s=(wd/(name+'.log')).read_text(errors='replace')
print(wd.name,rc,s[-250:],flush=True)
assert rc==0 and 'JOB cont COMPLETED' in s and 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (wd/(name+'.sta')).read_text(errors='replace')
