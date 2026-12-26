"""Build private archives after native checks. No deletion."""
from pathlib import Path as P
import json,hashlib,zipfile
from wind_read import fsha
assert __debug__ and not P('run.lck').exists()
key=P.cwd().name
r=json.load(open('pilot_results.json'))
assert key==r['case'] and r['odb_retained'] and P('run.odb').is_file()
files=['job.json','verify_start.py','pilot_start.json','pilot_results.json','pilot.log','plate_sampling.csv','datacheck_receipt.json','datacheck_console.log','solve_console.log','extract_console.log','run.sta','run.msg','run.dat','run_dc.dat','run_dc.msg','wind_read.py','run_pilot.ps1','RUN_DC_ONLY.ps1','audit_eq.py','pack_eq.py','joint_read.py','joint_check.py','joint_read.log','joint_check.log','joint_v1/receipt.json','base_motion.csv','run.inp']
files.extend(sorted(p.as_posix() for d in ['geometry','verified'] for p in P(d).glob('*') if p.is_file()))
sums={n:fsha(n) for n in files}
out=P(key+'_pilot.zip')
if not out.exists():
    with zipfile.ZipFile(out,'x',8,compresslevel=4) as z:
        for f in files: z.write(f,f)
        z.writestr('manifest.json',json.dumps(sums,indent=2))
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None
    assert json.loads(z.read('manifest.json'))==sums
    assert all(hashlib.sha256(z.read(f)).hexdigest()==h for f,h in sums.items())
joint=P(key+'_joint.zip')
assert r['joint_file_sha256']==fsha(joint)
def package(src):
    parts=[]
    total=hashlib.sha256()
    if src.stat().st_size<=24000000:
        parts=[dict(name=src.name,sha256=fsha(src),bytes=src.stat().st_size)]
    else:
        with src.open('rb') as f:
            for i,chunk in enumerate(iter(lambda:f.read(24000000),b''),1):
                p=P(src.name+'.%03d'%i)
                if p.exists():assert p.read_bytes()==chunk
                else:p.open('xb').write(chunk)
                total.update(p.read_bytes())
                parts.append(dict(name=p.name,sha256=fsha(p),bytes=len(chunk)))
        assert total.hexdigest()==fsha(src)
    return dict(name=src.name,sha256=fsha(src),bytes=src.stat().st_size,parts=parts)
receipts=[package(out),package(joint)]
P('local_archives.json').write_text(json.dumps(receipts,indent=2)+'\n')
print(json.dumps(receipts))

