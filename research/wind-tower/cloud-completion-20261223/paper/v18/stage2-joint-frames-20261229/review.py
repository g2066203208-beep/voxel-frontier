"""Audit native messages. Keep the parent job's separate warning register."""
from build_restart import *
def readd(f):
    t=f.read_text(encoding='latin1')
    assert not re.search(r'(?i)\*\*\*\s*(?:ERROR|FATAL)',t)
    return t
def warn(t):
    return [' '.join(x.split()) for x in re.findall(r'(?mi)^\s*\*\*\*\s*WARNING:.*(?:\n[ \t]{10,}[^*\s].*)*',t)]
def inspect(key,job):
    d=h/key
    assert job in ['dc','cont']
    a=js(d/'case.json');b=js(d/(job+'.json')); assert b['sha256']==a['sha256']==sha(d/'restart.inp')
    p=q/a['parent']
    for ext,digest0 in a['restart'].items():
        assert sha(d/('parent.'+ext))==digest0
    dat=readd(d/(job+'.dat'));msg=readd(d/(job+'.msg'));log=readd(d/(job+'.log'))
    assert 'Abaqus JOB '+job+' COMPLETED' in log and not (d/(job+'.lck')).exists()
    assert re.search(r'STEP\s+1\s+INCREMENT\s+20\s+HAS BEEN FOUND ON THE RESTART FILE',dat)
    w=warn(dat); wm=warn(msg)
    ref=warn(readd(base.parent/'run_dc.dat'))
    print(key,job,'time',b['elapsed_s'],'dat',len(w),'msg',len(wm),[x[:170] for x in w if x not in ref],wm[:2])
    assert not wm and len(w)==2 and set(w)<=set(ref) and 'STRAIN OUTPUT REQUEST LE' in w[0] and 'velocity initial condition' in w[1]
    par=warn(readd(p/'run.dat'))
    assert len(par)==(11 if key=='R8' else 10)
    r=dict(mesh=key,job=job,input=b['sha256'],seconds=b['elapsed_s'],dc_or_cont_warnings=w,warning_count=len(w),msg_warnings=wm,parent_warnings=par,errors=0,dat=sha(d/(job+'.dat')),msg=sha(d/(job+'.msg')),notes=sorted(set(re.findall(r'(?m)^\s*(\*\*\*NOTE:.*)',dat))),parentStep=1,parentIncrement=20)
    if job=='dc':
        assert 'ANALYSIS DATACHECK COMPLETE' in dat
        r['released']=True
    else:
        assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in readd(d/'cont.sta')
        rows=[x.split() for x in readd(d/'cont.sta').splitlines() if re.match(r'^\s*\d+\s+\d+\s+',x)]
        assert rows[-1][:2]==['4','26999'] and min(int(a[0])for a in rows)>=2
        assert w==js(d/'dc_review.json')['dc_or_cont_warnings']
        r.update(odb_sha256=sha(d/'cont.odb'),bytes=(d/'cont.odb').stat().st_size,complete=True)
    if 'NOT ENOUGH MEMORY' in log:r['console_memory_note']='Free lists cleared'
    path=d/(job+'_review.json')
    if path.exists():assert js(path)==r
    else:path.write_text(json.dumps(r,indent=2))
if __name__=='__main__':inspect(*sys.argv[1:])