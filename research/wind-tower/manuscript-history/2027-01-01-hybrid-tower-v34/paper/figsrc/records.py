"""Read-only review of the 21 pairs from R52_NEW21_seismic_126_HOLD.zip.

A local copy of the original inner archive is required. No motions or solver
input files are written. This implementation starts from ESM ASCII samples.
It does not launch the bundled workflow, any executable or a structural solve.
"""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import zipfile
for name in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:
    os.environ[name]='1'
import numpy as np
import pandas as pd
import scipy.signal as ss
from scipy.fft import next_fast_len
from scipy.spatial import ConvexHull
import pyrotd
pyrotd.processes=1

DT=.005
SHA='521cd4f4c81060dfbd280e81b8dbb0c30f9830843aeeb4cd54fa0a6bbda55f91'
modes=[1,2,4,6,7,9,10,14,16,19]
N=9000
theta=np.arange(2*N)*np.pi/(2*N)
unit=np.stack([np.cos(theta),np.sin(theta)])
def source(z,src):
    parts=[]
    for file,digest,highpass in zip(src['files'],src['ASC_sha256'],src['hp_Hz']):
        p,=[name for name in z.namelist() if name.endswith('/'+file)]
        b=z.read(p)
        assert hashlib.sha256(b).hexdigest()==digest
        lines=b.splitlines()
        header=dict([tuple(s.strip() for s in ln.decode('utf8','replace').split(':',1)) for ln in lines[:63] if b':' in ln])
        assert header['UNITS']=='cm/s^2' and float(header['SAMPLING_INTERVAL_S'])==DT
        assert int(header['NDATA'])==src['n'] and abs(float(header['LOW_CUT_FREQUENCY_HZ'])-highpass)<1.e-8
        a=np.loadtxt(io.BytesIO(b),skiprows=63)/100.
        assert a.shape==(src['n'],) and np.isfinite(a).all() and a[0]==0
        parts.append(a)
    raw=np.column_stack(parts)
    ang=np.radians(src['azimuth_deg'])
    rot=np.column_stack([np.sin(ang),-np.cos(ang)])
    assert abs(rot@rot.T-np.eye(2)).max()<1.e-9
    xz=raw@rot
    buf=z.read(p.rsplit('/',1)[0]+'/base_pair_mps2.npz')
    assert hashlib.sha256(buf).hexdigest()==src['npz_sha256']
    with np.load(io.BytesIO(buf),allow_pickle=False)as f:
        assert np.array_equal(f['raw_uv'],raw)
        assert np.max(abs(f['global_xz']-xz))<1.e-12
    return raw,xz

def validate(z,r,xz):
    data=z.read(r['input_file'])
    assert hashlib.sha256(data).hexdigest()==r['input_sha256'] and 'HOLD' in r['status']
    parts=data.decode('ascii').split('*Amplitude, name=PE_')
    t=np.arange(len(xz))*DT
    residual=[]
    assert len(parts)==3
    for k,code in enumerate(['X','Z']):
        title,seq=parts[k+1].split('\n',1)
        assert title.strip()==code+', time=STEP TIME'
        v=np.loadtxt(io.StringIO(seq),delimiter=',')
        assert v.shape==xz.shape and np.max(abs(v[:,0]-t))<1.e-10
        residual.append(np.max(abs(v[:,1]-xz[:,k]*float(r['scale']))))
    assert max(residual)<1.e-10
    return max(residual)

def osc(g,T,zeta=.05):
    """Piecewise-linear excitation, exact state transition at sampling instants."""
    w=2*np.pi/T
    a,b,c,d,_=ss.cont2discrete((np.array([[0.,1.],[-w*w,-2*w*zeta]]),
         np.array([[0.],[-1.]]),np.array([[w*w,0.]]),np.zeros((1,1))),DT,method='foh')
    bn,an=ss.ss2tf(a,b,c,d)
    return ss.lfilter(bn.ravel(),an,g,axis=0)

def series(x):
    """Piecewise angular support from hull of signed response pairs."""
    hull=ConvexHull(x)
    vertices=x[hull.vertices]
    h=np.empty(2*N)
    for start in range(0,2*N,600):
        h[start:start+600]=abs(vertices@unit[:,start:start+600]).max(0)
    original=abs(x@unit[:,::100]).max(0)
    assert np.allclose(original,h[::100],atol=1.e-10,rtol=1.e-10)
    return h,float(np.linalg.norm(x,axis=1).max())

def review(z,out):
    registry=json.loads(z.read('source_manifest.json'))
    manifest=list(csv.DictReader(io.StringIO(z.read('input_manifest63.csv').decode('utf-8-sig'))))
    published=pd.read_csv(z.open('modal_spectra630.csv')).set_index('case_id')
    assert len(registry)==21 and len(manifest)==63 and len(published)==630
    digest=[];verify=[];summary=[];angle_table=[];individual=[]
    for family in 'FDR':
        grids=[];norms=[];scales=[]
        for j in range(1,8):
            key=family+str(j).zfill(2)
            rows=sorted([r for r in manifest if r['record_id']==key],key=lambda a:a['scenario'])
            assert len(rows)==3 and len(set(r['source_record'] for r in rows))==1
            s=registry[rows[0]['source_record']]
            uv,xz=source(z,s)
            residual=max(validate(z,r,xz) for r in rows)
            scale=np.array([float(r['scale'])for r in rows])
            scales.append(scale)
            digest.append(dict(record=key,station=s['station'],event=s['event'],samples=len(uv),
                     scale6=scale[0],scale7=scale[1],scale8=scale[2],max_abs_scaled_mps2=residual,
                     azimuth_u=s['azimuth_deg'][0],azimuth_v=s['azimuth_deg'][1],
                     corner_s=s['min_corner_period_s'],license_tag=s['license'][0].split(' ')[0]))
            m=len(xz)
            n=2*next_fast_len((m+82001)//2)
            g=np.zeros((n,2))
            g[:m]=xz*scale[-1]
            fft=np.fft.rfft(g/9.80665,axis=0)
            freq=np.fft.rfftfreq(n,DT)
            G=[];R=[]
            q=published.loc[rows[-1]['case_id']]
            for im,T in enumerate(q.period_s):
                w=2*np.pi/T
                # Shared scoring window for all three oscillator methods.
                r=osc(g[:m+int(10*T/DT)],T)
                h,r2=series(r[:m])
                psa=np.median(h[::100]);new=np.median(h)
                x=ss.bilinear([-w*w],[1.,.1*w,w*w],fs=1./DT)
                nmk=ss.lfilter(*x,g[:m],axis=0)
                pnum=np.median(abs(nmk@unit[:,::100]).max(0))
                four=np.stack([pyrotd.calc_oscillator_resp(freq,k,.05,1./T,osc_type='psa')
                                      for k in fft.T],axis=1)*9.80665
                pfft=pyrotd.calc_rotated_percentiles(four[:m].T, np.arange(180),[50.],method='rigorous')[0][1]
                tail=np.median(abs(r@unit[:,::100]).max(0))
                G.append(h);R.append(r2)
                verify.append(dict(record=key,mode=modes[im],T_s=T,psa_mps2=psa,
                    newmark_pct=100*(pnum/psa-1),fft_pct=100*(pfft/psa-1),tail_pct=100*(tail/psa-1),
                    fine_angle_pct=100*(new/psa-1),calculation_window_s=(m-1)*DT,n_fft=n))
                for l,row in enumerate(rows):
                    ref=published.loc[row['case_id']].iloc[im]
                    comp=np.array([psa,h[0],h[N]])*scale[l]/scale[-1]
                    old=np.array([ref.RotD50_global,ref.PSA_X,ref.PSA_Z])
                    assert abs(ref.period_s-T)<1.e-12 and abs(comp-old).max()<2.e-8
                    individual.append(dict(case=row['case_id'],record=key,scenario=row['scenario'],
                        mode=modes[im],T_s=T,RotD50=comp[0],X=comp[1],Z=comp[2],
                        target=ref.target_Tminus1,max_axis_or_RotD50_abs_difference=abs(comp-old).max()))
            grids.append(G);norms.append(R)
            print(key,'checked',m,flush=True)
        H=np.array(grids);P=np.array(norms);S=np.array(scales)
        for li,degree in enumerate((6,7,8)):
            case='I'+str(degree)+family
            target=published.loc['NEW21_'+case+'_'+family+'01'].target_Tminus1.to_numpy()
            weight=S[:,li]/S[:,-1]
            ratio=(H*weight[:,None,None]).mean(0)/target[:,None]
            # A single common rotation. The larger two-axis error is 90-degree periodic.
            d=np.maximum(abs(ratio[:,:N]-1),abs(ratio[:,N:]-1))
            m=d.max(0);rshort=d[2:].max(0)
            L=((P*weight[:,None]).mean(0)/target).max()
            half=L*np.pi/(4*N)
            c=(np.median(H[:,:,::100],axis=2)*weight[:,None]).mean(0)/target
            ix=int(m.argmin())
            summary.append(dict(scenario=case,rotd50_max_pct=100*abs(c-1).max(),
                original_x_pct=100*abs(ratio[:,0]-1).max(),original_z_pct=100*abs(ratio[:,N]-1).max(),
                min_pct=100*m[ix],lower_pct=100*max(0,m[ix]-half),max_pct=100*m.max(),
                min_short_pct=100*rshort.min(),lower_short_pct=100*max(0,rshort.min()-half),
                sample_angle_deg=ix*90/N,worst_lipschitz=L,bracket_pp=100*half,
                coverage_lower_pct=100*np.mean(m+half<=.2),coverage_upper_pct=100*np.mean(m-half<=.2)))
            for i in range(0,N,25):
                angle_table.append(dict(scenario=case,angle_deg=i*90/N,
                     worst_pct=100*m[i],worst_short_pct=100*rshort[i],mode=modes[int(d[:,i].argmax())]))
    frames=dict(sources=digest,methods=verify,individual=individual,rotation=summary,curves=angle_table)
    assert len({r['event']for r in digest})==14
    for key,values in frames.items():
        pd.DataFrame(values).to_csv(out/('records_'+key+'.csv'),index=False)
    print(pd.DataFrame(summary).round(4).to_string(index=False))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('input_zip',type=Path)
    p.add_argument('--out',type=Path,default=Path(__file__).resolve().parent.parent/'data')
    cfg=p.parse_args()
    with cfg.input_zip.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==SHA
    cfg.out.mkdir(exist_ok=True,parents=True)
    with zipfile.ZipFile(cfg.input_zip) as z:
        review(z,cfg.out)
