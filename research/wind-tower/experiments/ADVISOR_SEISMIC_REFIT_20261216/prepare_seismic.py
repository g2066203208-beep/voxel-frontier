"""Prepare candidate earthquake-only and paired inputs. NEVER start a solver.
Parameterization is not site-specific code approval.
"""
import argparse,csv,hashlib,io,json,os,re,runpy,shutil,subprocess,sys,zipfile
from pathlib import Path
import numpy as np
P=argparse.ArgumentParser()
P.add_argument('--scenario',choices=['K2_CAP3','K4_CAP5','ALL'],default='ALL')
P.add_argument('--case',default='ALL')
a=P.parse_args()
root=Path.cwd();out=root/'seismic-candidate-decks';out.mkdir(exist_ok=False)
src=root/'research/wind-tower/formal-run/R57-v1'
eq=root/'public/thesis-studio/seismic-archive/v7'
refit=root/'refit'
receipt_path=next(refit.rglob('receipt.json'));fit=json.loads(receipt_path.read_text())
archive=src/'R57_Formal_Wind_Seismic_V1.zip'
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
ver=json.loads((src/'verification.json').read_text())
assert sha(archive)==ver['zip_sha256']
meta=json.loads((eq/'summary.json').read_text())
byid={r['id']:r for r in meta['selected']}
package=out/'work'
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for x in z.namelist():assert not Path(x).is_absolute() and '..' not in Path(x).parts
    z.extractall(package)
runner=next(package.rglob('run.py'));package=runner.parent
scens=['K2_CAP3','K4_CAP5'] if a.scenario=='ALL' else [a.scenario]
cases=list(byid)+['NTM_EQ04','1ETM_EQ04'] if a.case=='ALL' else [a.case]
with (src/'cases.csv').open(encoding='utf-8-sig') as f:allowed={r['case']:r for r in csv.DictReader(f)}
assert all(c in allowed and allowed[c]['earthquake'] in byid for c in cases)
def forbid(*args,**kwargs):raise RuntimeError('NO_SOLVER')
subprocess.Popen=subprocess.run=subprocess.call=subprocess.check_call=subprocess.check_output=os.system=forbid
def angle(s):
    if s=='E':return np.pi/2
    if s=='N':return 0.
    m=re.fullmatch(r'([NS])(\d+) *([EW])',s)
    assert m,s
    n=float(m[2])
    d=(n if m[3]=='E' else -n) if m[1]=='N' else (180-n if m[3]=='E' else 180+n)
    return np.deg2rad(d)
def amplitude_blocks(text):
    pat=re.compile(r'(?im)^\*Amplitude[^\r\n]*\bname\s*=\s*(EQ_X_EAST_SI|EQ_Z_MINUS_NORTH_SI)(?=[,\s]|$)[^\r\n]*\r?\n')
    result={}
    for m in pat.finditer(text):
        end=re.search(r'(?m)^\*',text[m.end():]);assert end
        stop=m.end()+end.start()
        raw=text[m.end():stop]
        v=[]
        for line in raw.splitlines():
            if not line.strip() or line.lstrip().startswith('**'):continue
            v.extend(float(x) for x in line.split(',') if x.strip())
        arr=np.asarray(v,float).reshape(-1,2)
        assert np.all(np.diff(arr[:,0])>0) and np.isfinite(arr).all()
        result[m[1].upper()]=(m.end(),stop,arr)
    assert set(result)=={'EQ_X_EAST_SI','EQ_Z_MINUS_NORTH_SI'}
    return result
def load_wave(m,name):
    f=eq/(m['id']+'_'+m['station']+'.zip')
    with zipfile.ZipFile(f) as z:
        member=[x for x in z.namelist() if Path(x).name==name];assert len(member)==1
        raw=z.read(member[0]);assert hashlib.sha256(raw).hexdigest()==m['files'][name]
    return np.loadtxt(io.BytesIO(raw),delimiter=',',skiprows=1)
def verify_rotated(m,raw):
    angles=np.array([angle(x) for x in m['dirs']])
    R=np.array([np.sin(angles),-np.cos(angles)])
    assert np.allclose(R@R.T,np.eye(2),atol=1e-8)
    return raw[:,0],raw[:,1:]@R.T
rows=[]
for c in cases:
    eqid=allowed[c]['earthquake']; m=byid[eqid]
    prior=load_wave(m,'scaled_reference_SI.csv')
    t,v=verify_rotated(m,prior)
    shift=float(allowed[c]['earthquake_onset_s'] or 0)
    os.chdir(package); sys.argv=[str(runner),'prepare',c]
    try:
        runpy.run_path(str(runner),run_name='__main__')
    except SystemExit as e:
        if e.code not in (None,0):raise
    finally:os.chdir(root)
    candidates=list(package.rglob('R57_'+c+'.inp'));assert len(candidates)==1,candidates
    inp=candidates[0];s=inp.read_text(encoding='utf8')
    amps=amplitude_blocks(s)
    maxerr=0
    for j,name in enumerate(('EQ_X_EAST_SI','EQ_Z_MINUS_NORTH_SI')):
        _,_,arr=amps[name]
        assert arr[0,0]<=shift and arr[-1,0]>=t[-1]+shift-1e-6,(c,name,arr[[0,-1],0],t[-1])
        calc=np.interp(t+shift,arr[:,0],arr[:,1])
        err=float(np.max(abs(calc-v[:,j]))/max(np.max(abs(v[:,j])),1e-9))
        maxerr=max(maxerr,err)
        assert err<1e-5,(c,name,'original waveform orientation or scale mismatch',err)
    for scenario in scens:
        rec=fit['results'][scenario];assert rec['research_gate']
        cand=next(refit.rglob(scenario+'/'+eqid+'_candidate_SI.csv'))
        assert sha(cand)==rec['candidate_files'][eqid]['sha256']
        ct,cv=verify_rotated(m,np.loadtxt(cand,delimiter=',',skiprows=1))
        assert np.allclose(ct,t,atol=1e-8,rtol=0)
        new_scale=rec['scales'][eqid];ratio=new_scale/m['scale']
        assert np.max(abs(v*ratio-cv))<1e-6*max(1,np.max(abs(cv)))
        changed=s
        for _,(start,stop,arr) in sorted(amps.items(),key=lambda x:x[1][0],reverse=True):
            data=''.join(f'{tt:.12g}, {aa*ratio:.16e}\n' for tt,aa in arr)
            changed=changed[:start]+data+changed[stop:]
        new=amplitude_blocks(changed)
        for j,name in enumerate(('EQ_X_EAST_SI','EQ_Z_MINUS_NORTH_SI')):
            arr=new[name][2];old=amps[name][2]
            assert np.allclose(arr[:,0],old[:,0],atol=1e-9,rtol=0)
            assert np.allclose(arr[:,1],old[:,1]*ratio,rtol=1e-12,atol=1e-11)
            check=np.interp(t+shift,arr[:,0],arr[:,1]);assert np.max(abs(check-cv[:,j]))<1e-5*max(1,np.max(abs(cv[:,j])))
        # Verify exact remaining text outside only the two seismic data blocks.
        def other(x,blocks):
            for _,(start,stop,arr) in sorted(blocks.items(),key=lambda z:z[1][0],reverse=True):x=x[:start]+'<SEISMIC_DATA>\n'+x[stop:]
            return x
        assert other(s,amps)==other(changed,new)
        d=out/scenario;d.mkdir(exist_ok=True)
        f=d/f'R57_{scenario}_{c}.inp';f.write_text(changed,encoding='utf8')
        item={'scenario':scenario,'case':c,'earthquake':eqid,'original_inp_sha256':sha(inp),'new_inp_sha256':sha(f),'bytes':f.stat().st_size,'original_scale':m['scale'],'candidate_raw_scale':new_scale,'ratio_from_original_deck':ratio,'onset_s':shift,'original_orientation_relative_error':maxerr,'status':'STATIC_CANDIDATE_NO_DATACHECK','scope':'parameterized research spectrum; original model preserved'}
        rows.append(item);print('CANDIDATE',json.dumps(item),flush=True)
(out/'receipt.json').write_text(json.dumps({'solver_invoked':False,'records':rows},indent=2))
# Raw unpacked archive/work files are not uploaded.
