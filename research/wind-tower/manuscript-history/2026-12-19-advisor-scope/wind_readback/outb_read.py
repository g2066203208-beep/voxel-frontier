"""Read packed OpenFAST FileID 4 channels without mounting or modifying the archives."""
from pathlib import Path as P
import io, csv, struct, hashlib, json, sys, requests
import numpy as np
here=P(__file__).resolve().parent
ref='255a8f9c5ab4187ac61144dfd511aadcf413a33a'
url='https://raw.githubusercontent.com/g2066203208-beep/voxel-frontier/'+ref+'/'
def sha(b):return hashlib.sha256(b).hexdigest()
def get(name):
    r=requests.get(url+name,timeout=60)
    r.raise_for_status();return r.content
def decode(b):
    fid,L,n,k,t0,dt=struct.unpack_from('<hhiidd',b)
    assert fid==4 and k==12001 and abs(t0-100)<1e-9 and abs(dt-.05)<1e-10
    slopes,offsets=np.frombuffer(b,dtype='<f4',count=2*n,offset=28).reshape(2,n).astype(float)
    start=28+8*n
    desc=struct.unpack_from('<i',b,start)[0]
    start+=4+desc
    def fields(offset):
        return [x.decode().strip() for x in np.frombuffer(b,dtype='S%d'%L,count=n+1,offset=offset)]
    names=fields(start);units=fields(start+(n+1)*L)
    assert names[0]=='Time'
    packed=np.frombuffer(b,dtype='<i2',offset=start+(n+1)*L*2).reshape(k,n)
    assert np.all(np.isfinite(slopes)) and (slopes!=0).all()
    def read(channel):
        j=names.index(channel)-1
        return (packed[:,j].astype(float)-offsets[j])/slopes[j]
    return t0+np.arange(k)*dt,n,read
def csvdata(b):
    return list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'))))
manifest='research/wind-tower/archive/local-assets-20261004-supplement/file-manifest.json'
files=[a for a in json.loads(get(manifest)) if a['section']=='openfast-36-r2' and a['relative_path'].endswith('.outb')]
assert len(files)==36
A=csvdata(get('public/thesis-studio/wind-figures/wind36-review/openfast-36.csv'))
B=csvdata(get('public/thesis-studio/primary-data/wind-36-envelopes.csv'))
out=[]
for f in files:
    b=(P(sys.argv[1])/f['relative_path']).read_bytes()
    name=f['relative_path'].split('/')[1]
    assert sha(b)==f['sha256'].lower()
    t,n,ch=decode(b)
    assert n==295
    m=np.hypot(ch('TwrBsMxt'),ch('TwrBsMyt'))*.001
    u=np.hypot(ch('YawBrTDxp'),ch('YawBrTDyp'))
    err=abs(m.max()-float(next(a['Mres_max_kNm'] for a in B if a['case']==name))*.001)
    rows=[r for r in A if r['case']==name]
    md=max(abs(float(r['mean'])-ch(r['channel']).mean()) for r in rows)
    assert err<1e-6 and md<1e-5
    out.append(dict(case=name,archive=f['canonical_archive'],member=f['relative_path'],outb_sha256=sha(b),bytes=len(b),channels=n,samples=len(t),
       t0=t[0],end_s=t[-1],Mmax_MNm=m.max(),time_M_s=t[m.argmax()],Umax_m=u.max(),time_U_s=t[u.argmax()],M_error_MNm=err,n_means=len(rows),max_abs_mean_diff=md))
(here/'historical36.json').write_text(json.dumps(dict(commit=ref,manifest=manifest,results=out),indent=2)+'\n')
print('36 verified',max(a['M_error_MNm'] for a in out),max(a['max_abs_mean_diff'] for a in out),flush=True)
more=[]
for case in ['NTM','1ETM']:
    base='public/thesis-studio/wind-figures/blade-aero/'+case+'/'
    b=get(base+'DTU_10MW_RWT.outb')
    a=json.loads(get(base+'result_receipt.json'))
    assert sha(b)==a['outb_sha256']
    t,n,ch=decode(b)
    d=get(base+'rotor_aero_wrench.csv')
    names=d.decode('utf8').splitlines()[0].split(',')[1:]
    csvx=np.loadtxt(io.BytesIO(d),delimiter=',',skiprows=1)
    x=np.column_stack([ch(key) for key in names])
    assert np.allclose(csvx[:,0],t) and np.allclose(x,csvx[:,1:])
    axis='public/thesis-studio/inp-archive/R54_GLOBAL_WRENCH/'
    received=json.loads(get(axis+'receipt.json'))['cases'][case]
    axes=get(axis+case+'_R44_axes_moving_hub.csv')
    assert sha(axes)==received['rotated_csv_sha256']
    y=np.loadtxt(io.BytesIO(axes),delimiter=',',skiprows=1)
    assert np.allclose(y[:,0],t)
    diff=[np.max(abs(np.linalg.norm(y[:,i+1:i+4],axis=1)-np.linalg.norm(x[:,i:i+3],axis=1))) for i in (0,3)]
    more.append(dict(case=case,base=base,sha256=sha(b),bytes=len(b),channels=n,samples=len(t),t0=t[0],end_s=t[-1],
        rotor_channels=names,csv_sha256=sha(d),outb_max_abs_error=np.max(abs(x-csvx[:,1:])),R54_csv_sha256=sha(axes),R54_OUTB_source_sha256=received['source_outb_sha256'],
        between_run_max_norm_diff_N_Nm=diff))
    (here/'rated_aero.json').write_text(json.dumps(dict(commit=ref,scope='hub-axis OUTB and separate R54 global-axis CSV',results=more),indent=2)+'\n')
    print('rated',case,n,diff,flush=True)
