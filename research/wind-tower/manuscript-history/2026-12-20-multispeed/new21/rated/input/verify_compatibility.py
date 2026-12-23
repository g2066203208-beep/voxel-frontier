"""Verify historical load identities, signed output mapping, and limits of the retained history slices."""
from pathlib import Path
import json,hashlib,csv,sys,numpy as np
root=Path(__file__).resolve().parent
job=root.parents[2]
evidence=job.parent/'2026-12-19-advisor-scope'
def read(f):return json.loads(f.read_bytes())
def gitsha(f):
    b=f.read_bytes()
    return hashlib.sha1(b'blob '+str(len(b)).encode()+bytes([0])+b).hexdigest()
def main(d,work):
    old=read(root/'archive_audit.json')
    cfg=read(root/'r47b_configuration.json')
    prev=read(evidence/'wind_readback/r47b_sources.json')['artifacts']['NTM']['member_digests']
    assert gitsha(root/'NTM114.inp')=='66d0c77b701d7780eb433721f9d61ac403c7dcfb'
    assert gitsha(root/'archive_audit.json')=='b5f411bff29711b740c67b459d2891b45506c6ce'
    assert cfg['source_sha256']==prev['run_config.json'] and cfg['TwrAero'] is False
    assert [old[k] for k in ['nz','ny','ntwr','nt','dt']]==[51,51,16,14000,.05]
    oldinp=(root/'NTM114.inp').read_text('utf8').splitlines()
    assert old['config']['fields']['RandSeed1']=='20261124'
    assert old['config']['fields']['IEC_WindType']=='"NTM"'
    stats=next(row for row in csv.DictReader((d/'sources/tower-drag/statistics.csv').open()) if row['key']=='native-full-11.4-NTM')
    assert stats['BTS_sha256']==old['BTS_sha256']==cfg['wind_sha256']
    table={}
    for speed in ['9.343881','11.4','15','19.20214','24']:
        key='native-full-'+speed+'-NTM'
        if speed!='11.4':
            path=(d if speed in ['9.343881','19.20214'] else work)/key
            config=read(path/'input.json')
            case=(path/'case.inp').read_text('utf8').splitlines()
            assert len(case)==len(oldinp)
            delta=[i+1 for i,(a,b) in enumerate(zip(oldinp,case)) if a!=b]
            assert delta==[40] and case[39].split()[0]==speed and case[39].split()[1:]==oldinp[39].split()[1:]
            assert config['solver_sha256']==cfg['exe_sha256'] and config['controller_sha256']==cfg['controller_sha256']
            for fi in ['DTU_10MW_RWT.fst','Rotor/DTU_10MW_RWT_AeroDyn15.dat']:
                assert config['inputs'][fi]==prev['case/'+fi]
            assert read(path/'wind.json')['bts_sha256']==read(path/'fast.json')['bts_sha256']==read(path/'tower.json')['bts_sha256']
        npz=(d/'bf8/full/npz' if speed in ['9.343881','19.20214'] else work)/(key+'.npz')
        with np.load(npz,allow_pickle=False) as archive:
            if not table:names=archive['names']
            assert np.array_equal(archive['names'],names) and archive['values'].shape==(150,12000)
            assert np.array_equal(archive['time_s'],np.arange(12000)*.05)
        table[speed]=dict(changed_input_lines=[] if speed=='11.4' else delta,
            source_sha256=hashlib.sha256(npz.read_bytes()).hexdigest())
    legacy=read(root/'legacy_windows.json')
    high={r['tag']:r for r in csv.DictReader((evidence/'global/data/native_check.csv').open())}
    for k in legacy:
        r=legacy[k]
        assert r['odb']==high[k]['odb_sha256'] and r['inp']==high[k]['inp_sha256']
        assert r['used']==111 and high[k]['samples']=='22001' and float(high[k]['last_s'])==110.
        assert r['end']==(600. if k.endswith('100') else 110.)
    audit=dict(stored_BTS_sha256=old['BTS_sha256'],raw_rated_BTS_reopened=False,
         paired_wind_identity='archived hash agreement (TurbSim audit / OpenFAST configuration / tower table)',
         common_seed=20261124,openfast_binary=cfg['exe_sha256'],rosco_binary=cfg['controller_sha256'],
         same_fst=prev['case/DTU_10MW_RWT.fst'],same_aerodyn=prev['case/Rotor/DTU_10MW_RWT_AeroDyn15.dat'],
         samples=12000,dt_s=.05,channels=150,cases=table,legacy_export_range_s=[0,110],legacy_export_n=22001)
    (root/'compatibility.json').write_text(json.dumps(audit,indent=2)+'\n',encoding='utf8')
    print('Verified',len(table),'same-method load files and',len(legacy),'historical windows')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
