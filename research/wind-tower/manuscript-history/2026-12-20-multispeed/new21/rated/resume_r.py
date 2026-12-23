"""Preserve original ODB and failed-job evidence. Reuse step 4 and solve only step C11."""
from pathlib import Path as P
import sys
sys.path.insert(0,str(P(__file__).resolve().parent))
from run_rated import sig,save,solve
import json,re,sys,shutil
def split(root):
    wd=root/'FE21/R'
    assert wd.resolve()==wd and root==P('D:/WT52')
    prev=wd/'savedF'
    assert not prev.exists() and not list(wd.glob('*.lck'))
    assert 'File system space exhausted' in (wd/'cont.log').read_text(errors='replace')
    assert 'THE ANALYSIS HAS NOT BEEN COMPLETED' in (wd/'cont.sta').read_text()
    assert re.search(r'^\s*4\s+55799\s', (wd/'cont.sta').read_text(),re.M)
    meta=json.loads((wd/'model.json').read_bytes())
    assert sig(wd/'cont.inp')==meta['sha256']=='d96f434b43ad39925df4ee07034faa0522db0642c921ac7e4163ae4c4d97c3ab'
    src=(wd/'cont.inp').read_bytes()
    begin=src.index(b'*Step, name=F11,');end=src.index(b'*Step, name=C11,')
    revised=src[:begin]+src[end:]
    assert revised.count(b'*Modal Dynamic, CONTINUE=NO')==1 and revised.count(b'*Cload,')==150
    assert src[begin:end].rstrip().endswith(b'*End Step')
    prev.mkdir()
    assert prev.resolve()==prev
    for x in [wd/'model.json',*wd.glob('cont.*')]:
        assert x.resolve()==x and x.is_file() and not (prev/x.name).exists()
        x.rename(prev/x.name)
    (wd/'cont.inp').write_bytes(revised)
    meta['split_F11']={'input_sha256':meta['sha256'],'odb_sha256':sig(prev/'cont.odb'),'sta_sha256':sig(prev/'cont.sta'),'job_success':False,'step':4,'case':'F11','source':'savedF'}
    meta['sha256']=sig(wd/'cont.inp')
    meta['cases']=[r for r in meta['cases']if r['name']=='C11']
    save(wd/'model.json',meta)
    print(meta['split_F11'],meta['sha256'],flush=True)
if __name__=='__main__':
    root=P(sys.argv[1]).resolve()
    if sys.argv[2]=='split':split(root)
    elif sys.argv[2]=='solve':
        assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (root/'FE21/R120/cont.sta').read_text()
        assert shutil.disk_usage(root).free>5.7e9
        solve(root,'R')
