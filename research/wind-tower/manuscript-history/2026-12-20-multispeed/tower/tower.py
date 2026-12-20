"""Re-integrate tower drag from the paired BTS. No external solver or network.
Run from the dataset root with python -B analysis/tower/tower.py [--key ...].
"""
from pathlib import Path
import argparse
import ast
import csv
import hashlib
import io
import json
import os
import struct
import sys
from types import SimpleNamespace

for k in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ[k] = '1'
import numpy as np
from numpy.polynomial.legendre import leggauss

COMMIT = '617f15d48c15bbdc6d715b50490b20ae61ecf6b2'
SOURCE = Path(__file__).resolve().parent/'source'
ORIGINAL = SOURCE/'tower-drag'/'calculate_tower_drag.py'
GEOM = SOURCE/'tower-drag'/'geometry.csv'
ORIGINAL_SHA = 'ace2e7446090b518beaa9b6b2654314f60b3e84f189cdd23cc2f506cc498e870'
GEOM_SHA = '4d70f6399cfc7c8cf59ceff4d525fc82e3e372de8f04201b7207511c9367188a'
# sha256 of historical NPZ and 12000-sample hub archive, in that order
REF = {
    'native-full-9.343881-NTM': ('d3f72b6c1489efe424025c379f4c4f561bd0d998f48ef68d25c8d849b18d8962',
                                  'e3f83bba2cedf00eeaa13889535d29af6f16ef8587bc4eef80aadeb3f056cff6'),
    'native-full-9.343881-1ETM': ('6ab0df9e985982d85d1cf9e7bbbb0bb41f3fb8b62f86176faeaafd415ec9d7eb',
                                   '731549f79c087b5920899ae632ba87f0eea9e3957a65eb2d2a1c9e2dcbb29f38'),
    'native-full-19.20214-NTM': ('6c6421d040cce6595e683cc032cee35f4bc3af4b405a7cdcf446f3eb84401439',
                                  '43394610caf2c5cf1ae1c1edaf376dec904de3ecf6c8cd007a5415fb5427c3c8'),
    'native-full-19.20214-1ETM': ('74555de2b90c3fbb9f1fe0af445a44c00c312b0e61dbcc70d1736c26115e0a79',
                                   '5c806ef83125aa1e339b6156c8b9a40e99279db83f4c176c88b03ff1bf6b160b')
}
TIME = np.arange(12000)*.05+100


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda: f.read(1024*1024),b''):
            h.update(block)
    return h.hexdigest()


def load_functions():
    # Only the original four functions are needed. Avoid all plotting imports and
    # do not invoke main(), which assumes the original archive layout.
    check(__debug__ and sha(ORIGINAL)==ORIGINAL_SHA, 'need assertions and pinned source')
    methods = ['sha','read','weights','integrate']
    tree = ast.parse(ORIGINAL.read_bytes())
    tree.body = [n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in methods]
    check([n.name for n in tree.body]==methods,'original functions')
    env = dict(hashlib=hashlib,struct=struct,np=np,leggauss=leggauss)
    exec(compile(tree, ORIGINAL.name, 'exec'), env)
    return SimpleNamespace(**{k:env[k] for k in methods})


def geometry():
    check(sha(GEOM)==GEOM_SHA,'geometry checksum')
    d = {}
    with GEOM.open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            d.setdefault(row['part'],[]).append([float(row['z_m']),float(row['outer_diameter_m'])])
    g = [(k,*np.array(v).T) for k,v in d.items()]
    check(len(g)==36 and all(np.all(np.diff(z)>0) and np.min(b)>0 for _,z,b in g),'36 sections')
    lo = np.array([a[0] for _,a,_ in g])
    hi = np.array([a[-1] for _,a,_ in g])
    check(lo[0]==0 and hi[-1]==158 and np.array_equal(lo[1:],hi[:-1]),'geometry continuity')
    return g, lo, hi


def hub(path, key):
    with path.open('rb') as f:
        h = struct.unpack('<h4i6f6fi',f.read(70))
    _,nz,ny,ntr,nt,dz,dy,dt,speed,zhub,z0 = h[:11]
    check(abs(float(key.split('-')[2])-speed)<2e-6 and z0+dz*(nz//2)==zhub,'BTS hub')
    data=np.memmap(path,dtype='<i2',mode='r',offset=70+h[-1],shape=(nt,nz*ny+ntr,3))
    # Archived hub table was decoded to float32. Compare at the same precision.
    sc=np.array(h[11:16:2],np.float32)
    offset=np.array(h[12:17:2],np.float32)
    point=data[2000:14000,ny*(nz//2)+ny//2,:].astype(np.float32)
    return ((point-offset)/sc).astype(float), [float(v) for v in 1./sc.astype(float)]


def stats(old,new):
    a,b = np.asarray(old,float),np.asarray(new,float)
    check(a.shape==b.shape and np.isfinite(a).all() and np.isfinite(b).all(),'incompatible arrays')
    flat_a = a.ravel()
    flat_b = b.ravel()
    peak = float(np.max(np.abs(a)))
    rm = lambda q: float(np.sqrt(np.mean(q*q)))
    x,y = flat_a-flat_a.mean(),flat_b-flat_b.mean()
    r = float(np.mean(x*y)/(rm(x)*rm(y)))
    diff = b-a
    idx = int(np.argmax(np.abs(diff)))
    ii = np.unravel_index(idx,a.shape)
    maxerr = float(abs(diff[ii]))
    return dict(n=int(a.size),max_abs_error=maxerr,rmse=rm(diff),mean_signed_delta=float(diff.mean()),
                old_abs_peak=peak,new_abs_peak=float(np.max(np.abs(b))),
                normalized_max_error=maxerr/peak,relative_l2=rm(diff)/rm(a),
                correlation=max(-1.,min(1.,r)),at_s=round(float(TIME[ii[0]]),2),
                old_at_max_error=float(a[ii]),new_at_max_error=float(b[ii]),
                exact_samples=int(np.count_nonzero(diff==0)))


def endpoint_stats(old,new):
    by_channel={}
    by_component={}
    for side in ('lower','upper'):
        k=side+'_uv_N'
        for j,axis in enumerate('uv'):
            by_component[side+'_'+axis]=stats(old[k][:,:,j],new[k][:,:,j])
            for i,name in enumerate(old['part']):
                by_channel[f'{name}/{side}/{axis}']=stats(old[k][:,i,j],new[k][:,i,j])
    check(len(by_channel)==144,'144 channels')
    worst=max(by_channel,key=lambda k:by_channel[k]['normalized_max_error'])
    least=min(by_channel,key=lambda k:by_channel[k]['correlation'])
    large=max(by_channel,key=lambda k:by_channel[k]['max_abs_error'])
    both = lambda q: np.stack((q['lower_uv_N'],q['upper_uv_N']),axis=2)
    return dict(all_endpoints_N=stats(both(old),both(new)),by_component_N=by_component,
                max_normalized_error=by_channel[worst]['normalized_max_error'],max_normalized_error_channel=worst,
                min_correlation=by_channel[least]['correlation'],min_correlation_channel=least,
                max_abs_error_N=by_channel[large]['max_abs_error'],max_abs_error_channel=large,
                by_channel_N=by_channel)


def calculate(root,key):
    folder=root/key
    bts=folder/'case.bts'
    source=folder/'wind.json'
    receipt=json.loads(source.read_text(encoding='utf-8-sig'))
    dest=folder/'paired_endpoint_loads.npz'
    report=folder/'tower.json'
    oldpath=root/'sources'/'tower-drag'/'timeseries'/(key+'_endpoint_loads.npz')
    hubpath=SOURCE/'native'/key/'hub_uvw.csv'
    check(receipt['key']==key and sha(bts)==receipt['bts_sha256'],'BTS checksum or wrong case')
    check((sha(oldpath),sha(hubpath))==REF[key],'old NPZ or hub checksum')
    if report.exists():
        prev=json.loads(report.read_text(encoding='utf-8'))
        check(prev['key']==key and prev['bts_sha256']==receipt['bts_sha256'] and
              prev['script_sha256']==sha(Path(__file__)) and prev['npz_sha256']==sha(dest),'stale report')
        print('Already checked',key,flush=True)
        return
    print('Integrating',key,flush=True)
    src=load_functions()
    g,lo,hi=geometry()
    z,v,dup=src.read(bts,receipt['bts_sha256'])
    velocity,steps=hub(bts,key)
    refhub=np.loadtxt(hubpath,delimiter=',',skiprows=1)
    check(refhub.shape==(12000,4) and np.array_equal(refhub[:,0],np.arange(2000,14000)*.05),'hub time')
    check(np.array_equal(velocity[:,:2].astype(np.float32),v[:,40,:].astype(np.float32)) or
          np.max(abs(velocity[:,:2]-v[:,40,:]))<1e-5,'hub point check')
    hs={axis:stats(refhub[:,1+i],velocity[:,i]) for i,axis in enumerate('uvw')}
    print('Hub maxima',key,[hs[k]['max_abs_error'] for k in hs],flush=True)
    F,M,area=src.integrate(g,z,v,3)
    F5,M5,_=src.integrate(g,z,v,5)
    relF=float(np.max(abs(F-F5))/max(1.,np.max(abs(F5))))
    relM=float(np.max(abs(M-M5))/max(1.,np.max(abs(M5))))
    check(max(relF,relM)<.002,'3/5 point quadrature')
    upper=(M-lo[None,:,None]*F)/(hi-lo)[None,:,None]
    lower=F-upper
    ef=float(np.max(abs(lower+upper-F)))
    em=float(np.max(abs(lower*lo[None,:,None]+upper*hi[None,:,None]-M)))
    check(ef<1e-8 and em<1e-6,'force or moment closure')
    new=dict(time_s=TIME,part=np.array([n for n,_,_ in g]),z_lower_m=lo,z_upper_m=hi,
             lower_uv_N=lower,upper_uv_N=upper)
    with np.load(oldpath,allow_pickle=False) as a:
        old={k:a[k] for k in a.files}
    check(list(old)==list(new),'NPZ keys')
    for k,a in new.items():
        check(old[k].shape==a.shape and old[k].dtype==a.dtype,'NPZ shape/dtype '+k)
        if not k.endswith('_uv_N'):
            check(np.array_equal(old[k],a),'coordinates differ '+k)
    eps=endpoint_stats(old,new)
    oldF = old['lower_uv_N']+old['upper_uv_N']
    oldM = old['lower_uv_N']*lo[None,:,None]+old['upper_uv_N']*hi[None,:,None]
    fs={kind+axis+'_'+unit:stats(a.sum(1)[:,i],b.sum(1)[:,i])
        for kind,unit,a,b in [('F','N',oldF,F),('first_moment_','Nm',oldM,M)]
        for i,axis in enumerate('uv')}
    buf=io.BytesIO()
    np.savez_compressed(buf,**new)
    data=buf.getvalue()
    if dest.exists():
        check(dest.read_bytes()==data,'existing NPZ mismatch')
    else:
        with dest.open('xb') as f:f.write(data)
    with np.load(dest,allow_pickle=False) as saved:
        check(list(new)==saved.files and all(np.array_equal(saved[k],new[k]) for k in new),'NPZ readback')
    info=dict(key=key,bts_sha256=receipt['bts_sha256'],npz_sha256=sha(dest),
              archived_BTS_sha256=receipt['archived_BTS_sha256'],original_npz_sha256=REF[key][0],
              original_hub_sha256=REF[key][1],script_sha256=sha(Path(__file__)),wind_json_sha256=sha(source),
              source_commit=COMMIT,original_script_sha256=ORIGINAL_SHA,geometry_sha256=GEOM_SHA,
              python=sys.version.split()[0],numpy=np.__version__,samples=12000,start_s=100.,last_s=699.95,dt_s=.05,
              scope='Reintegrated from current BTS. The old NPZ and hub CSV are independent comparison data only.',
              sections=36,channels=144,area_m2=float(sum(area)),Cd=.5,rho_kg_m3=1.225,
              lowest_z_m=float(z[0]),duplicate_z0_velocity_diff_m_s=dup,ground='zero',quadrature_order=3,
              quadrature_rel_F=relF,quadrature_rel_M=relM,mapping_residual_N=ef,mapping_residual_Nm=em,
              comparisons='New minus old over every aligned sample. Normalized maximum = max absolute error / old absolute peak. Relative L2 = RMS error / old RMS. Correlation = zero-lag Pearson.',
              hub_vs_npz_time_roundoff_s=float(np.max(np.abs(refhub[:,0]-TIME))),hub_decode='BTS vertical/horizontal center point decoded in float32. Tower integration used original float64 decoding.',
              bts_step_uvw_m_s=steps,hub_vs_old_m_s=hs,resultants_vs_old=fs,endpoints_vs_old=eps)
    text=json.dumps(info,indent=2,ensure_ascii=False,allow_nan=False)+'\n'
    with report.with_suffix('.json.tmp').open('x',encoding='utf8',newline='\n') as f:
        f.write(text)
    report.with_suffix('.json.tmp').rename(report)
    print('Verified',key,info['npz_sha256'],eps['max_abs_error_N'],eps['max_normalized_error'],eps['min_correlation'],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--key',action='append',choices=list(REF))
    parser.add_argument('--root',type=Path,default=Path('.'))
    args=parser.parse_args()
    for k in args.key or list(REF):
        calculate(args.root,k)
