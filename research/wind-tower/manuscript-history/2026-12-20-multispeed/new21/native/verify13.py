"""Check the GitHub receipt, numbered files, whole ZIP and decompressed payloads.
python verify13.py H120/dynamic.json D:/path/to/parts D:/path/to/new.zip
The first argument alone verifies the receipt structure (no data downloads).
"""
import json,hashlib,sys,zipfile
from pathlib import Path as P
def validate(f,folder=None,out=None):
    rec=json.loads(P(f).read_bytes())
    parts=rec['parts']
    assert parts and sum(p['size'] for p in parts)==rec['bytes']
    assert len({p['id'] for p in parts})==len(parts)
    for i,p in enumerate(parts,1):
        assert p['verified_server_digest'] and p['digest'].startswith('sha256:') and len(p['digest'])==71
        name=rec['name']
        if name=='R52_H120_dynamic_20261221.zip' and i in (16,20):name=name.replace('.zip','_verified.zip')
        assert p['name']==name+'.%03d'%i and P(p['name']).name==p['name']
    print(rec['name'],len(parts),rec['bytes'],'receipt consistent')
    if folder is None:return
    h=hashlib.sha256()
    with P(out).open('xb')as z:
        for p in parts:
            b=(P(folder)/p['name']).read_bytes()
            assert len(b)==p['size'] and 'sha256:'+hashlib.sha256(b).hexdigest()==p['digest'],p['name']
            h.update(b)
            z.write(b)
    assert h.hexdigest()==rec['sha256']
    with zipfile.ZipFile(out)as z:
        assert sorted(z.namelist())==sorted(rec['contents_sha256'])
        for name,sig in rec['contents_sha256'].items():
            with z.open(name)as f:assert hashlib.file_digest(f,'sha256').hexdigest()==sig,name
    print('Archive verified',out)
if __name__=='__main__':
    if not __debug__ or len(sys.argv)not in (2,4):raise SystemExit(__doc__)
    validate(*sys.argv[1:])
