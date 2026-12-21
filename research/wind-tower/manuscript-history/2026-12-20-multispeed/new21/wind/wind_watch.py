"""Read solver receipts and convert newly completed responses. No solver startup.
python wind_watch.py existing_data_root new_data_root [--once]
"""
import time,sys,json,datetime,os,traceback
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from transfer_new_wind import compute
source=Path(sys.argv[1]).resolve()
dest=Path(sys.argv[2]).resolve()
def status(k):
    wd=dest/k
    if (dest/(k+'.npz')).exists():
        return 'ready'
    reports=wd/'fast.json'
    if reports.is_file() and reports.stat().st_size and time.time()-reports.stat().st_mtime>1:
        try:
            compute(source,dest,k)
            return 'ready'
        except Exception:
            (wd/'transfer_failure.txt').write_text(traceback.format_exc(),encoding='utf-8')
            return 'transfer failed'
    for name,stage in [('openfast.log','OpenFAST'),('TurbSim.log','TurbSim')]:
        if not (wd/name).exists():continue
        lines=(wd/name).read_text(errors='replace').strip().splitlines()
        tail=lines[-1].strip() if lines else ''
        if any(v in tail.lower() for v in ('aborted','aborting','fatal error','fatal level','exiting with errors')):return stage+' failed'
        return f'{stage} | {tail}'
    return 'pending'
def check():
    states={}
    for speed in ('15','24'):
        key=f'native-full-{speed}-NTM'
        states[key]=status(key)
    update={'local_time':datetime.datetime.now().astimezone().isoformat(timespec='seconds'),'cases':states}
    tmp=dest/'watch.json.tmp'
    tmp.write_text(json.dumps(update,indent=2),encoding='utf8')
    tmp.replace(dest/'watch.json')
    return update
if __name__=='__main__':
    last={}
    stop=time.monotonic()+7*3600
    while True:
        record=check()
        current=record['cases']
        if current!=last:print(record,flush=True)
        last=current
        if all(v=='ready' or v.endswith('failed') for v in current.values()):break
        if '--once' in sys.argv or time.monotonic()>stop:break
        time.sleep(45)
