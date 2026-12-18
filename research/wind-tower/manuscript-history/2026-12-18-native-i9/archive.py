from audit import *
import zipfile,subprocess as sp
repo='g2066203208-beep/voxel-frontier';api='repos/'+repo+'/releases/484239687';tag='windtower-advisor-native-20261216'
for k in sys.argv[1:]:
 d=P(k);p=P('A52i9_'+k+'_20261218.zip');ff=[f for f in d.iterdir() if f.suffix in ('.inp','.log','.sta','.dat','.msg','.odb','.json') and f.name!='check.odb'];assert 'COMPLETED SUCCESSFULLY' in (d/'run.sta').read_text()
 if not p.exists():
  with zipfile.ZipFile(p.with_suffix('.tmp'),'w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
   for f in ff:z.write(f,f.as_posix())
   z.writestr('SHA256.txt',''.join(sha(f)+'  '+f.as_posix()+'\n' for f in ff))
  p.with_suffix('.tmp').rename(p)
 assert zipfile.ZipFile(p).testzip() is None
 def current():
  data=json.loads(sp.check_output(['gh','api',api]));assert data['draft'] and data['tag_name']==tag
  return next((x for x in data['assets'] if x['name']==p.name),None)
 h=sha(p);print(p,h,p.stat().st_size,flush=True);asset=current()
 if not asset:
  sp.run(['gh','release','upload',tag,str(p),'-R',repo],timeout=1200);asset=current()
 assert asset and asset['state']=='uploaded' and asset['size']==p.stat().st_size and asset.get('digest') in (None,'sha256:'+h)
 data=[asset['id'],p.name,asset['size'],h];print(data,flush=True);p.with_suffix('.json').write_text(json.dumps(data))
