from audit import *
import zipfile,io,subprocess as sp
for p in P().glob('A52i9_J*.json'):
 i,name,n,h=json.load(p.open());v=sp.check_output(['gh','api','repos/g2066203208-beep/voxel-frontier/releases/assets/'+str(i),'-H','Accept: application/octet-stream']);assert len(v)==n and hashlib.sha256(v).hexdigest()==h
 with zipfile.ZipFile(io.BytesIO(v)) as z:
  assert z.testzip() is None
  for l in z.read('SHA256.txt').decode().splitlines():
   digest,f=l.split('  ',1);assert sha(f)==digest==hashlib.sha256(z.read(f)).hexdigest()
 print(i,n,h,'PASS')
