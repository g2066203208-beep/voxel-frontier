"""Build a portable evidence package for completed wind calculations without redistributing any binaries.
Use with clean output folder in the dataset directory. No remote upload.
"""
from pathlib import Path
import json,sys,hashlib,zipfile
root=Path(sys.argv[1]).resolve()
report=Path(__file__).resolve().parent
def sha(path):
    with path.open('rb') as fh:return hashlib.file_digest(fh,'sha256').hexdigest()
def archive(key):
    dst=root/'packages';dst.mkdir(exist_ok=True)
    src=root/key
    x=json.loads((src/'transfer.json').read_bytes())
    z=dst/(key+'-wind21.zip')
    fst=root/(key+'.npz')
    assert sha(fst)==x['loads_sha256']
    assert sha(src/'case.bts')==x['bts_sha256']
    assert sha(src/'case/DTU_10MW_RWT.outb')==x['outb_sha256']
    assert sha(src/'paired_endpoint_loads.npz')==x['endpoint_sha256']
    files=[src/n for n in ['case.inp','case.bts','case.sum','case.hh','input.json','case/DTU_10MW_RWT.outb',
        'fast.json','wind.json','TurbSim.log','openfast.log','rotor.csv','tower.json','transfer.json',
        'paired_endpoint_loads.npz','columns.csv']]+[fst]
    checks={f.relative_to(root).as_posix():sha(f) for f in files}
    tag=json.dumps(checks,indent=2)
    if not z.exists():
        tmp=z.with_suffix('.part')
        with zipfile.ZipFile(tmp,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as pack:
            for name in checks:pack.write(root/name,name)
            pack.writestr('sha256.json',tag)
        tmp.rename(z)
    with zipfile.ZipFile(z) as pack:
        assert pack.read('sha256.json').decode('utf8')==tag
        for name,h in checks.items():
            with pack.open(name) as fh:assert hashlib.file_digest(fh,'sha256').hexdigest()==h
    result={'filename':z.name,'bytes':z.stat().st_size,'sha256':sha(z),'files':checks}
    (report/key/'artifact.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print('checked',str(z),z.stat().st_size)
for key in sys.argv[2:]:
    assert key in ('native-full-15-NTM','native-full-24-NTM')
    archive(key)
