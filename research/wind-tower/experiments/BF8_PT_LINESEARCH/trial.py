from pathlib import Path
import subprocess,time
wd=Path('D:/temp/BF8_PT_linesearch_V13');job='V13_LS_trial';start=time.monotonic()
assert not (wd/(job+'.log')).exists()
for flags in [['input=BF8_PT_LS.inp','datacheck'],['continue']]:
 with (wd/(job+'_'+flags[-1]+'.console')).open('w') as log:
  p=subprocess.Popen(['cmd','/c','abaqus','job='+job,*flags,'cpus=4','interactive'],cwd=wd,stdout=log,stderr=subprocess.STDOUT)
  while p.poll() is None and time.monotonic()-start<575:time.sleep(3)
  if p.poll() is None:subprocess.run(['cmd','/c','abaqus','terminate','job='+job],cwd=wd,timeout=35)
  p.wait(timeout=60)
  if p.returncode:break
 print(flags,p.returncode,flush=True)
 if flags[-1]=='datacheck':
  t=(wd/(job+'.dat')).read_text(errors='replace');assert 'THE ANALYSIS HAS BEEN COMPLETED' in t or 'ERROR MESSAGE' not in t[-5000:]
