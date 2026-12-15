"""Prepare representative R57 decks from locked archive; never invoke Abaqus."""
from pathlib import Path
import csv, hashlib, json, os, re, runpy, shutil, subprocess, sys, zipfile, traceback
root=Path.cwd()
src=root/'research/wind-tower/formal-run/R57-v1'
out=root/'abaqus-preparation'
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
selected=['NTM_PILOT','EQ04','1ETM_EQ04']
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
(out/'receipt.json').write_text(json.dumps({'archive_sha256':sha(archive),'historical_cases':cases,'selected_cases':rows,'solver_invoked':False,'scope':'existing baseline only; no new wind/seismic loading, no Abaqus Data Check or solution in this run'},indent=2))
print(json.dumps(rows,indent=2))
if any(r['status']!='DECK_PREPARED_STATIC_ONLY' for r in rows):
    sys.exit(1)
