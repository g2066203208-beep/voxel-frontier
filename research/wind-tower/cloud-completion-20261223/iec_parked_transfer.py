"""Transfer new 8-degree upward-flow parked representative runs and their exact BTS.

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
import math, struct

def rotor(p,identity):
    txt=(p/'DTU_10MW_RWT.out').read_text().splitlines()
    i=next(i for i,l in enumerate(txt) if l.split()[:1]==['Time'])
    keys=txt[i].split();units=txt[i+1].split();d=np.loadtxt(txt[i+2:])
    keys6=['RtAero'+k+a+'i' for k in 'FM' for a in 'xyz']
    idx=[keys.index(k) for k in keys6]
    assert [units[j] for j in idx]==['(N)']*3+['(N-m)']*3
    t=d[:,0];assert len(t)==12001 and np.max(abs(t-(100+np.arange(12001)*.05)))<1e-7
    assert np.isfinite(d).all()
    for name,val in [('NacYaw',identity['yaw_deg']),('Azimuth',30),('RotSpeed',0),('BldPitch1',90),('BldPitch2',90),('BldPitch3',90)]:assert np.max(abs(d[:,keys.index(name)]-val))<.05
    # Use packed binary where available; compare independently against native text.
    raw=(p/'DTU_10MW_RWT.outb').read_bytes()
    kind=struct.unpack_from('<h',raw)[0]
    if kind==4:
        kind,width,n,nt,t0,dt=struct.unpack_from('<hhiidd',raw);start=28
    elif kind==2:
        n,nt,t0,dt=struct.unpack_from('<iidd',raw,2);width=10;start=26
    else: raise ValueError(('unsupported native output binary format',kind))
    assert nt==12001 and abs(t0-100)<1e-8 and abs(dt-.05)<1e-8
    sc,shift=np.frombuffer(raw,dtype='<f4',count=2*n,offset=start).reshape(2,n).astype(float)
    off=start+8*n;length=struct.unpack_from('<i',raw,off)[0]
    assert b'v3.5.3' in raw[off+4:off+4+length]
    off+=4+length
    h=np.frombuffer(raw,dtype='S%d'%width,count=2*(n+1),offset=off).reshape(2,n+1)
    names,un=[[x.decode().strip() for x in row] for row in h]
    assert names[0]=='Time'
    ix=np.array([names.index(k) for k in keys6]);assert [un[j] for j in ix]==['(N)']*3+['(N-m)']*3
    pack=np.frombuffer(raw,dtype='<i2',offset=off+2*(n+1)*width).reshape(nt,n)
    ci=ix-1
    assert np.all(sc[ci]!=0)
    v=(pack[:,ci].astype(float)-shift[ci])/sc[ci]
    delta=np.max(abs(v-d[:,idx]),axis=0)/np.maximum(1,np.max(abs(v),axis=0))
    assert np.max(delta)<.002,delta
    assert np.isfinite(v).all()
    # Inertial (x,y,z) -> historical right-handed FE (y,z,x).
    F=v[:-1,[1,2,0]];M=v[:-1,[4,5,3]]
    yaw=math.radians(identity['yaw_deg']);overhang=-7.1*math.cos(math.radians(5))
    hub=np.array([overhang*math.sin(yaw),158+2.75+7.1*math.sin(math.radians(5)),overhang*math.cos(yaw)])
    rp=np.array([0.,160.,0.])
    mq=M+np.cross(hub-rp,F)
    assert np.max(abs(M+np.cross(hub,F)-mq-np.cross(rp,F)))<1e-5
    return F,M,mq,hub,delta.tolist()

# Reuse validated transfer except for the explicitly varied rotor yaw.
tx.rotor=rotor


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    case=P(sys.argv[1]);ev=P(sys.argv[2]);source=P(sys.argv[3]);basis=P(sys.argv[4]);out=P(sys.argv[5]);speed=int(sys.argv[6])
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
    assert meta['yaw_deg']=={40:20,50:8}[speed] and meta['inflow_uptilt_deg']==8
    pre=tx.readj(ev/'BTS_preflight.json')
    assert pre['bts_sha256']==before and abs(pre['angle_deg']-8)<1.
    native=tx.readj(ev/'report.json')
    vv=native['metrics']
    native_angle=math.degrees(math.atan2(vv['Wind1VelZ']['mean'],math.hypot(vv['Wind1VelX']['mean'],vv['Wind1VelY']['mean'])))
    assert abs(native_angle-8)<1.,native_angle
    iw=case/'DTU_10MW_InflowWind.dat'
    a=re.findall(r'(?m)^\s*"([^"]+)"[ \t]+FileName_BTS(?=[ \t]|$)',iw.read_text())
    assert a==['ewm.bts'],a
    ad=case/'Rotor/DTU_10MW_RWT_AeroDyn15.dat'
    assert re.search(r'(?mi)^\s*False[ \t]+TwrAero(?=[ \t]|$)',ad.read_text())
    for fn,digest in meta['modified_inputs'].items():
        f=case/fn
        if not f.exists(): f=case/'Rotor'/fn
        assert sha(f)==sha(ev/fn)==digest
    for n in ('DTU_10MW_RWT.out','DTU_10MW_RWT.outb'):
        assert sha(case/n)==sha(ev/n)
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
    rep['scope']='Supplementary positive-yaw parked case at 8 degree upflow; synchronized 150-channel one-way external loads, fixed nominal RNA offset; stationary tower cross-flow drag excludes axial skin friction; not complete DLC certification or Abaqus response.'
    rep['yaw_deg']=meta['yaw_deg']
    rep['inflow_uptilt_deg']=meta['inflow_uptilt_deg']
    rep['native_mean_flow_angle_deg']=native_angle
    rep['BTS_preflight']=pre
    rep['external_section_history']='Raw concurrent loads before the 10 s Abaqus loading ramp; mapped NPZ includes ramp.'
    rep['source_run_id']=os.environ.get('GITHUB_RUN_ID')
    rep['raw_openfast_report']=native
    # Exact samples used in tower integration, sufficient to reproduce every distributed load
    # without downloading the large whole-grid BTS artifact.
    z,v,dup=src.read(case/'ewm.bts',after)
    np.savez_compressed(out/'tower_wind_centerline.npz',height_m=z,velocity_uv_mps=v,time_s=t+100,source_bts_sha256=after)
    rep['tower_wind_centerline_sha256']=sha(out/'tower_wind_centerline.npz')
    # Full tower force and moment accounting; fixed nominal RNA position, no wind-structure feedback.
    rep['raw_BTS_artifact_name']=f'iec-ewm-{speed}-full-BTS'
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
    fig.suptitle(f'{speed} m/s EWM, yaw {meta["yaw_deg"]} deg, upflow 8 deg')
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
