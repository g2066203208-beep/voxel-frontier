"""Run from a new data directory on a Windows host. Fetch archived inputs and verify against Git."""
from pathlib import Path as P
import csv,hashlib,subprocess,os,time,sys,concurrent.futures as cf
repo=P(os.environ.get("REPO",P(__file__).resolve().parents[4]))
base='617f15d48c15bbdc6d715b50490b20ae61ecf6b2'
url='https://raw.githubusercontent.com/g2066203208-beep/voxel-frontier/'+base+'/'
root='public/thesis-studio/wind-figures/'
keys=[f'native-full-{speed}-{kind}' for speed in ('9.343881','19.20214') for kind in ('NTM','1ETM')]
allkeys=keys+['native-full-11.4-NTM','native-full-11.4-1ETM']
def get(p):
    import requests
    f=P('sources')/p
    f.parent.mkdir(parents=True,exist_ok=True)
    sha=subprocess.check_output(['git','-C',str(repo),'rev-parse',base+':'+root+p]).decode().strip()
    def ok(b):
        return hashlib.sha1(b'blob '+str(len(b)).encode()+bytes([0])+b).hexdigest()==sha
    for src in [f,repo/root/p]:
        if src.is_file() and ok(src.read_bytes()):
            if src!=f:f.write_bytes(src.read_bytes())
            return
    for i in range(5):
        try:
            r=requests.get(url+root+p,timeout=(10,65));r.raise_for_status()
            if not ok(r.content): raise ValueError('Git mismatch')
            f.write_bytes(r.content);print('verified',p,len(r.content),flush=True);return
        except Exception as err:
            print('retry',p,str(err)[:80],flush=True);time.sleep(1+i)
    raise ValueError(p)
if __name__=='__main__':
    items=['tower-drag/statistics.csv','blade-aero/original-inputs.zip','blade-aero/source_receipt.json']
    items+=[f'native/{k}/{s}' for k in keys for s in ['case.inp','audit.json']]
    items+=[f'tower-drag/timeseries/{k}_endpoint_loads.npz' for k in allkeys]
    with cf.ThreadPoolExecutor(7) as pool:list(pool.map(get,items))
