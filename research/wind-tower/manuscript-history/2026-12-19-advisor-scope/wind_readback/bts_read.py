"""Scan a historical TurbSim BTS file and read pinned first-frame fields of 36 LFS assets."""
from pathlib import Path as P
import csv, hashlib, io, json, math, requests, struct, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
here=P(__file__).resolve().parent
ref='g2066203208-beep/voxel-frontier/255a8f9c5ab4187ac61144dfd511aadcf413a33a/'
raw='https://raw.githubusercontent.com/'+ref
lfs='https://media.githubusercontent.com/media/'+ref
p='research/wind-tower/archive/local-large-assets-20261004/turbSim-36/inputs/'
manifest='research/wind-tower/archive/local-work-evidence-20261004/003_BTS_FILE_MANIFEST.csv'
def fetch(url,stop=None):
    for i in range(3):
        try:
            with requests.get(url,headers={'Range':'bytes=0-%d'%(stop-1)} if stop else {},timeout=20,stream=True) as r:
                r.raise_for_status()
                if stop:
                    assert r.status_code==206
                    return r.content,int(r.headers['Content-Range'].split('/')[-1])
                return r.content
        except requests.RequestException:
            if i==2:raise
            time.sleep(1)
def decode(b):
    file_id,nz,ny,ntwr,nt,dz,dy,dt,uh,zh,z0,s1,o1,s2,o2,s3,o3,n=struct.unpack('<h4i12fi',b[:70])
    assert file_id in (7,8)
    n0=70+n
    step=6*(ny*nz+ntwr)
    assert len(b)>=n0+step
    uvw=np.frombuffer(b,dtype='<i2',offset=n0,count=3*ny*nz).reshape(nz,ny,3)[nz//2,ny//2,:]
    return dict(id=file_id,nz=nz,ny=ny,ntwr=ntwr,nt=nt,dt=dt,uhub=uh,zhub=zh,head=n0,step=step,
        size=n0+step*nt,first_centre_u_ms=(int(uvw[0])-o1)/s1,slope=s1,offset=o1)
def one(a):
    key=a['case_id']
    path=p+key+'.bts'
    sha=a['sha256'].lower()
    row=dict(case=key,manifest_sha256=sha,expected_bytes=a['file_size'],seed=a['seed'])
    try:
        pointer=fetch(raw+path).decode()
        assert ('sha256:'+sha) in pointer and ('size '+a['file_size']) in pointer
        b,size=fetch(lfs+path,16000);d=decode(b)
        assert len(b)==16000 and size==int(a['file_size'])==d['size']
        assert d['ny']==d['nz']==51 and d['nt']==28000 and d['ntwr']==0 and abs(d['dt']-.025)<1e-7
        assert abs(float(a['URef'])-d['uhub'])<1e-5
        row.update(status='pointer_and_first_frame',bytes_checked=len(b),first_16000_sha256=hashlib.sha256(b).hexdigest(),**d)
    except Exception as exc:
        row.update(status='failed_'+type(exc).__name__)
    return row
if __name__=='__main__':
    mf=fetch(raw+manifest)
    work=list(csv.DictReader(io.StringIO(mf.decode('utf-8-sig'))))
    assert len(work)==36
    with ThreadPoolExecutor(5) as pool:
        results=list(pool.map(one,work))
    for f in sys.argv[1:]:
        path=P(f)
        with path.open('rb') as file: sha=hashlib.file_digest(file,'sha256').hexdigest()
        result=next(r for r in results if r['case']==path.stem)
        assert sha==result['manifest_sha256']
        with path.open('rb') as file: d=decode(file.read(16000))
        assert path.stat().st_size==d['size']
        x=np.memmap(path,dtype='<i2',offset=d['head'],mode='r',shape=(d['nt'],d['nz'],d['ny'],3))
        stats=[]
        for j in range(3):
            values=x[:,:,:,j]
            stats.append((int(values.min()),int(values.max())))
        u=(x[4000:,25,25,0].astype('float64')-d['offset'])/d['slope']
        result.update(status='full_bts_and_sha256',full_sha256=sha,bytes_checked=d['size'],raw_component_code_bounds=stats,
                      hub_u_100_700_mean_ms=float(u.mean()),hub_u_100_700_sd_ms=float(u.std(ddof=1)))
    for c in ('NTM','1ETM'):
        (here/'bts.json').write_text(json.dumps(dict(base=raw,manifest=manifest,manifest_sha256=hashlib.sha256(mf).hexdigest(),records=results),indent=2)+'\n')
        path='public/thesis-studio/wind-figures/native/native-pilot-11m4-'+c+'/case.bts'
        body=fetch(raw+path)
        d=decode(body)
        assert len(body)==d['size']
        results.append(dict(case='pilot_'+c,status='full_pilot_bts',full_sha256=hashlib.sha256(body).hexdigest(),bytes_checked=len(body),**d))
    for c in ('NTM','1ETM'):
        path='public/thesis-studio/wind-figures/native/native-full-11.4-'+c+'/'
        a=json.loads(fetch(raw+path+'audit.json'))
        b=fetch(raw+path+'hub_uvw.csv')
        ch=np.loadtxt(io.BytesIO(b),delimiter=',',skiprows=1)
        assert len(ch)==a['n_window']==12000
        avgerr=float(np.max(abs(ch[:,1:].mean(axis=0)-np.array(a['hub_mean']))))
        print('average error',c,avgerr)
        # Paper reports the mean streamwise velocity to 0.001 m/s.
        assert round(float(ch[:,1].mean()),3)==round(a['hub_mean'][0],3)
        results.append(dict(case='rated_'+c,status='export_and_receipt_only',manifest_sha256=a['BTS_sha256'],expected_bytes=a['BTS_bytes'],
            nt=a['nt'],ny=a['ny'],nz=a['nz'],ntwr=a['ntwr'],dt=a['dt'],csv_sha256=hashlib.sha256(b).hexdigest(),
            hub_u_100_700_mean_ms=float(ch[:,1].mean()),hub_u_100_700_sd_ms=float(ch[:,1].std(ddof=1)),receipt_mean_max_abs_error_ms=avgerr))
    (here/'bts.json').write_text(json.dumps(dict(base=raw,manifest=manifest,manifest_sha256=hashlib.sha256(mf).hexdigest(),records=results),indent=2)+'\n')
    print('read',len(results),[r['status'] for r in results])
