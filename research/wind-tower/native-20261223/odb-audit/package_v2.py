from pathlib import Path
import zipfile,json,hashlib,os
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
v=Path('A100_I7R_audit.zip')
if sha(v)!='340dac9d64033a0936171bab34e046ab1518db5966f1917e20d0d889d572e3d2':raise ValueError('Wrong baseline')
o=Path('audit_v2')
files=[v]+[Path(n) for n in ['RUN_A100_V2.cmd','modes_v2.py','process_v2.py','package_v2.py','modes_v2.log','process_v2.log']]+[x for x in o.iterdir() if x.is_file()]
out=Path('A100_TCU068_v2.zip')
tmp=out.with_suffix('.partial')
with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
 for f in files:z.write(f,f.as_posix(),compress_type=zipfile.ZIP_STORED if f==v else zipfile.ZIP_DEFLATED)
 z.writestr('manifest_v2.json',json.dumps({f.as_posix():sha(f) for f in files},indent=2))
with zipfile.ZipFile(tmp) as z:
 if z.testzip() is not None:raise ValueError('CRC')
 for k,h in json.loads(z.read('manifest_v2.json')).items():
  if hashlib.sha256(z.read(k)).hexdigest()!=h:raise ValueError(k)
os.replace(tmp,out)
print(len(files),out.stat().st_size,sha(out))

