"""Complete the second batch only after the new loads have been verified. No extra wind or E-only solves."""
from pathlib import Path as P
import sys,subprocess,json,hashlib,time,shutil,os
from concurrent.futures import ThreadPoolExecutor
here=P(__file__).resolve().parent
root=P(sys.argv[1]).resolve()
assert root.drive.upper()=='D:'
work=root/'FE21'
def launch(path,*params):
    subprocess.run([sys.executable,'-B','-u',str(path),*map(str,params)],check=True)
def ready():
    for speed in ['15','24']:
        key='native-full-'+speed+'-NTM'
        z=root/'Wind21'/(key+'.npz')
        if not z.exists():return False
        v=json.loads((here.parent/'wind'/key/'transfer.json').read_bytes())
        assert v['loads_sha256']==hashlib.sha256(z.read_bytes()).hexdigest()
        assert v['controller']['samples']==12000
        for suffix in ('TurbSim','OpenFAST'):
            assert suffix+' terminated normally' in (root/'Wind21'/key/('TurbSim.log' if suffix=='TurbSim' else 'openfast.log')).read_text(errors='replace')
    return True
while not ready():
    flag=root/'Wind21/watch.json'
    status=json.loads(flag.read_bytes()) if flag.exists() else {}
    assert not any('failed' in s.lower() for s in status.get('cases',{}).values()),status
    time.sleep(40)
assert shutil.disk_usage(root).free>6100000000
print('Wind verified',time.strftime('%Y-%m-%d %T'),flush=True)
for tag,mm in [('B',100),('B120',120)]:
    launch(here/'build.py',work/tag,mm,root,'B')
launch(here.parent/'validation/balance.py',root,'B')
print('Input checks OK',time.strftime('%Y-%m-%d %T'),flush=True)
def run(tag):
    launch(here/'wind_restart.py',work,tag)
    launch(here/'read_jobs.py',work/tag,root/'Pair20261220/spectra21/anchors.csv')
with ThreadPoolExecutor(max_workers=2) as ex:
    list(ex.map(run,['B','B120']))
launch(here/'compare_results.py',work,'B')
launch(here/'summary.py',work,'B')
print('Secondary computation complete',time.strftime('%Y-%m-%d %T'),flush=True)
