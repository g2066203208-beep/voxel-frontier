"""Wait on standard analysis completion flags. Extract from read-only databases."""
import time,sys,os,subprocess,hashlib,json
from pathlib import Path as P
here=P(__file__).resolve().parent
sys.path.insert(0,str(here))
from run_job import environment
def postprocess(wd,scale,primary=True):
    while (wd/'cont.lck').is_file() or not (wd/'cont.sta').exists():time.sleep(15)
    for i in range(8):
        if 'JOB cont COMPLETED' in (wd/'cont.log').read_text(errors='replace'):break
        time.sleep(5)
    assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (wd/'cont.sta').read_text(errors='replace')
    read=wd/'analysis'
    read.mkdir(exist_ok=True);env=environment(read)
    def go(script,*args):
        subprocess.run(['D:/Abaqus/Commands/abaqus.bat','python',str(here/(script+'.py')),*map(str,args)],cwd=read,env=env,check=True)
    if primary:
        go('extract',wd,wd/'post')
        (wd/'post/finished.json').write_text(json.dumps({'fields':sorted(p.name for p in (wd/'post').glob('*_frames.csv'))}))
    go('intensities',wd.parent,wd.name,scale)
if __name__=='__main__':postprocess(P(sys.argv[1]).resolve(),P(sys.argv[2]).resolve(),'--intensity-only' not in sys.argv)
