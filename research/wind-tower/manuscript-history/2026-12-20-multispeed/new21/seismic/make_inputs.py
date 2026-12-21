"""Derive SI bidirectional acceleration histories from immutable paired archive.
Usage: python make_inputs.py path/to/higher-seismic-candidate-INPs.zip path/to/2026-12-18-followup/spec
"""
from pathlib import Path
import csv,sys,zipfile,json,hashlib
import numpy as np
dst=Path(__file__).resolve().parent
sys.path.insert(0,str(dst.parents[1]))
import bf8_pair as old
inputs=dst.parents[2]/'2026-12-19-advisor-scope/loads'
def digest(b):return hashlib.sha256(b).hexdigest()
def load(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def check_files(spec):
    checks=json.loads((inputs/'checks.json').read_bytes())['source_sha256']
    for f in ('site.csv','anchors.csv','raw_spectra.csv','targets.csv'):
        assert digest((spec/f).read_bytes())==checks['2026-12-18-followup/spec/'+f],f
def read_ground(z,r):
    raw=old.get_amplitudes(z,r)
    vs=[raw[k] for k in ('EQ_X_EAST_SI','EQ_Z_MINUS_NORTH_SI')]
    t=vs[0][:,0]
    assert len(t)==old.EQ_LENGTH[r['case']] and np.max(abs(t-np.arange(len(t))*.005))<1e-9
    assert np.array_equal(t,vs[1][:,0])
    assert abs(r['original_scale']*r['ratio_from_original_deck']-r['candidate_raw_scale'])<1e-11
    return t,np.column_stack([x[:,1] for x in vs])
def main(zpath,spec):
    check_files(spec)
    assert digest(zpath.read_bytes())==old.ARCHIVE
    an={(r['scenario'],r['eq']):r for r in load(spec/'anchors.csv') if r['branch']=='CD'}
    i7={r['scenario']:r for r in load(inputs/'I7_levels.csv') if r['case']=='EQ07'}
    out=[]
    with zipfile.ZipFile(zpath) as z:
        items={r['case']:r for r in json.loads(z.read('receipt.json'))['records'] if r['scenario']=='K4_CAP5'}
        for mode,eq in [('I7R','EQ07'),('I7D','EQ01'),('I7D','EQ07'),('I7F','EQ07')]:
            r=items[eq]
            t,a=read_ground(z,r)
            ar=an[mode,eq]
            scale=float(ar['raw_scale'])
            multiplier=scale/r['candidate_raw_scale']
            assert .5<=scale<=5 and abs(multiplier-float(ar['K4_multiplier']))<1e-12
            values=a*multiplier
            pga=np.abs(values).max(axis=0)
            if eq=='EQ07':
                assert np.max(abs(pga-[float(i7[mode][k]) for k in ['PGA_X_ms2','PGA_Z_ms2']]))<1e-10
            f=dst/f'{mode}_{eq}.csv'
            np.savetxt(f,np.column_stack([t,values]),fmt=['%.3f','%.16e','%.16e'],delimiter=',',header='time_s,ax_ms2,az_ms2',comments='')
            verify=np.loadtxt(f,delimiter=',',skiprows=1)
            assert np.array_equal(verify[:,0],t) and np.array_equal(verify[:,1:],values)
            out.append(dict(scenario=mode,eq=eq,n=len(t),time_end_s=t[-1],sample_s=.005,
                         k4_inp_sha256=r['new_inp_sha256'],k4_raw_scale=r['candidate_raw_scale'],
                         k4_multiplier=multiplier,raw_scale=scale,output=f.name,
                         sha256=digest(f.read_bytes()),PGA_X_ms2=pga[0],PGA_Z_ms2=pga[1],
                         first_ms2=values[0].tolist(),last_ms2=values[-1].tolist()))
            print(f.name,len(t),multiplier,pga,values[0],values[-1])
    (dst/'inputs.json').write_text(json.dumps(dict(archive_sha256=old.ARCHIVE,axes='X east, Z south (minus north), m/s^2, event clock from 0',inputs=out),indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
