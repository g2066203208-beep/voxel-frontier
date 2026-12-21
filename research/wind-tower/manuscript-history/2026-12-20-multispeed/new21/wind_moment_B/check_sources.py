"""Compare rotation of the OpenFAST inertial wrench and re-summed upper tower endpoint forces with INP results.
python -B check_sources.py root_containing_native_full_folders
"""
from pathlib import Path
import hashlib,json,csv,sys
import numpy as np
out=Path(__file__).resolve().parent
def digest(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def check(key,speed):
    tag='native-full-'+speed+'-NTM'
    src=Path(sys.argv[1])/tag
    name='paired_endpoint_loads.npz'
    rpath=src/'rotor.csv';tpath=src/name
    meta=json.loads((out.parent/'wind'/tag/'fast.json').read_bytes())
    tmeta=json.loads((out.parent/'wind'/tag/'tower.json').read_bytes())
    assert digest(rpath)==meta['csv_sha256'] and digest(tpath)==tmeta['npz_sha256']
    assert meta['bts_sha256']==tmeta['bts_sha256']
    base=np.loadtxt(out/(key+'.csv'),delimiter=',',skiprows=1)[:-1]
    t=base[:,0]
    assert t.shape==(5580,) and t[0]==0 and t[-1]==278.95
    data=np.loadtxt(rpath,delimiter=',',skiprows=1)[:len(t)]
    assert np.max(abs(data[:,0]-100-t))<1e-7
    ramp=np.minimum(1,t/10)
    g=(ramp*ramp*(3-2*ramp))[:,None]
    f=data[:,[2,3,1]]*g
    m=data[:,[5,6,4]]*g
    lever=np.array([0.,161.36880577351-112,-7.0729823564514])
    mr=m+np.cross(lever,f)
    tower_f=np.zeros((len(t),3));tower_m=np.zeros_like(tower_f)
    with np.load(tpath,allow_pickle=False) as z:
        assert list(z['part'][31:])==['FLANGE_SOLID']+['SSEG_0'+str(n) for n in range(1,5)]
        assert np.max(abs(z['time_s'][:len(t)]-data[:,0]))<1e-7
        for side in ('lower','upper'):
            # Include the original deck's short decimal CLOAD factors.
            factor=np.asarray([48*.0208333]+[24*.0416667]*4)
            arm=z['z_'+side+'_m'][31:]-112.
            a=z[side+'_uv_N'][:len(t),31:,:]*g[:,:,None]*factor[None,:,None]
            tower_f[:,[2,0]]+=a.sum(1)
            tower_m[:,[0,2]]+=(a*arm[None,:,None]).sum(1)*np.array([1,-1])
    errf=float(np.max(abs((tower_f+f)-base[:,19:22]*1e6)))
    errm=float(np.max(abs((tower_m+mr)[:,[0,2]]-base[:,[16,18]]*1e6)))
    assert errf<1e-4 and errm<1e-3,(errf,errm)
    event=data[t>=30]
    assert len(event)==4980 and abs(event[0,0]-130.)<1e-6 and abs(event[-1,0]-378.95)<1e-6
    return dict(key=key,Uref_mps=speed,rotor_sha256=digest(rpath),tower_sha256=digest(tpath),bts_sha256=meta['bts_sha256'],
                points_checked=len(t),max_force_error_N=errf,max_XZ_moment_error_Nm=errm,
                controller_samples=len(event),mean_pitch1_deg=event[:,9].mean(),mean_speed_rpm=event[:,8].mean(),
                mean_power_kW=event[:,10].mean(),min_power_kW=event[:,10].min(),mean_rotor_Fxi_N=event[:,1].mean())
if __name__=='__main__':
    records=[check('V15','15'),check('V24','24')]
    with (out/'sources.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n');w.writeheader();w.writerows(records)
    for x in records:print(x['key'],x['mean_pitch1_deg'],x['max_force_error_N'],x['max_XZ_moment_error_Nm'])
