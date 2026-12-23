"""Use A group's actual Gravity checkpoint with two newly computed NTM wind histories.
Main version B omits pure EQ07 because A has solved it already. Independent dynamic steps."""
from pathlib import Path as P
import sys,hashlib,os,shutil,json,re,subprocess
here=P(__file__).resolve().parent
sys.path.insert(0,str(here))
from run_job import environment
def sha(path):
    with path.open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
def run(root,tag):
    assert tag in ('B','B120')
    src=root/('A'+tag[1:]);wd=root/tag
    assert wd.drive=='D:' and src.drive=='D:'
    assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (src/'cont.sta').read_text(errors='replace')
    srcinfo=json.loads((src/'model.json').read_bytes())
    info=json.loads((wd/'model.json').read_bytes())
    for k in ['structure','cloads','dt_s','thickness_mm','quake']:assert info[k]==srcinfo[k]
    for path,m in [(wd,info),(src,srcinfo)]:assert sha(path/'run.inp')==m['sha256']
    assert not (wd/'cont.odb').exists() and not (wd/'cont.inp').exists()
    assert shutil.disk_usage(root).free>4500000000
    def split(path):
        s=(path/'run.inp').read_text(encoding='ascii')
        hd,tail=s.split('*Step, name=MODAL_30',1)
        amps=re.findall(r'(?im)^\*Amplitude, name=([A-Za-z0-9_]+), time=STEP TIME\n([^*]*)',hd)
        return re.sub(r'(?im)^\*Amplitude, name=[A-Za-z0-9_]+, time=STEP TIME\n[^*]*','',hd),dict(amps),'*Step, name=MODAL_30'+tail
    h,am,tail=split(wd);h0,am0,tail0=split(src)
    assert h==h0 and tail.split('*End Step',1)[0]==tail0.split('*End Step',1)[0]
    assert set(am)&set(am0)=={'CE_X','CE_Z'} and all(am[x]==am0[x] for x in set(am)&set(am0))
    assert len(am)==302 and len(am0)==304 and tail.count('*Modal Dynamic')==4
    ss='*Heading\nR4 new winds on the unchanged Gravity equilibrium.\n*Restart, read, step=2\n'
    for nm,x in am.items():
        if nm not in am0:ss+='*Amplitude, name='+nm+', time=STEP TIME\n'+x
    with (wd/'cont.inp').open('xb')as fp:fp.write((ss+tail).encode('ascii'))
    provenance={'base':src.name,'base_inp':srcinfo['sha256'],'standalone_inp':info['sha256'],'restart_inp':sha(wd/'cont.inp'),'inherited_amplitudes':['CE_X','CE_Z'],'added_wind_amplitudes':300,'source_files':{}}
    for ext in ('mdl','stt','res','prt','sim','odb'):
        name='run.'+ext
        assert not (wd/name).exists()
        shutil.copyfile(src/name,wd/name)
        sig=sha(src/name);assert sha(wd/name)==sig
        provenance['source_files'][name]=sig
    (wd/'provenance.json').write_text(json.dumps(provenance,indent=2))
    env=environment(wd)
    for job in ['check','cont']:
        args=['D:/Abaqus/Commands/abaqus.bat','job='+job,'oldjob=run','input=cont.inp','cpus=2','memory=3600 mb','scratch='+str(wd/'temp'),'interactive']
        if job=='check':args.append('datacheck')
        with (wd/(job+'.log')).open('xb') as fp:
            rc=subprocess.call(args,cwd=wd,env=env,stdout=fp,stderr=subprocess.STDOUT)
        print(tag,job,rc,flush=True)
        assert rc==0 and ('JOB '+job+' COMPLETED') in (wd/(job+'.log')).read_text(errors='replace')
    assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (wd/'cont.sta').read_text(errors='replace')
if __name__=='__main__':run(P(sys.argv[1]).resolve(),sys.argv[2])
