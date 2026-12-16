from pathlib import Path
import shutil,zipfile,hashlib,sys,json
case=sys.argv[1];tag={'spin':'s','gravity':'g'}[case];base=Path('stage_'+case); folder=base/case;folder.mkdir(parents=True,exist_ok=True)
def cp(name,dest):shutil.copyfile(name,dest)
if case=='spin':
    for name in ['repair.py','detail.py','render.py','inspect_shaft.py','README.md','receipt.json','source-commit.txt','branch_evidence.py','stage.py','environment.json']:
        cp(name,base/name)
for name in ['native.inp','audit.json','detail.json','inspection.log','viewer.log',tag+'1run_start.png',tag+'1run_end.png',tag+'1run.sta',tag+'1run.log']:
    cp(Path(case,name),folder/name)
with zipfile.ZipFile(folder/'solver-and-histories.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(Path(case).iterdir()):
        if p.suffix.lower() in {'.dat','.msg','.sta','.log','.csv'}: z.write(p,p.name)
with zipfile.ZipFile(folder/'solver-and-histories.zip') as z: assert z.testzip() is None
files=[p for p in base.rglob('*') if p.is_file() and p.name!='sha256.json'];(folder/'sha256.json').write_text(json.dumps({p.relative_to(base).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files},indent=2))
