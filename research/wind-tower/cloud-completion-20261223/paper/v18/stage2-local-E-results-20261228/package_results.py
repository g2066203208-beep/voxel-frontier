"""Archive only verified analyses. No ODB transfer. Do not alter run files."""
import json, csv, hashlib, sys, zipfile
from pathlib import Path
root=Path(__file__).resolve().parent
assert root.drive.upper()=='D:' and __debug__
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def read(f):return json.loads(f.read_text(encoding='utf-8-sig'))
files=[]
for row in read(root/'inputs.json')['jobs']:
    job=row['job']
    assert job in ('ES01_99','ES01_101','EC31_99','EC31_101')
    folder=root/job
    if not (folder/'out/readback.json').exists():continue
    ok=read(folder/'verified_solve.json')
    out=read(folder/'out/readback.json')
    assert not (folder/'run.lck').exists()
    assert ok['case']==job==out['job'] and ok['input_sha256']==row['sha256']==out['run_inp_sha256']
    assert ok['odb_sha256'].lower()==out['source_sha256'].lower()
    assert ok['errors']==ok['warnings_during_analysis']==out['stress_overlap_max_abs_diff_Pa']==0
    for n in ['local.npz','initial.npz','frames.csv','envelope.csv']:
        assert sha(folder/'out'/n)==out[n.split('.')[0]+'_sha256']
    small=['solve.log','run.dat','run.msg','run.sta','verified_solve.json','dc_receipt.json','out/initial.npz','out/readback.json','out/frames.csv','out/envelope.csv']
    small.extend(p.name for p in folder.glob('read.*.log'))
    file=root/(job+'_native.zip')
    if not file.exists():
        with zipfile.ZipFile(file,'x',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
            for f in small:z.write(folder/f,job+'/'+f)
    with zipfile.ZipFile(file,'r') as z:
        assert z.testzip() is None
        for f in small:assert z.read(job+'/'+f)==(folder/f).read_bytes()
    for f,n in [(file,file.name),(folder/'out/local.npz',job+'_local.npz')]:
        files.append(dict(path=str(f.relative_to(root).as_posix()),name=n,bytes=f.stat().st_size,sha256=sha(f)))
print(json.dumps(files))
