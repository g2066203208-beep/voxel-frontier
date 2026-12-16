"""Prepare representative R57 decks from locked archive; never invoke Abaqus."""
from pathlib import Path
import csv, hashlib, json, os, re, runpy, shutil, subprocess, sys, zipfile, traceback
root=Path.cwd()
src=root/'research/wind-tower/formal-run/R57-v1'
out=root/'paired-preparation'
out.mkdir(exist_ok=False)
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
verification=json.loads((src/'verification.json').read_text())
archive=src/'R57_Formal_Wind_Seismic_V1.zip'
assert sha(archive)==verification['zip_sha256'],'archive hash mismatch'
unpack=out/'package'
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None,'archive CRC failure'
    for e in z.infolist():
        assert not Path(e.filename).is_absolute() and '..' not in Path(e.filename).parts,e.filename
    z.extractall(unpack)
runs=list(unpack.rglob('run.py'))
assert len(runs)==1,runs
runner=runs[0]; package=runner.parent
shutil.copy2(runner,out/'original-run.py')
with (src/'cases.csv').open(encoding='utf-8-sig',newline='') as f:
    cases=list(csv.DictReader(f))
assert len(cases)==25 and len({r['case'] for r in cases})==25
selected=['NTM_FULL','1ETM_FULL','EQ04','NTM_EQ04','1ETM_EQ04']
rows=[]
def forbidden(*args,**kwargs):
    raise RuntimeError('NO_SOLVER policy: external process invocation blocked')
subprocess.Popen=forbidden
subprocess.run=forbidden
subprocess.call=forbidden
subprocess.check_call=forbidden
subprocess.check_output=forbidden
os.system=forbidden
# Run the existing documented prepare subcommand in isolation.
for case in selected:
    before={p.resolve():sha(p) for p in package.rglob('*.inp')}
    os.chdir(package)
    sys.argv=[str(runner),'prepare',case]
    err=None
    try:
        runpy.run_path(str(runner),run_name='__main__')
    except SystemExit as e:
        if e.code not in (0,None):err=repr(e)
    except Exception:
        err=traceback.format_exc()
    finally:
        os.chdir(root)
    candidates=[p for p in package.rglob('*.inp') if case.lower() in p.name.lower() and (p.resolve() not in before or sha(p)!=before[p.resolve()])]
    record={'case':case,'status':'PREPARE_ERROR' if err else 'PREPARE_RETURNED','error':err,'decks':[]}
    for p in candidates:
        s=p.read_text(encoding='utf-8',errors='replace')
        counts={}
        for line in s.splitlines():
            if line.startswith('*') and not line.startswith('**'):
                key=line.split(',')[0].strip().upper()
                counts[key]=counts.get(key,0)+1
        steps=re.findall(r'(?im)^\*STEP\b[^\r\n]*',s)
        names=re.findall(r'(?im)^\*INCLUDE\b[^\r\n]*',s)
        target=out/'decks'/case/p.name
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
        expected=next((x['input_sha256'] for x in verification['data_checks'] if x['job']=='R57_'+case),None)
        record['decks'].append({'file':str(target.relative_to(out)),'sha256':sha(p),'historical_datacheck_hash':expected,'exact_historical_datacheck_match':sha(p)==expected,'keywords':counts,'steps':steps,'includes':names,'bytes':p.stat().st_size})
    if not err and len(record['decks'])==1:record['status']='DECK_PREPARED_STATIC_ONLY'
    rows.append(record)
(out/'receipt.json').write_text(json.dumps({'archive_sha256':sha(archive),'historical_cases':cases,'selected_cases':rows,'solver_invoked':False,'scope':'baseline paired candidate only; no new wind/seismic loading, no Abaqus Data Check or solution in this run'},indent=2))
print(json.dumps(rows,indent=2))
if any(r['status']!='DECK_PREPARED_STATIC_ONLY' for r in rows):
    sys.exit(1)

# Independently compare actual numeric time series and load references on common interval.
import numpy as np
def parse(case):
    file=next((out/'decks'/case).glob('*.inp'))
    amps={}; refs=[]; name=None; vals=[]; header=None; dynamic=False; current_step=''
    def flush():
        if name is not None:
            a=np.asarray(vals,float).reshape(-1,2)
            assert len(a)>0 and np.isfinite(a).all() and np.all(np.diff(a[:,0])>0),name
            assert name not in amps,name
            amps[name]=(header,a)
    key=''
    for raw in file.open(encoding='utf8',errors='strict'):
        line=raw.strip()
        if not line or line.startswith('**'):continue
        if line.startswith('*'):
            flush();name=None;vals=[];header=None
            key=line.split(',')[0].upper()
            if key=='*STEP':
                current_step=line
                dynamic=bool(re.search(r'name\s*=\s*DYN_',line,re.I))
            if key=='*END STEP':dynamic=False
            if case=='EQ04' and key in ('*STEP','*BOUNDARY','*AMPLITUDE','*BASE MOTION','*DYNAMIC','*DLOAD'): print('EQ04_KEY',dynamic,line,flush=True)
            if key=='*AMPLITUDE':
                m=re.search(r'(?i)\bname\s*=\s*([^,]+)',line);assert m,line
                name=m[1].strip().upper();header=line
            elif dynamic and key in ('*CLOAD','*BOUNDARY','*BASE MOTION','*DLOAD'):
                m=re.search(r'(?i)\bamplitude\s*=\s*([^,]+)',line)
                if m:refs.append({'keyword':key,'amplitude':m[1].strip().upper(),'header':line,'data':[]})
        elif name is not None:
            vals.extend(float(q) for q in line.split(',') if q.strip())
        elif dynamic and key in ('*CLOAD','*BOUNDARY','*BASE MOTION','*DLOAD') and refs:
            # Only attach data to an explicitly amplitude-bearing keyword.
            if refs[-1]['keyword']==key:refs[-1]['data'].append(line)
    flush()
    return amps,refs
def compare(source,target,shift,keyword):
    sa,sr=source;ta,tr=target
    result=[]
    for ref in sr:
        if ref['keyword']!=keyword:continue
        name=ref['amplitude']
        match=[r for r in tr if r['keyword']==keyword and r['amplitude']==name and r['data']==ref['data']]
        if len(match)!=1 or name not in sa or name not in ta:
            result.append({'name':name,'status':'HOLD_REFERENCE_MISMATCH'});continue
        sh,a=sa[name];th,b=ta[name]
        # Compare all native knots of both arrays over their common interval.
        bt=b[:,0]-shift
        lo=max(float(a[0,0]),float(bt[0]));hi=min(float(a[-1,0]),float(bt[-1]))
        if hi<=lo:
            result.append({'name':name,'status':'HOLD_NO_OVERLAP'});continue
        grid=np.unique(np.concatenate([a[(a[:,0]>=lo)&(a[:,0]<=hi),0],bt[(bt>=lo)&(bt<=hi)],[lo,hi]]))
        x=np.interp(grid,a[:,0],a[:,1]);y=np.interp(grid,bt,b[:,1])
        err=float(np.max(np.abs(x-y)));scale=float(max(np.max(np.abs(x)),np.max(np.abs(y)),1e-12))
        result.append({'name':name,'time_shift_s':shift,'start_s':lo,'end_s':hi,'knots':len(grid),'max_abs_diff':err,'relative_peak_error':err/scale,'status':'PASS_COMMON_INTERVAL' if err/scale<=1e-8 else 'HOLD_VALUE_MISMATCH'})
    return result
parsed={c:parse(c) for c in selected}
pairs={}
for wind in ['NTM','1ETM']:
    wr=compare(parsed[wind+'_FULL'],parsed[wind+'_EQ04'],0,'*CLOAD')
    er=compare(parsed['EQ04'],parsed[wind+'_EQ04'],30,'*DLOAD')
    pairs[wind]={'wind':wr,'earthquake':er,'wind_count':len(wr),'earthquake_count':len(er),'status':'PASS_COMMON_INTERVAL' if len(wr)==150 and len(er)==2 and all(x['status']=='PASS_COMMON_INTERVAL' for x in wr+er) else 'HOLD_PAIRING'}
(out/'pairing.json').write_text(json.dumps(pairs,indent=2))
print('PAIRING',[(k,x['wind_count'],x['earthquake_count'],x['status']) for k,x in pairs.items()]); print('SEISMIC_DLOAD_REFS', [r for r in parsed['EQ04'][1] if r['keyword']=='*DLOAD']); print('EARTHQUAKE_PAIRS',[(k,v['earthquake']) for k,v in pairs.items()])
if any(x['status']!='PASS_COMMON_INTERVAL' for x in pairs.values()):sys.exit(2)
