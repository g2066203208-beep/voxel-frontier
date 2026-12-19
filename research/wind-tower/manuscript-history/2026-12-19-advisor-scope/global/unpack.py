"""Check and unpack the three authorized native evidence bundles."""
from pathlib import Path
import hashlib,zipfile,json
def unpack():
    entries={}
    for tag,asset in json.loads(Path('assets.json').read_text()).items():
        path=Path('raw')/(tag+'.zip')
        with path.open('rb') as f: assert 'sha256:'+hashlib.file_digest(f,'sha256').hexdigest()==asset['digest']
        with zipfile.ZipFile(path) as z:
            entry={}
            for item in z.read('SHA256.txt').decode().splitlines():
                v,n=item.strip().split('  ',1)
                h=hashlib.sha256()
                t=Path('raw')/tag/Path(n).name
                if t.name in ('run.odb','run.inp','eq.inp','run.sta','source.json'):
                    t.parent.mkdir(exist_ok=True,parents=True)
                    with z.open(n) as src,t.open('wb') as dest:
                        while b:=src.read(1<<20):dest.write(b);h.update(b)
                else:
                    with z.open(n) as src:
                        while b:=src.read(1<<20):h.update(b)
                assert v==h.hexdigest()
                entry[n]=v
            assert 'COMPLETED SUCCESSFULLY' in (Path('raw')/tag/'run.sta').read_text()
            entries[tag]=entry
            print(tag,len(entry),flush=True)
    Path('artifact_manifest.json').write_text(json.dumps(entries,indent=2))
if __name__=='__main__':unpack()
