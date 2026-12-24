from pathlib import Path
import hashlib,csv,json,shutil,re
p=Path('static/inputs');o=Path('static/strain');o.mkdir(exist_ok=True)
manifest={}
for n in ('RUN_STATIC.ps1','extract_static.py'):
 shutil.copy(p/n,o/n)
for r in list(csv.DictReader(open('queue98.csv')))[:2]:
 n=r['model']+'_EWM_STATIC.inp';raw=(p/n).read_bytes()
 assert hashlib.sha256(raw).hexdigest()==r['expected_deck_sha256']
 s=raw.decode('latin1');nl='\r\n' if b'\r\n' in raw else '\n'
 sets=re.findall(r'(?im)^\*Instance, name=([CS]SEG_\d+-1),',s);assert len(sets)==35
 extra=''.join('*Element Output, elset='+k+'.SET_ALL'+nl+'E'+nl for k in sets)
 marker='*Element Output, position=INTEGRATION POINTS'+nl+'S'+nl+'*End Step'+nl
 assert s.count(marker)>=4
 b=(s[:s.index('*Step, name=S70_M_CONTROL')]+s[s.index('*Step, name=S70_M_CONTROL'):].replace(marker,extra+marker)).encode('latin1');assert b.count(extra.encode())==4 and b.replace(extra.encode(),b'')==raw
 (o/n).write_bytes(b);manifest[n]=dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),original=r['expected_deck_sha256'])
(o/'file_manifest.json').write_text(json.dumps(manifest,indent=2))


