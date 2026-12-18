from make_pt import sha,P,json; import sys
import subprocess as sp,time,shutil
for k in sys.argv[1:]:
 d=P(k);assert not (d/'run.odb').exists() and shutil.disk_usage('.').free>3*2**30
 assert sha(d/'run.inp')==json.loads((d/'source.json').read_text())['input_sha256']
 for stage in ('check','run'):
  args=['abaqus.bat','job='+stage,'input=run.inp','cpus=2','memory=1200 mb','interactive']+(['datacheck'] if stage=='check' else [])
  with (d/(stage+'.log')).open('xb') as f:rc=sp.call(args,cwd=d,stdout=f,stderr=sp.STDOUT)
  log=(d/(stage+'.log')).read_text(errors='replace');print(k,stage,rc,log[-500:],flush=True);assert rc==0 and 'COMPLETED' in log
 assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (d/'run.sta').read_text()

