from pathlib import Path as P
import time,sys,os,subprocess,concurrent.futures as cf
here=P(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'solve'))
from run_job import environment
def run(tag):
    wd=base/tag
    while not (wd/'cont.sta').exists() or (wd/'cont.lck').is_file():
        if 'exited with errors'in (wd/'cont.log').read_text(errors='ignore').lower():raise ValueError(tag)
        time.sleep(20)
    assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY'in (wd/'cont.sta').read_text()
    tmp=wd/'analysis';tmp.mkdir(exist_ok=True)
    flags=sys.argv[2:] or ['extract','rings','check']
    with (wd/('extract_'+flags[0]+'.log')).open('ab')as fp:
        subprocess.run(['D:/Abaqus/Commands/abaqus.bat','python',str(here/'read_rated.py'),str(wd),*flags],cwd=tmp,env=environment(tmp),stdout=fp,stderr=subprocess.STDOUT,check=True)
    print('Extracted',tag,flush=True)
base=P(sys.argv[1]).resolve();assert base.drive.upper()=='D:'
with cf.ThreadPoolExecutor(2)as pool:list(pool.map(run,['R','R120']))
