"""WT52 109.2 m archive. Python 3.8+, standard library, no Abaqus.
python -B restore_1092.py --parts FOLDER
python -B restore_1092.py --parts FOLDER --restore NEW_DIRECTORY
--parts must contain all 11 private ZIPs. Default is a complete streaming verification only.
"""
import argparse,contextlib,hashlib,json,zipfile
from pathlib import Path,PurePosixPath
CORE='WT52_1092_00_core.zip'
def require(ok,msg):
    if not ok:raise ValueError(msg)
def file_sha(p):
    h=hashlib.sha256()
    with p.open('rb')as f:
        for x in iter(lambda:f.read(1048576),b''):h.update(x)
    return h.hexdigest()
def safe(root,name):
    n=PurePosixPath(name)
    require(not n.is_absolute() and '..'not in n.parts and ':'not in name and '\\'not in name and len(n.parts)>0,'Unsafe path')
    p=root.joinpath(*n.parts).resolve()
    require(root in p.parents,'Path outside destination')
    return p
def replay(parts,dest=None):
    folder=Path(parts).resolve()
    target=None if dest is None else Path(dest).resolve()
    if target is not None:require(not target.exists(),'Choose a new directory. No existing content is overwritten.')
    core=folder/CORE
    core_index=folder/'DRIVE_SHA256.json'
    if core_index.exists():
        ids=json.loads(core_index.read_text(encoding='utf-8-sig'))
        require(ids[CORE]['sha256']==file_sha(core),'Core ZIP SHA-256 mismatch')
    counts={'original_files':0,'metadata_files':0,'restored_bytes':0,'original_bytes':0,'parts':0}
    with zipfile.ZipFile(core)as z:
        manifest=json.loads(z.read('RESTORE_MANIFEST.json'))
        allfiles=manifest['files'];partsmap=manifest['parts']
        require(len(partsmap)==10 and len({f['path']for f in allfiles})==len(allfiles),'Unexpected file list')
        require(set(z.namelist())=={f['path']for f in allfiles if not f['parts']}|{'RESTORE_MANIFEST.json'},'Unexpected core members')
        for name,q in partsmap.items():
            p=safe(folder,name);require(file_sha(p)==q['sha256']and p.stat().st_size==q['bytes'],'Damaged volume '+name)
            counts['parts']+=1
        for f in allfiles:
            name=f['path'];h=hashlib.sha256();count=0
            if target is not None:
                p=safe(target,name);p.parent.mkdir(exist_ok=True,parents=True)
            with (p.open('xb')if target is not None else contextlib.nullcontext(None))as sink:
                for volume in (f['parts'] or [None]):
                    with (zipfile.ZipFile(safe(folder,volume)) if volume else contextlib.nullcontext(z))as source:
                        if volume:
                            require(set(source.namelist())=={'payload.bin','part.json','restore_1092.py'},'Unexpected volume members')
                            record=json.loads(source.read('part.json'))
                            require(record['path']==name and record['source_sha256']==f['sha256']and record['offset']==count,'Bad part map')
                            require(hashlib.sha256(source.read('restore_1092.py')).hexdigest()==manifest['restore_sha256'],'Restore script mismatch')
                        piece=hashlib.sha256();size=0
                        with source.open('payload.bin' if volume else name)as fi:
                            for x in iter(lambda:fi.read(1048576),b''):
                                h.update(x);piece.update(x);count+=len(x);size+=len(x)
                                if sink is not None:sink.write(x)
                        if volume:require(piece.hexdigest()==record['sha256']and size==record['length'],'Part hash mismatch')
            require(h.hexdigest()==f['sha256']and count==f['bytes'],'Restored SHA/length differs '+name)
            if target is not None:require(file_sha(p)==f['sha256'],'Disk verification failed '+name)
            counts['original_files'if f['original']else'metadata_files']+=1
            counts['restored_bytes']+=count
            if f['original']:counts['original_bytes']+=count
    return dict(**counts,core_sha256=file_sha(core),result='PASS',mode='restore_and_verify'if target is not None else 'stream_verify')
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--parts',type=Path,default=Path.cwd())
    parser.add_argument('--restore',type=Path)
    args=parser.parse_args()
    if args.restore is not None:replay(args.parts)
    print(json.dumps(replay(args.parts,args.restore),indent=2))