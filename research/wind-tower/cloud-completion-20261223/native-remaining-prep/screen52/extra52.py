import json,csv,zipfile,hashlib,sys,numpy as np
from pathlib import Path
root=Path('D:/WT52/I7R6')
case=sys.argv[1]
assert case in ['EQ01_IR120','EQ07_A100','EQ07_IR120']
d=root/case
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
r=json.loads((d/'receipt3.json').read_bytes())
row=next(x for x in csv.DictReader(open(root/'verified.csv')) if x['record']+'_'+x['model']==case)
n=int(row['frames'])
assert r['verified'] and r['source_sha256'].lower()==row['odb_sha256'].lower() and sha(d/'run_audit.zip')==r['archive_sha256']
assert (d/'supplemental52.log').read_text().strip().endswith('verified '+str(n))
z=np.load(d/'screen52.npz');assert z['rotation_rad'].shape==(n,36,3) and np.isfinite(z['rotation_rad']).all()
assert sum(1 for _ in open(d/'zones52.csv'))==6*n+1
with zipfile.ZipFile(d/'run_audit.zip') as a:
 assert a.testzip() is None
 for k,v in json.loads(a.read('manifest.json')).items():assert hashlib.sha256(a.read(k)).hexdigest()==v
files=[p for sub in ['audit_v1','audit_v2'] for p in (d/sub).iterdir() if p.is_file()]
files+=[d/k for k in ['screen52.npz','zones52.csv','supplemental52.log','receipt3.json','run.inp','run.sta','preflight.json','odb.sha256','audit.log','audit_fig.log','modes3.log']]
out=[]
for part in [0,1]:
 dest=root/(case+'_extra'+str(part)+'.zip')
 with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=2) as a:
  for p in files:
   if (p.name=='plate_delta_Pa.npz')==bool(part):a.write(p,p.relative_to(d))
 with zipfile.ZipFile(dest) as a:
  assert a.testzip() is None
  for k in a.namelist():assert hashlib.sha256(a.read(k)).hexdigest()==sha(d/k)
 out.append([dest.name,dest.stat().st_size,sha(dest)])
print(json.dumps(out))

