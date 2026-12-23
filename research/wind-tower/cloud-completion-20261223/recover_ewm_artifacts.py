"""Recover completed native EWM runs from their immutable GitHub Actions artifacts.

Keeps the whole new BTS in a run artifact; permanently preserves the exact tower
velocity samples, full native rotor outputs, 150 load histories and identities.
This is a one-way load candidate, not an Abaqus structural solve.
"""
from pathlib import Path as P
import hashlib, importlib.util, json, os, re, sys, zipfile, shutil
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import ewm_transfer as tx

def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
ARTIFACTS={
    40:{'bts':(17620752720,'dd3b220c634009b337c12875ecd4ec83c5431fdc412455719ed2d46bee7f1601'),
        'native':(17621511018,'62d160a0b8bcb283c0db4bf8bd0558ff16a12602f2ff4099ab59692b7447948b')},
    50:{'bts':(17620413358,'8f7979584c88495554eb89f3629f8b3d99942d2df2b004538c18bbda02ef05bb'),
        'native':(17620382323,'32a8590362041e12a3c6d0d219eda15d6671aff94aa686b455c64f635834ab38')}}
def download_artifact(speed,kind,root):
    import requests,time
    ident,expect=ARTIFACTS[speed][kind]
    url=f'https://api.github.com/repos/{os.environ["GITHUB_REPOSITORY"]}/actions/artifacts/{ident}/zip'
    zpath=root/(kind+'.zip')
    for i in range(3):
        try:
            with requests.get(url,headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Accept':'application/vnd.github+json'},stream=True,timeout=(20,180)) as r:
                r.raise_for_status()
                with zpath.open('wb') as f:
                    for chunk in r.iter_content(1024*1024): f.write(chunk)
            assert sha(zpath)==expect,('archive hash mismatch',ident,sha(zpath),expect)
            break
        except Exception as e:
            if i==2:raise
            print('Artifact retry',ident,type(e).__name__,flush=True);time.sleep(2)
    dest=root/kind;dest.mkdir()
    with zipfile.ZipFile(zpath) as z:
        assert all((dest/n).resolve().is_relative_to(dest.resolve()) for n in z.namelist())
        assert z.testzip() is None
        z.extractall(dest)
    zpath.unlink()
    return dest,{'artifact_id':ident,'archive_sha256':expect}
def main():
    source=P(sys.argv[1]);basis=P(sys.argv[2]);out=P(sys.argv[3]);speed=int(sys.argv[4])
    work=P('recovery-input')/str(speed);work.mkdir(parents=True,exist_ok=False)
    bts,rb=download_artifact(speed,'bts',work)
    native,rn=download_artifact(speed,'native',work)
    receipts={'bts':rb,'native':rn}
    fs=list(bts.rglob('ewm.bts'));ms=list(native.rglob('input_identity.json'))
    assert len(fs)==len(ms)==1,(fs,ms)
    case=fs[0].parent;ev=ms[0].parent
    print('Recovered exact source',speed,case,ev,flush=True)
    assert speed in (40,50)
    out.mkdir(parents=True,exist_ok=False)
    # Hash before and after the actual new native solver; no old wind/rotor file admitted.
    h=tx.readj(ev/'bts_hash.json')
    if isinstance(h,list):assert len(h)==1;h=h[0]
    before=h['Hash'].lower()
    after=sha(case/'ewm.bts')
    assert before==after and re.fullmatch('[0-9a-f]{64}',after)
    assert 'TurbSim terminated normally' in (ev/'turbsim.log').read_text(errors='replace')
    assert 'OpenFAST terminated normally' in (ev/'openfast.log').read_text(errors='replace')
    meta=tx.readj(ev/'input_identity.json')
    assert meta['mean_hub_mps']==speed
    assert meta['model']=={40:'1EWM1',50:'1EWM50'}[speed]
    iw=ev/'DTU_10MW_InflowWind.dat'
    a=re.findall(r'(?m)^\s*"([^"]+)"[ \t]+FileName_BTS(?=[ \t]|$)',iw.read_text())
    assert a==['ewm.bts'],a
    ad=ev/'DTU_10MW_RWT_AeroDyn15.dat'
    assert re.search(r'(?mi)^\s*False[ \t]+TwrAero(?=[ \t]|$)',ad.read_text())
    for fn,digest in meta['modified_inputs'].items():
        assert sha(ev/fn)==digest,(fn,'modified input mismatch')
    for n in ('DTU_10MW_RWT.out','DTU_10MW_RWT.outb'):
        assert (ev/n).is_file()
    # A hard link is only a local convenience; original BTS bytes never change.
    os.link(case/'ewm.bts',ev/'ewm.bts')
    # Use the already verified geometric integration and nominal hub offset convention.
    gfile=out/'geometry.csv';gfile.write_bytes(tx.stable_source(source/'geometry.csv','4d70f6399cfc7c8cf59ceff4d525fc82e3e372de8f04201b7207511c9367188a'))
    sfile=out/'calculate_tower_drag.py';sfile.write_bytes(tx.stable_source(source/'calculate_tower_drag.py','ace2e7446090b518beaa9b6b2654314f60b3e84f189cdd23cc2f506cc498e870'))
    spec=importlib.util.spec_from_file_location('drag',sfile)
    src=importlib.util.module_from_spec(spec);spec.loader.exec_module(src);src.selftest()
    g,lo,hi=tx.geometry(gfile)
    assert sha(basis)=='28606531f7d696a1f1f48c19211c3f882746565ce1de49b23f0fbd3343d96873'
    with np.load(basis,allow_pickle=False) as q:names=q['names']
    def exact_new_bts(p,unused):
        assert sha(p/'ewm.bts')==before==after
        return after,dict(bts_sha256_before_openfast=before,bts_sha256_after_openfast=after,
            full_field_bytes=(p/'ewm.bts').stat().st_size,openfast_rerun=True,
            same_run_verified=True,source='fresh TurbSim and OpenFAST within same isolated job; no old rotor data used')
    tx.restore_bts=exact_new_bts
    native=tx.readj(ev/'report.json')
    rep,t,F,M=tx.calculate(ev,None,src,g,lo,hi,names,out,speed,native)
    rep['scope']='New synchronized one-way 150-channel external load candidate; rotor-only native OpenFAST response and separate stationary tower drag, no double counting; no native Abaqus result or complete design-load-case certification.'
    rep['source_run_id']='51225794247'
    rep['recovery_run_id']=os.environ.get('GITHUB_RUN_ID')
    rep['new_solver_calls_in_recovery']=0
    rep['archive_receipts']=receipts
    rep['external_section_history']='Raw concurrent loads before the 10 s Abaqus loading ramp; mapped NPZ includes ramp.'
    rep['raw_openfast_report']=native
    # Exact samples used in tower integration, sufficient to reproduce every distributed load
    # without downloading the large whole-grid BTS artifact.
    z,v,dup=src.read(case/'ewm.bts',after)
    np.savez_compressed(out/'tower_wind_centerline.npz',height_m=z,velocity_uv_mps=v,time_s=t+100,source_bts_sha256=after)
    rep['tower_wind_centerline_sha256']=sha(out/'tower_wind_centerline.npz')
    # Full tower force and moment accounting; fixed nominal RNA position, no wind-structure feedback.
    rep['raw_BTS_artifact_name']=f'ewm-{speed}-full-BTS'
    rep['input_identity_sha256']=sha(ev/'input_identity.json')
    rep['source_evidence_sha256']={p.name:sha(p) for p in ev.iterdir() if p.is_file() and p.name!='ewm.bts'}
    tx.writej(out/f'EWM_{speed}_report.json',rep)
    fig,ax=plt.subplots(2,1,figsize=(9,5.5),sharex=True,layout='constrained')
    ax[0].plot(t,np.linalg.norm(F[:,[0,2]],axis=1)/1e3,lw=.65)
    ax[1].plot(t,np.linalg.norm(M[:,[0,2]],axis=1)/1e6,lw=.65)
    ax[0].set_ylabel('External horizontal force (kN)')
    ax[1].set_ylabel('External horizontal moment (MN m)')
    ax[1].set_xlabel('Time after 100 s warm-up (s)')
    for a in ax:a.grid(alpha=.2)
    fig.suptitle(f'{speed} m/s EWM: concurrent actions about 112 m')
    fig.savefig(out/f'EWM_{speed}_112m_external.png',dpi=180)
    # Compact permanent bundle, with solver raw logs/OUT/OUTB, input and exact tower samples.
    # The full grid is separately uploaded as an artifact; it is not duplicated in git history.
    bundle=out/f'EWM_{speed}_native_and_tower_evidence.zip'
    with zipfile.ZipFile(bundle,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as w:
        for f in sorted(ev.iterdir()):
            if f.is_file() and f.name!='ewm.bts':w.write(f,'native/'+f.name)
        for f in [gfile,sfile,out/'tower_wind_centerline.npz']:
            w.write(f,'tower/'+f.name)
    with zipfile.ZipFile(bundle) as w:
        assert w.testzip() is None
        for n,d in rep['source_evidence_sha256'].items():
            assert hashlib.sha256(w.read('native/'+n)).hexdigest()==d
        assert hashlib.sha256(w.read('tower/tower_wind_centerline.npz')).hexdigest()==rep['tower_wind_centerline_sha256']
    rep['native_and_tower_evidence_zip_sha256']=sha(bundle)
    tx.writej(out/f'EWM_{speed}_report.json',rep)
    # Keep durable result files only; the centerline and geometry are in the verified ZIP.
    for f in [gfile,sfile,out/'tower_wind_centerline.npz']:f.unlink()
    (ev/'ewm.bts').unlink()
    print(json.dumps(rep,ensure_ascii=False,indent=2),flush=True)

if __name__=='__main__':main()
