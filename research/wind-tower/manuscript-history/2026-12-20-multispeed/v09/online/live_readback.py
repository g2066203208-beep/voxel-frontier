"""Verify only this release's public files and earlier links via the Pages endpoint."""
import time, requests, concurrent.futures as cf, json, sys, hashlib
from pathlib import Path
root=Path.cwd()
site=root/'site/public/thesis-studio'
report=root/'checks/liveproof';report.mkdir(exist_ok=True)
url='https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/'
meta=json.loads((site/'review-status.json').read_bytes())
sha=lambda b:hashlib.sha256(b).hexdigest()
def fetch(pair):
    local,dst=pair
    p=local.relative_to(site).as_posix()
    b=local.read_bytes()
    for i in range(7):
        try:
            r=requests.get(url+p+('?v=r52-09-'+str(time.time_ns()) if i or not p.startswith('downloads') else ''),timeout=(25,210))
            if r.status_code==200 and r.content==b:
                item=dict(path=p,status=200,bytes=len(b),sha256=sha(b),exact=True)
                if dst:assert item['sha256']==dst['sha256'] and item['bytes']==dst['bytes']
                print('live',p,len(b),flush=True)
                return item
            print('retry',p,r.status_code,len(r.content),flush=True)
        except requests.RequestException as e:print('retry',type(e).__name__,p,flush=True)
        time.sleep(15+i*3)
    raise ValueError(p)
downloads={f['href'].lstrip('./'):f for f in meta['downloads']}
assert len(downloads)==5
allfiles=[(q,downloads.get(q.relative_to(site).as_posix())) for q in site.rglob('*') if q.is_file()]
assert len(allfiles)==15
with cf.ThreadPoolExecutor(4) as pool:
    results=list(pool.map(fetch,allfiles))
(report/'published.json').write_bytes(json.dumps(dict(base=url,revision=meta['revision'],commit=sys.argv[1],files=results),indent=2).encode())
