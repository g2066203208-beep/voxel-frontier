import sys,zipfile,hashlib,subprocess as sp,json,time,concurrent.futures as cf
from pathlib import Path
repo='g2066203208-beep/voxel-frontier'; api='repos/'+repo+'/releases/';tag='windtower-advisor-native-20261216';key=sys.argv[1];p=Path('IR52_'+key+'_20261217.zip');prefix=Path('native');sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
if not p.exists():
 ds=list(prefix.glob('B*')) if key=='CDP_CHECK' else list(prefix.glob('S*')) if key=='STATIC' else [prefix/key];files=[f for d in ds for f in d.iterdir() if f.suffix in ['.odb','.inp','.json','.dat','.sta','.msg','.log'] and f.name!='check.odb'];assert len(files)>3
 for d in ds:
  if key!='CDP_CHECK':assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (d/'run.sta').read_text(errors='ignore')
 with zipfile.ZipFile(p.with_suffix('.tmp'),'w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
  for f in files:z.write(f,f.as_posix())
  z.writestr('SHA256.txt',''.join(sha(f)+'  '+f.as_posix()+'\n' for f in files))
 p.with_suffix('.tmp').rename(p)
assert zipfile.ZipFile(p).testzip() is None
n=p.stat().st_size;digest=sha(p);print(p,n,digest,flush=True)
def asset():
 return next((x for x in json.loads(sp.check_output(['gh','api',api+'484239687/assets?per_page=100'])) if x['name']==p.name),None)
a=asset()
if not a:
 sp.run(['gh','release','upload',tag,str(p),'-R',repo],timeout=900);a=asset()
assert a and a['size']==n and a['state']=='uploaded',a and a['state'];ident=a['id'];print('uploaded',ident,flush=True)
