"""Re-fit the frozen seven real motions under explicit research-only scale limits.
No Abaqus, no invented hazard spectrum, no time scaling or spectrum matching of waveforms.
"""
import csv, hashlib, io, itertools, json, re, zipfile
from pathlib import Path
import numpy as np
from scipy.optimize import linprog, lsq_linear
root=Path('public/thesis-studio/seismic-archive/v7')
out=Path('seismic-refit');out.mkdir()
summary=json.loads((root/'summary.json').read_text())
manifest=json.loads((root/'manifest.json').read_text())
def digest(b):return hashlib.sha256(b).hexdigest()
def table(raw):
    x=np.genfromtxt(io.BytesIO(raw),delimiter=',',names=True,encoding='utf8')
    assert x.dtype.names and x.ndim==1
    return x
def check(name,raw):
    assert digest(raw)==manifest[name]['sha256'],name
src=(root/'suite_spectrum.csv').read_bytes();check('suite_spectrum.csv',src)
suite=table(src)
T=suite['T_s']; target=suite['target_m_s2']; reference=suite['mean_m_s2']
records=[];data=[]
for row in summary['selected']:
    name=row['id']+'_'+row['station']+'.zip'
    raw=(root/name).read_bytes();check(name,raw)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.testzip() is None
        def member(n):
            files=[x for x in z.namelist() if Path(x).name==n];assert len(files)==1,(name,n,files)
            b=z.read(files[0]);assert digest(b)==row['files'][n],(name,n);return b
        spec=table(member('spectra.csv'))
        wave=table(member('original_horizontal_SI.csv'))
        scaled=table(member('scaled_reference_SI.csv'))
        print('SOURCE_HEADER',row['id'],spec.dtype.names,wave.dtype.names,scaled.dtype.names,flush=True)
        records.append({'metadata':row,'spec':spec,'wave':wave,'scaled':scaled})
# Determine actual spectral column by reconstruction of the published base suite.
# The column name must explicitly be RotD50; numeric agreement alone is insufficient.
candidates=set.intersection(*[{n for n in r['spec'].dtype.names if 'rotd50' in n.lower()} for r in records])
fits=[]
for col in sorted(candidates):
    for is_scaled in (False,True):
        A=[]
        for r in records:
            spec=r['spec']; tc=[n for n in spec.dtype.names if n.lower() in ('t_s','period_s','period','t')]
            assert len(tc)==1,tc
            assert spec[tc[0]][0]<=T[0]+1e-8 and spec[tc[0]][-1]>=T[-1]-1e-8
            v=np.interp(T,spec[tc[0]],spec[col])
            if is_scaled:v=v/r['metadata']['scale']
            A.append(v)
        A=np.array(A).T
        predicted=A@np.array([r['metadata']['scale'] for r in records])/7
        err=float(np.max(abs(predicted-reference)/target))
        fits.append((err,col,is_scaled,A))
assert fits,'No explicitly named RotD50 spectrum column found'
fits.sort(key=lambda x:x[0]); err,col,is_scaled,A=fits[0]
print('BASE_RECONSTRUCTION',[(x[0],x[1],x[2]) for x in fits],flush=True)
assert err<.005,('cannot reconstruct published mean spectrum',err)
assert len({r['metadata']['event'] for r in records})==7
focus=(T>=1.47874)&(T<=10.0)
scenarios={}; rows=[];spectra_rows=[]
for cap in (3.0,5.0):
    for k in (1,2,3,4,6):
        y=k*target; M=A/(7*y[:,None])
        # Minimize maximum error over the entire inherited 0.1–10 s research spectrum.
        # Also report the previously used focus band separately; never silently relax.
        G=np.column_stack([M,-np.ones(len(T))])
        G2=np.column_stack([-M,-np.ones(len(T))])
        result=linprog(np.r_[np.zeros(7),1.0],A_ub=np.r_[G,G2],b_ub=np.r_[np.ones(len(T)),-np.ones(len(T))],
            bounds=[(.5,cap)]*7+[(0,None)],method='highs')
        assert result.success,result.message
        scale=result.x[:7]
        yfit=A@scale/7; e=yfit/y-1
        rms=float(np.sqrt(np.mean(e*e))); maxerr=float(np.max(abs(e)))
        maxfocus=float(np.max(abs(e[focus])))
        ident=f'K{k}_CAP{int(cap)}'
        passed=maxerr<=.2+1e-9
        record={'target_multiplier':k,'raw_scale_cap':cap,'raw_scale_floor':.5,'scales':{r['metadata']['id']:float(s) for r,s in zip(records,scale)},
            'all_period_rms':rms,'all_period_max_abs_error':maxerr,'focus_max_abs_error':maxfocus,
            'research_gate':passed,'scope':'parameterized inherited research spectrum, not 7/8-degree engineering design certification'}
        scenarios[ident]=record
        for r,s in zip(records,scale):
            m=r['metadata'];rows.append([ident,m['id'],m['event'],m['station'],m['scale'],s,s*m['pga'],passed])
        for t,tt,v,ee in zip(T,y,yfit,e):spectra_rows.append([ident,t,tt,v,ee])
        print('REFIT',ident,json.dumps(record),flush=True)
        # Only export accepted parameterized candidates, never label them approved design motions.
        if passed and k>1:
            d=out/ident;d.mkdir()
            for r,s in zip(records,scale):
                wave=r['wave']; base=r['scaled'];meta=r['metadata']
                names=wave.dtype.names
                assert len(names)==3,(meta['id'],names)
                assert base.dtype.names==names,(meta['id'],base.dtype.names,names)
                time=wave[names[0]]; assert abs(time[0])<1e-7 and np.all(np.diff(time)>0)
                assert np.allclose(time,base[names[0]],rtol=0,atol=1e-8)
                raw=np.column_stack([wave[n] for n in names[1:]])
                prior=np.column_stack([base[n] for n in names[1:]])
                assert np.max(abs(raw*meta['scale']-prior))<=1e-6*max(1,np.max(abs(prior))),(meta['id'],'raw scaled mismatch')
                data=np.column_stack([time,raw*s])
                f=d/(meta['id']+'_candidate_SI.csv')
                np.savetxt(f,data,delimiter=',',header=','.join(names),comments='',fmt='%.12g')
                record.setdefault('candidate_files',{})[meta['id']]={'sha256':digest(f.read_bytes()),'samples':len(time),'columns':names}
with (out/'fit_cases.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['scenario','record','event','station','baseline_scale','candidate_raw_scale','pga_m_s2','research_gate']);w.writerows(rows)
with (out/'fit_spectra.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['scenario','T_s','target_m_s2','fitted_mean_m_s2','relative_error']);w.writerows(spectra_rows)
(out/'receipt.json').write_text(json.dumps({'source_archive_manifest':digest((root/'manifest.json').read_bytes()),'baseline_reconstruction_max_rel_to_target':err,'spectral_column':col,'column_scaled':is_scaled,'results':scenarios},indent=2))
