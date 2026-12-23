"""Run a fresh Abaqus 2025 deck with its scratch and user profiles under the D: job folder."""
from pathlib import Path as P
import sys,json,os,subprocess,hashlib,shutil,time
def environment(w):
    w=w.resolve()
    assert w.drive.upper()=='D:' and w.is_dir()
    env=os.environ.copy()
    for nm,sub in {'TEMP':'temp','TMP':'temp','TMPDIR':'temp','HOME':'profile','USERPROFILE':'profile','APPDATA':'profile/app','LOCALAPPDATA':'profile/local','XDG_CACHE_HOME':'cache','PYTHONPYCACHEPREFIX':'cache','MPLCONFIGDIR':'cache','ABQ_TMPDIR':'temp'}.items():
        (w/sub).mkdir(exist_ok=True,parents=True)
        env[nm]=str(w/sub)
    for key in ('PYTHONPATH','PYTHONHOME','PYTHONUTF8','PYTHONIOENCODING'):env.pop(key,None)
    env.update(HOMEDRIVE='D:',HOMEPATH=str(w/'profile')[2:],PYTHONNOUSERSITE='1',PYTHONDONTWRITEBYTECODE='1')
    return env
def go(w):
    w=w.resolve()
    assert not (w/'run.odb').exists()
    assert hashlib.sha256((w/'run.inp').read_bytes()).hexdigest()==json.loads((w/'model.json').read_bytes())['sha256']
    env=environment(w)
    for stage in ['check','run']:
        assert shutil.disk_usage(w).free>4*2**30
        cmd=['D:/Abaqus/Commands/abaqus.bat','job='+stage,'input=run.inp','cpus=2','memory=1500 mb','scratch='+str(w/'temp'),'interactive']
        if stage=='check':cmd+=['datacheck']
        log=w/(stage+'.log')
        t=time.time()
        with log.open('xb') as fh:
            rc=subprocess.call(cmd,cwd=w,env=env,stdout=fh,stderr=subprocess.STDOUT)
        text=log.read_text(errors='replace')
        print(w.name,stage,round(time.time()-t,1),rc,text[-290:],flush=True)
        assert rc==0 and 'JOB '+stage+' COMPLETED' in text
    assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (w/'run.sta').read_text(errors='replace')
if __name__=='__main__':go(P(sys.argv[1]))
