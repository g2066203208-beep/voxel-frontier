"""Rebuild the already archived 11.4 m/s operating NTM load vector. No new solver jobs.
python -B make_rated.py paired_data_directory higher-seismic-candidate-INPs.zip output_directory
"""
from pathlib import Path as P
import json,hashlib,sys,os,zipfile
here=P(__file__).resolve().parent
job=here.parents[2]
sys.path.insert(0,str(job))
import transfer as tx
import numpy as np
def main(d,eq,dest):
    name='native-full-11.4-NTM'
    old=job.parent/'2026-12-19-advisor-scope/wind_readback'
    zipout=old/'archives/r47b-NTM-outputs.zip'
    tower=d/'sources/tower-drag/timeseries'/(name+'_endpoint_loads.npz')
    simple=job.parents[1]/'simplified-study/2026-12-03/inputs/simple_modes.npz'
    assert tx.sha(simple)==tx.ROM['inputs/simple_modes.npz']
    assert tx.sha(eq)==tx.ARCHIVE and tx.sha(tower)==tx.TOWER['11.4-NTM']
    with np.load(simple,allow_pickle=False) as z:names=z['names']
    with zipfile.ZipFile(zipout) as z:raw=z.read('case/DTU_10MW_RWT.outb')
    assert hashlib.sha256(raw).hexdigest()==tx.RATED['NTM']
    values,qa=tx.transfer(raw,tower,names)
    assert values.shape==(150,12000)
    with zipfile.ZipFile(eq) as z:
        rec=next(v for v in json.loads(z.read('receipt.json'))['records'] if v['scenario']=='K4_CAP5' and v['case']=='NTM_EQ04')
        ref=tx.archived_wind(z,rec,names)
    dif=np.max(abs(ref-values),axis=1)
    norm=dif/np.max(abs(ref),axis=1)
    assert norm.max()<1.e-10
    file=dest/(name+'.npz')
    if not file.is_file():
        pending=dest/(name+'.pending.npz')
        np.savez_compressed(pending,names=names,time_s=tx.TIME,values=values,speed_mps=11.4,turbulence='NTM')
        pending.rename(file)
    with np.load(file,allow_pickle=False) as z:
        assert np.array_equal(z['names'],names) and np.array_equal(z['values'],values) and np.array_equal(z['time_s'],tx.TIME)
        assert float(z['speed_mps'])==11.4 and str(z['turbulence'])=='NTM'
    qa.update(fingerprint_npz=tx.sha(file),source_archive=tx.sha(zipout),source_tower=tx.sha(tower),
        source_outb=tx.RATED['NTM'],reference_inp=rec['new_inp_sha256'],rpm_source='R47B',
        input_label=name,structural_time_s=[0.,599.95],source_time_s=[100.,699.95],dt_s=.05,channels=150,samples=12000,
        tower_maxdiff_N=dif[:144].max(),rotor_Fmaxdiff_N=dif[144:147].max(),rotor_Mmaxdiff_Nm=dif[147:].max(),
        max_normalized_diff=norm.max(),solver_invoked=False,transfer_script=tx.sha(job/'transfer.py'))
    (here/'rated.json').write_text(json.dumps(qa,indent=2)+'\n',encoding='utf8')
    print(file,tx.sha(file),norm.max(),flush=True)
if __name__=='__main__':main(*map(P,sys.argv[1:]))
