import zipfile,csv,hashlib,json
from pathlib import Path
from bands52 import build
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(Path('../I8source.zip').read_bytes())=='da85e99c78bdf5df791807ee8ed3052c897e43720d57b382b87d786b6659975f'
z=zipfile.ZipFile('../I8source.zip')
q=list(csv.DictReader(z.read('queue.csv').decode().splitlines()))
assert len(q)==68 and len(set(r['input_sha256'] for r in q))==34
q=sorted([r for r in q if r['case_id'].startswith('I8R_')],key=lambda r:float(r['duration_s']))
assert len(q)==12
for r in q:
 d=Path(r['case_id']+'_'+r['model']);d.mkdir(exist_ok=True);(d/'scratch').mkdir(exist_ok=True)
 b=z.read('priority/'+d.name+'.inp');assert sha(b)==r['deck_sha256'] and sha(z.read(r['input_file']))==r['input_sha256']
 (d/'source.inp').write_bytes(b)
 if not (d/'run.inp').exists():build(d/'source.inp',d/'run.inp')
 r['screen_sha256']=sha((d/'run.inp').read_bytes())
assert q[0]['input_sha256']==q[1]['input_sha256']
with open('jobs.csv','w',newline='') as f:
 w=csv.DictWriter(f,q[0]);w.writeheader();w.writerows(q)

