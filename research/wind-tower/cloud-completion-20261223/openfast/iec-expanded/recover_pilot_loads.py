"""Recover two completed native pilot solves without running TurbSim or OpenFAST.
Recheck archived hashes, canonicalize only line endings of the two pinned tower
sources, rerun output decoding and distributed-load integration, retain evidence.
"""
from pathlib import Path as P
import os,sys,hashlib,json,shutil,zipfile
import numpy as np

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def dump(p,x):p.write_text(json.dumps(x,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def stable(src,dest,expected):
    b=src.read_bytes()
    for q in (b,b.replace(b'\r\n',b'\n'),b.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')):
        if hashlib.sha256(q).hexdigest()==expected:
            dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(q)
            return dict(source_sha256=hashlib.sha256(b).hexdigest(),canonical_sha256=expected,changed=b!=q)
    raise ValueError(('pinned source has non-line-ending differences',str(src),hashlib.sha256(b).hexdigest(),expected))

def stage(source,data):
    s=source/'public/thesis-studio/wind-figures/tower-drag'
    d=data/'analysis/tower/source/tower-drag'
    return {n:stable(s/n,d/n,h) for n,h in (
        ('calculate_tower_drag.py','ace2e7446090b518beaa9b6b2654314f60b3e84f189cdd23cc2f506cc498e870'),
        ('geometry.csv','4d70f6399cfc7c8cf59ceff4d525fc82e3e372de8f04201b7207511c9367188a'))}

def run(source,method,data,diagnostic,windfolder,work,out,caseid):
    source,method,data,diagnostic,windfolder,work,out=(p.resolve() for p in (source,method,data,diagnostic,windfolder,work,out))
    expected={
      'U10_NTM_S01':('NTM','4856b4d91f072b6b81c511aec0d5e5041ef732a9047ae090ae74797a4adb7040','ae7008436cd142798c6709433820632a5c6617fdd9356111b649668f8afb4100'),
      'U10_1ETM_S01':('1ETM','3e226f4fa01eed818523b7ab358dafe6aac9f51d60860105a1394b5c2d90fb60','9bde29b05c21c647ebf9cdb871fc0861b1f66268a7aa3eefee78c4cff155dfcf')}
    model,bhash,ohash=expected[caseid];key='native-full-10-'+model
    identity=stage(source,data);print('Pinned source checks',json.dumps(identity),flush=True)
    sys.path[:0]=[str(method),str(method/'new21/wind')]
    import native
    import transfer_new_wind as transfer
    work.mkdir(exist_ok=False);w=work/key;w.mkdir();case=w/'case';case.mkdir()
    def find(root,name):
        ff=[p for p in root.rglob(name) if p.is_file()]
        assert len(ff)==1,(name,ff);return ff[0]
    for name in ('case.inp','case.sum','input.json','wind.json','fast.json','BTS_preflight.json','TurbSim.log','openfast.log'):
        shutil.copyfile(find(diagnostic,name),w/name)
    bts=w/'case.bts';outb=case/'DTU_10MW_RWT.outb'
    shutil.copyfile(find(windfolder,'case.bts'),bts)
    shutil.copyfile(find(diagnostic,outb.name),outb)
    assert sha(bts)==bhash and sha(outb)==ohash
    os.link(bts,case/'new_wind.bts')
    orig=json.loads((w/'fast.json').read_text());wind=json.loads((w/'wind.json').read_text());pre=json.loads((w/'BTS_preflight.json').read_text())
    assert orig['outb_sha256']==ohash and orig['bts_sha256']==bhash==wind['bts_sha256']==pre['bts_sha256']
    assert orig['log_sha256']==sha(w/'openfast.log') and wind['input_sha256']==sha(w/'case.inp')
    assert pre['research_preflight_pass'] and orig['samples']==12001
    assert 'TurbSim terminated normally' in (w/'TurbSim.log').read_text(errors='replace')
    assert 'OpenFAST terminated normally' in (w/'openfast.log').read_text(errors='replace')
    shutil.copyfile(w/'fast.json',w/'fast_original.json')
    os.chdir(work);native.audit(key)
    new=json.loads((w/'fast.json').read_text())
    for k in ('key','outb_sha256','bts_sha256','log_sha256','samples','channels','first_s','dt_s'):
        assert orig[k]==new[k],k
    transfer.compute(data,work,key)
    t=json.loads((w/'transfer.json').read_text())
    load=work/(key+'.npz')
    assert t['loads_sha256']==sha(load) and t['bts_sha256']==bhash and t['outb_sha256']==ohash
    assert t['name_count']==150 and t['time_count']==12000
    with np.load(load,allow_pickle=False) as q:
        assert q['values'].shape==(150,12000) and np.isfinite(q['values']).all()
    z,v,dup=transfer.drag.load_functions().read(bts,bhash)
    out.mkdir(exist_ok=False)
    np.savez_compressed(w/'tower_wind_centerline.npz',height_m=z,velocity_uv_mps=v,
                        time_s=np.arange(12000)*.05+100,source_bts_sha256=bhash)
    shutil.copyfile(load,out/'loads.npz')
    rec=dict(case_id=caseid,source_run_id=os.environ['GITHUB_RUN_ID'],native_source_run_id='51282257976',
        state='VERIFIED_TRANSFER',native_solver_rerun=False,turbsim_rerun=False,source_normalization=identity,
        native_output_sha256=ohash,BTS_preflight=pre,transfer=t,mapped_npz_sha256=sha(load),
        original_csv_sha256=orig['csv_sha256'],decoded_csv_sha256=new['csv_sha256'],
        controller_state='CONDITIONAL_CONTINUOUS_GENERATION' if t['controller']['power_nonpositive_count']==0 else 'REVIEW_NONPOSITIVE_POWER',
        scope='Recovered original 10 m/s native result; exact BTS and OUTB verified; only decoding and load conversion rerun.')
    members={'loads.npz':load}
    for p in w.rglob('*'):
        if p.is_file() and p.suffix.lower() not in ('.bts','.twr','.hh'):
            members['native/'+p.relative_to(w).as_posix()]=p
    rec['member_sha256']={k:sha(v) for k,v in members.items()}
    with zipfile.ZipFile(out/'native_evidence.zip','x',zipfile.ZIP_DEFLATED,compresslevel=3) as q:
        for k,p in members.items():q.write(p,k)
    with zipfile.ZipFile(out/'native_evidence.zip') as q:
        assert q.testzip() is None
        for k,h in rec['member_sha256'].items():
            with q.open(k) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h
    rec['evidence_zip_sha256']=sha(out/'native_evidence.zip')
    dump(out/'report.json',rec)
    print('RECOVERED WITHOUT SOLVER RERUN',caseid,rec['mapped_npz_sha256'],flush=True)
if __name__=='__main__':
    run(*map(P,sys.argv[1:8]),sys.argv[8])
