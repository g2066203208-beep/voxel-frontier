from pathlib import Path
import sys,json,zipfile,hashlib,re
root=Path('D:/WT52/W98')
assert __debug__ and Path.cwd().resolve()==root
key=sys.argv[1]
assert re.fullmatch(r'U[A-Z0-9_]+_(A100|IR120)',key)
p=root/'screen'/key
assert p.resolve()==p and not (p/'run.lck').exists()
def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def digest(b):return hashlib.sha256(b).hexdigest()
s=read(p/'verified/summary.json')
assert s['status']=='EXTRACTED' and s['case_id']+'_'+s['model']==key
assert not s['missing_RF_frames'] and not s['missing_strain_frames']
assert s['source_deck_sha256']==digest((p/'run.inp').read_bytes())
assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (p/'run.sta').read_text(errors='ignore')
a=root/(key+'.zip')
b=a.read_bytes()
h=digest(b)
assert h==read(p/'local_archive.json')['Hash'].lower()
with zipfile.ZipFile(a) as z:
 assert z.testzip() is None
 for f in (p/'verified').iterdir():
  if f.is_file():assert z.read('verified/'+f.name)==f.read_bytes()
parts=[]
for i,j in enumerate(range(0,len(b),24000000),1):
 f=root/(a.name+'.%03d'%i)
 v=b[j:j+24000000]
 if not f.exists():f.write_bytes(v)
 assert f.read_bytes()==v
 parts.append(dict(name=f.name,sha256=digest(v)))
if len(sys.argv)==2:
 print(json.dumps(parts))
else:
 assert sys.argv[2]=='--release'
 r=read(p/'remote_verified.json')
 assert r['key']==key and r['sha256'].lower()==h and len(r['parts'])==len(parts)
 for actual,expected in zip(r['parts'],parts):
  assert actual['id'] and actual['sha256']==expected['sha256'] and actual['name']==expected['name']
 assert len(set(v['id'] for v in r['parts']))==len(parts)
 if not (p/'joint_remote.json').exists():sys.exit('HOLD: joint archive required')
 jr=read(p/'joint_remote.json')
 ja=root/(key+'_joint.zip')
 assert jr['key']==key and jr['id'] and jr['name']==ja.name and jr['sha256'].lower()==digest(ja.read_bytes())
 info=read(p/'joint_v1/receipt.json')
 assert info['deck']==s['source_deck_sha256'] and len(info['checks'])==5
 with zipfile.ZipFile(ja) as z:
  assert z.testzip() is None and z.read('receipt.json')==(p/'joint_v1/receipt.json').read_bytes()
  for name in ['profiles.csv','joint.npz','tendons.csv']:
   assert digest(z.read(name))==info['files'][name]
 for n in ('run.sim','run.odb'):
  f=p/n
  assert f.resolve()==f and not (p/'run.lck').exists()
  if f.exists():f.unlink()
 print('released',key,h)


