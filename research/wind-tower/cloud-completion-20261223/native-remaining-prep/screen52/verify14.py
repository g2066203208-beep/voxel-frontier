from pathlib import Path
import hashlib,csv,json,zipfile
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
records=[]
for row in csv.DictReader(open('../I7R6/verified.csv',encoding='utf-8-sig')):
 k=row['record'];m=row['model'];case=k+'_'+m
 if k=='TCU068':
  d=Path('.') if m=='A100' else Path('../IR120_TCU068')
  stem=m+'_I7R'
 else:
  d=Path('../I7R6')/case; stem='run'
 special=case=='TCU068_A100'
 a=d/('A100_TCU068_v2.zip' if special else stem+'_audit.zip')
 h=sha(a)
 assert not (d/(stem+'.odb')).exists()
 assert h==('413641e0cd7ecf13fefaef158b507f500fd3a0263f723eb140a63b3a6b81d45b' if special else json.loads((d/'receipt3.json').read_bytes())['archive_sha256'])
 with zipfile.ZipFile(a) as z:
  assert z.testzip() is None
  for n,t in json.loads(z.read('manifest_v2.json' if special else 'manifest.json')).items():
   assert hashlib.sha256(z.read(n)).hexdigest()==t
  if not special:
   assert json.loads(z.read('audit_v1/verified.json'))['sha256']==row['odb_sha256'].lower()
   assert hashlib.sha256(z.read(stem+'.inp')).hexdigest()==row['deck_sha256'].lower()
  assert len([n for n in z.namelist() if n.startswith('audit_v2/mode') and n.endswith('.png')])==8
 records.append([case,row['odb_sha256'],str(a.resolve().relative_to(Path.cwd().parent)).replace(chr(92),'/'),a.stat().st_size,h,'verified_local_only'])
 print(case,h[:9],flush=True)
assert len(records)==14
with open('archive_index14.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['case','source_sha256','relative_to_WT52','bytes','archive_sha256','status']);w.writerows(records)
print('bytes',sum(a[3] for a in records))


