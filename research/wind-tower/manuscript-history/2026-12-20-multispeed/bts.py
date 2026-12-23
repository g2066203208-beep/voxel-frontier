"""Reproduce only missing wind fields. The raw .bts is kept unchanged."""
import struct,json,concurrent.futures as cf,shutil
from restore import P,hashlib,csv,subprocess,keys,os
hashfile=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
def run(k):
    wd=P(k);wd.mkdir(exist_ok=True)
    src=P('sources/native')/k
    exe=P('bin/alt_TurbSim_x64.exe').resolve()
    assert hashfile(exe)=='4dc06dd324d45663eef87ee445bc048d09df8e24641ea2624bd8d30e3559648b'
    config=json.loads((src/'audit.json').read_bytes())
    expected=next(r['BTS_sha256'] for r in csv.DictReader(open('sources/tower-drag/statistics.csv')) if r['key']==k)
    dest=wd/'case.inp'
    if not dest.exists():shutil.copyfile(src/'case.inp',dest)
    assert hashfile(dest)==hashfile(src/'case.inp')
    bts=wd/'case.bts'
    if not bts.exists():
        print('TurbSim',k,flush=True)
        with (wd/'TurbSim.log').open('xb') as f:
            subprocess.run([str(exe),'case.inp'],cwd=wd,stdout=f,stderr=subprocess.STDOUT,check=True)
    with bts.open('rb') as f:
        hdr=f.read(70)
        typ,nz,ny,ntwr,nt=struct.unpack_from('<h4i',hdr)
        assert (typ,nz,ny,ntwr,nt)==(8,51,51,16,14000)
        n=struct.unpack_from('<i',hdr,66)[0]
        info=f.read(n);old=config['info'].encode('ascii')
        assert n==len(old) and info.split(b' on ')[0]==old.split(b' on ')[0]
        actual=hashlib.sha256(hdr+info);comp=hashlib.sha256(hdr+old);raw=hashlib.sha256()
        for a in iter(lambda:f.read(1048576),b''):
            actual.update(a);comp.update(a);raw.update(a)
    assert bts.stat().st_size==70+n+(51*51+16)*14000*6
    receipt=dict(key=k,exe_sha256=hashfile(exe),input_sha256=hashfile(dest),original_info=config['info'],
                 current_info=info.decode(),bts_sha256=actual.hexdigest(),payload_sha256=raw.hexdigest(),
                 archived_BTS_sha256=expected,hash_with_archive_description=comp.hexdigest(),
                 byte_match_excluding_creation_info=comp.hexdigest()==expected)
    (wd/'wind.json').write_text(json.dumps(receipt,indent=2))
    print(k,actual.hexdigest(),comp.hexdigest(),expected,flush=True)
    assert 'TurbSim terminated normally' in (wd/'TurbSim.log').read_text(errors='replace') and bts.stat().st_size==219828166
if __name__=='__main__':
    with cf.ThreadPoolExecutor(2) as pool:list(pool.map(run,keys))
