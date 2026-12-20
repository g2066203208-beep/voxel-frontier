"""Verify and join local binary parts downloaded by authorized repository users. Never overwrite."""
import hashlib, json, zipfile,sys
from pathlib import Path
def verify(path,size,digest):
    if not path.is_file() or path.stat().st_size!=size:raise ValueError(str(path))
    with path.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=digest:raise ValueError(str(path))
def run(manifest,folder):
    info=json.loads(manifest.read_bytes())
    if 'parts' not in info:
        verify(folder/info['name'],info['size'],info['digest'].split(':')[1])
        return
    assert all(Path(p['name']).name==p['name'] for p in info['parts'])
    filename=info['filename']
    assert Path(filename).name==filename
    dest=folder/filename
    if not dest.exists():
        for i,part in enumerate(info['parts'],1):
            if part['name']!=filename+'.%03d'%i:raise ValueError(part['name'])
            verify(folder/part['name'],part['size'],part['digest'].split(':')[1])
        tmp=dest.with_suffix('.rebuilding')
        with tmp.open('xb') as out:
            for item in info['parts']:
                with (folder/item['name']).open('rb') as f:
                    for chunk in iter(lambda:f.read(2**20),b''):out.write(chunk)
        verify(tmp,info['size'],info['sha256'])
        if dest.exists():raise FileExistsError(str(dest))
        tmp.rename(dest)
    verify(dest,info['size'],info['sha256'])
    with zipfile.ZipFile(dest) as z:
        for name,digest in json.loads(z.read('checksums.json')).items():
            with z.open(name) as f:
                if hashlib.file_digest(f,'sha256').hexdigest()!=digest:raise ValueError(name)
    print('Verified',dest)
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
