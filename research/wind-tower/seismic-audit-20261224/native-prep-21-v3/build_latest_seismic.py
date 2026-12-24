"""Build the latest 21 ESM pairs / 63 earthquake inputs / 126 two-model native candidates.
Only input preparation. No solver call and no release of the seismic HOLD.
Reuse immutable archived ASC pairs; fetch only missing latest records from their exact public source.
"""
from pathlib import Path as P
import argparse, csv, hashlib, io, json, re, shutil, zipfile, sys, concurrent.futures
import numpy as np
from scipy.linalg import expm
from scipy.signal import lfilter, lsim
import requests
import prepare_native as pn
import prepare_output_v2 as ov

G=9.80665
DT=.005
SCENARIOS={'I6F':(.18,.04,.35),'I7F':(.35,.08,.35),'I8F':(.70,.16,.35),
           'I6D':(.05*G,.12,.35),'I7D':(.10*G,.23,.35),'I8D':(.20*G,.45,.35),
           'I6R':(1.25,.28,.40),'I7R':(2.20,.50,.40),'I8R':(4.,.90,.40)}
ORDER=['I8R','I7R','I6R','I8D','I7D','I6D','I8F','I7F','I6F']
def sha(b):return hashlib.sha256(b).hexdigest()
def fsha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def dump(p,x):p.write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')
def table(p,rows):
    assert rows
    with p.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def readcsv(p,delim=','):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f,delimiter=delim))
def parse(raw):
    h={};a=[]
    for line in raw.decode('utf-8','strict').splitlines():
        if ':' in line:
            k,v=line.split(':',1);h[k.strip()]=v.strip()
        elif line.strip():
            a.extend(float(x) for x in line.split())
    a=np.array(a,float)/100.
    assert h['UNITS']=='cm/s^2' and h['DATA_TYPE']=='ACCELERATION'
    assert len(a)==int(h['NDATA']) and np.isfinite(a).all()
    return h,a
def psa_series(a,T,dt=DT,damping=.05):
    # Exact linear-input integration. Cayley-Hamilton yields a second-order
    # recurrence for the output. Zero initial displacement and velocity.
    # pad two periods as in original archived spectral computation.
    n=int(np.ceil(2*T/dt))
    aa=np.pad(a,((0,n),(0,0)))
    w=2*np.pi/T;A=np.array([[0.,1.],[-w*w,-2*damping*w]])
    M=np.zeros((4,4));M[:2,:2]=A*dt;M[:2,2]=[0.,-dt];M[2,3]=1.
    E=expm(M);F=E[:2,:2];b1=E[:2,3];b0=E[:2,2]-b1
    force=np.zeros((len(aa),aa.shape[1],2));force[1:]=aa[:-1,:,None]*b0+aa[1:,:,None]*b1
    tr=np.trace(F);de=np.linalg.det(F)
    y=force[:,:,0].copy()
    y[1:]+=force[:-1]@(F-tr*np.eye(2))[0,:]
    return lfilter([w*w],[1.,-tr,de],y,axis=0)
def spectra(a,periods):
    out=[];angles=np.deg2rad(np.arange(180));q=np.c_[np.cos(angles),np.sin(angles)]
    for T in periods:
        u=psa_series(a,T);pk=[]
        for i in range(0,180,20):pk.extend(np.max(abs(u@q[i:i+20].T),axis=0))
        out.append(np.r_[np.max(abs(u),axis=0),np.median(pk)])
    return np.array(out)
def selftest():
    a=np.random.default_rng(52).normal(size=(1200,2));a[0]=[.3,-.4]
    for T in [.3420791571169569,1.7405228530650605,6.703760809814306]:
        w=2*np.pi/T;pad=int(np.ceil(2*T/DT));t=np.arange(len(a)+pad)*DT
        z=psa_series(a,T)
        for i in (0,1):
            ref=lsim(([[0,1],[-w*w,-.1*w]],[[0],[-1]],[[1,0]],[[0]]),np.pad(a[:,i],(0,pad)),t)[1]*w*w
            assert np.max(abs(z[:,i]-ref))<1e-8
    print('Exact linear-input PSA numerical self-test passed',flush=True)
def target(T,alpha,tg,kind):
    if T<=tg:y=1.
    elif T<=5*tg:y=(tg/T)**.9
    elif T<=6:y=5**(-.9)-.02*(T-5*tg)
    elif kind=='GB50191_REFERENCE':y=max(.12,5**(-.9)-.02*(T-5*tg))
    else:y=(5**(-.9)-.02*(6-5*tg))*(6/T)**(1 if kind=='T_MINUS_1' else 2)
    return y*alpha*G
def amp(name,t,a):
    s=io.StringIO();s.write('*Amplitude, name='+name+', time=STEP TIME\n')
    np.savetxt(s,np.c_[t,a],fmt=['%.3f','%.16e'],delimiter=',')
    return s.getvalue().encode('ascii')
def meta_key(x):
    return '.'.join(x[k] for k in ('esm_event_id','network_code','station_code','location_code','channel_code','processing_type'))
def duration(x):
    v=np.linalg.norm(x,axis=1);sq=v*v;cs=np.cumsum(np.r_[0.,(sq[1:]+sq[:-1])*DT/2]);t=np.arange(len(v))*DT
    assert cs[-1]>0
    ta=np.interp([.05*cs[-1],.95*cs[-1]],cs,t);i=np.flatnonzero(v>=.1*v.max())
    return float(ta[1]-ta[0]),float(t[i[-1]]-t[i[0]])
def retrieve(key,rec,meta,oldroot,old,periods,rawroot):
    q=meta[key]
    assert q['quality_class'] in ('BEST','GOOD')
    hp=np.array([float(q['u_hp']),float(q['v_hp'])])
    az=np.array([float(q['u_azimuth_deg']),float(q['v_azimuth_deg'])])
    inc=np.array([float(q['u_inclination_deg']),float(q['v_inclination_deg'])])
    assert np.max(abs(inc))<1e-9 and abs((az[0]-az[1])%180-90)<1e-7
    assert (hp>=0).all() and (hp<=1/max(periods)).all()
    orig=oldroot/'records'/key
    oldrep=old.get(key)
    archive_sha=None
    if all((orig/n).is_file() for n in rec['files']) and oldrep is not None and oldrep['sha256']==rec['sha256'] and oldrep['files']==rec['files']:
        raw=[(orig/n).read_bytes() for n in rec['files']]
        state='REUSE_ARCHIVED_ASC'
        archive_sha=oldrep['sha256']
    else:
        with requests.get(rec['url'],timeout=(25,150)) as res:
            res.raise_for_status();buf=res.content
        archive_sha=sha(buf)
        with zipfile.ZipFile(io.BytesIO(buf)) as z:
            assert z.testzip() is None
            raw=[z.read(n) for n in rec['files']]
        state='REFETCH_ESM_VERIFY_SAMPLES_AND_SPECTRA'
    h=[];arr=[]
    for i,b in enumerate(raw):
        hd,x=parse(b);h.append(hd);arr.append(x)
        assert hd['EVENT_ID']==q['esm_event_id'] and hd['NETWORK']==q['network_code'] and hd['STATION_CODE']==q['station_code']
        assert hd['LOCATION']==q['location_code'] and hd['STREAM']==q['channel_code']+q[('u_channel_code','v_channel_code')[i]]
        assert float(hd['SAMPLING_INTERVAL_S'])==DT and len(x)==int(rec['n'])
        assert abs(float(hd['LOW_CUT_FREQUENCY_HZ'])-hp[i])<1e-9
        assert abs(abs(float(hd['PGA_CM/S^2']))/100-np.max(abs(x)))<2e-7
    assert h[0]['DATE_TIME_FIRST_SAMPLE_YYYYMMDD_HHMMSS']==h[1]['DATE_TIME_FIRST_SAMPLE_YYYYMMDD_HHMMSS']
    assert h[0]['DATE_TIME_FIRST_SAMPLE_PRECISION']==h[1]['DATE_TIME_FIRST_SAMPLE_PRECISION']
    a=np.stack(arr,axis=1)
    if (orig/'pair_mps2.npz').is_file():
        assert oldrep is not None and oldrep['files']==rec['files']
        with np.load(orig/'pair_mps2.npz',allow_pickle=False) as z:
            assert float(z['dt'])==DT and np.array_equal(a[:,0],z['a']) and np.array_equal(a[:,1],z['b'])
    pga=float(np.max(abs(a)));assert abs(pga-rec['pga_actual_mps2'])<1e-7
    # Catalog azimuth is clockwise from north. Projection onto +X East, +Z South.
    R=np.c_[np.sin(np.deg2rad(az)),-np.cos(np.deg2rad(az))]
    assert np.allclose(R@R.T,np.eye(2),atol=1e-12)
    x=a@R
    assert np.max(abs(x@R.T-a))<1e-12
    assert np.max(abs(np.linalg.norm(x,axis=1)-np.linalg.norm(a,axis=1)))<1e-12
    s=spectra(a,periods)
    ref=np.array(rec['spec_actual']);err=float(np.max(abs(s[:,2]-ref)/np.maximum(ref,1e-12)))
    assert err<1e-6,(key,err)
    # Directional PSA in global coordinates; recompute independently from time histories.
    rot=spectra(x,periods)
    d90,d10=duration(x)
    rid=rawroot/key.split(' (')[0].replace('.manual','')
    rid.mkdir(parents=True,exist_ok=False)
    for n,b in zip(rec['files'],raw):(rid/n).write_bytes(b)
    np.savez_compressed(rid/'base_pair_mps2.npz',dt=DT,raw_uv=a,global_xz=x,azimuth_deg=az,rotation=R)
    receipt=dict(record=key,event=q['esm_event_id'],station=q['station_code'],network=q['network_code'],source_state=state,source_url=rec['url'],
                 prior_archive_sha256=rec['sha256'],source_archive_sha256=archive_sha,archive_hash_matches_prior=archive_sha==rec['sha256'],archived_numeric_pair_compared=(orig/'pair_mps2.npz').is_file(),archived_source_zip_sha256=oldrep['sha256'] if oldrep else None,
                 files=rec['files'],ASC_sha256=[sha(b) for b in raw],npz_sha256=fsha(rid/'base_pair_mps2.npz'),
                 azimuth_deg=az.tolist(),inclination_deg=inc.tolist(),rotation=R.tolist(),vs30_mps=float(q['preferred_vs30_m_s']),
                 catalog_quality=q['quality_class'],magnitude_Mw=q['mw'],epicentral_distance_km=q['epi_dist'],
                 hp_Hz=hp.tolist(),min_corner_period_s=1/float(hp.max()) if hp.max()>0 else None,
                 license=[hd.get('DATA_LICENSE','UNKNOWN') for hd in h],
                 source_citation=h[0].get('DATA_CITATION',''),sample_start=h[0]['DATE_TIME_FIRST_SAMPLE_YYYYMMDD_HHMMSS'],
                 dt=DT,n=len(a),end_s=(len(a)-1)*DT,pga_UV_mps2=pga,pga_X_mps2=float(abs(x[:,0]).max()),pga_Z_mps2=float(abs(x[:,1]).max()),
                 D5_95_s=d90,D10_s=d10,raw_spectrum_max_rel_error=err,raw_rotD50=s[:,2].tolist(),
                 global_rotD50=rot[:,2].tolist(),global_PSA_X=rot[:,0].tolist(),global_PSA_Z=rot[:,1].tolist(),
                 scope='PGA is original instrument maximum horizontal component, retained frozen scalar; geographic max-component PGA may differ. 1-degree discrete RotD50 after orientation may differ slightly. Filter corner is diagnostic, not site/code certification.')
    dump(rid/'source_receipt.json',receipt)
    print('VERIFIED',key,state,'spectral relative residual',err,'azimuth',az.tolist(),flush=True)
    return key,receipt,x
def build(suite,oldroot,oldpkg,out):
    selftest();spec=json.loads(suite.read_text(encoding='utf8'));periods=np.array(spec['periods_s'])
    assert len(periods)==10 and len(spec['actual_records'])==21 and len(spec['nine_suites'])==9
    old=json.loads((oldroot/'actual_records.json').read_text(encoding='utf8'))
    meta={meta_key(x):x for x in readcsv(oldroot/'candidate_table.csv',';')}
    out.mkdir(parents=True,exist_ok=False)
    rawroot=out/'source_records';rawroot.mkdir();(out/'inputs').mkdir();(out/'priority').mkdir()
    for n in ('prepare_native.py',):shutil.copy2(oldpkg/n,out/n)
    for n in ('prepare_output_v2.py','extract_full_v2.py','RUN_DC_ONLY.ps1','build_latest_seismic.py'):
        shutil.copy2(P(__file__).parent/n,out/n)
    shutil.copytree(oldpkg/'core',out/'core')
    for md in ov.MODELS:ov.geometry(out/'core',md,out/'geometry'/md)
    shutil.copy2(suite,out/'frozen_latest_selection.json')
    rows=list(spec['actual_records'].items());assert all(k in meta for k,_ in rows)
    # Process all original physical records, never re-optimize or silently substitute.
    data={};provenance={}
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        fut=[ex.submit(retrieve,k,v,meta,oldroot,old,periods,rawroot) for k,v in rows]
        for f in fut:
            k,r,x=f.result();provenance[k]=r;data[k]=x
    assert len(data)==21
    dump(out/'source_manifest.json',provenance)
    meta_out=[meta[k] for k in spec['actual_records']]
    table(out/'selected_catalog_metadata.csv',meta_out)
    scenario={x['scenario']:x for x in spec['nine_suites']}
    assert set(scenario)==set(SCENARIOS)
    rec_ids={}
    for level in ('F','D','R'):
        ks=list(scenario['I6'+level]['scales'])
        assert len(ks)==7 and len({provenance[k]['event'] for k in ks})==7
        for sc in (6,7,8):assert set(scenario['I'+str(sc)+level]['scales'])==set(ks)
        rec_ids.update({k:level+'%02d'%(i+1) for i,k in enumerate(ks)})
    assert len(rec_ids)==21
    q=[];up=[];screenq=[];inputs=[];sp=[];summ=[]
    for sc in ORDER:
        ss=scenario[sc];goal_pga,alpha,tg=SCENARIOS[sc];meas=[];native=[]
        for key in sorted(ss['scales'],key=lambda k:rec_ids[k]):
            r=provenance[key];k=float(ss['scales'][key]);x=data[key]*k;t=np.arange(len(x))*DT
            assert abs(k*r['pga_UV_mps2']-goal_pga)<1e-8
            cid='NEW21_'+sc+'_'+rec_ids[key]
            raw=amp('PE_X',t,x[:,0])+amp('PE_Z',t,x[:,1]);p=out/'inputs'/(cid+'.inc');p.write_bytes(raw)
            a=pn.amplitude(raw,'PE_X');b=pn.amplitude(raw,'PE_Z')
            assert np.max(abs(a[:,0]-t))<1e-8 and np.array_equal(a[:,0],b[:,0])
            assert np.array_equal(a[:,1],x[:,0]) and np.array_equal(b[:,1],x[:,1])
            sr=k*np.array([r['global_PSA_X'],r['global_PSA_Z'],r['global_rotD50']]).T
            nr=k*np.array(r['raw_rotD50'])
            meas.append(sr);native.append(nr)
            inputs.append(dict(case_id=cid,scenario=sc,record_id=rec_ids[key],source_record=key,scale=k,dt_s=DT,npts=len(t),end_s=t[-1],target_instrument_PGA_mps2=goal_pga,
                PGA_X_mps2=float(abs(x[:,0]).max()),PGA_Z_mps2=float(abs(x[:,1]).max()),PGA_vector_mps2=float(np.linalg.norm(x,axis=1).max()),
                D5_95_s=r['D5_95_s'],D10_s=r['D10_s'],min_corner_period_s=r['min_corner_period_s'],input_file='inputs/'+p.name,input_sha256=sha(raw),
                coordinate='X east; Z south; Y vertical not loaded',status='HOLD_RESEARCH_CANDIDATE'))
            for i,T in enumerate(periods):
                sp.append(dict(case_id=cid,scenario=sc,record_id=rec_ids[key],period_s=T,PSA_X=sr[i,0],PSA_Z=sr[i,1],RotD50_global=sr[i,2],RotD50_instrument=nr[i],
                               target_Tminus1=target(T,alpha,tg,'T_MINUS_1'),target_GB50191_reference=target(T,alpha,tg,'GB50191_REFERENCE')))
            for model in ov.MODELS:
                name='E_'+cid
                deck=pn.assemble(out/'core',model,'eq',name,float(t[-1]),raw)
                row=dict(case_id=cid,model=model,kind='eq',step=name,duration_s=f'{t[-1]:.3f}',input_file='inputs/'+p.name,input_sha256=sha(raw),deck_sha256=sha(deck),deck_bytes=len(deck),state='TEXT_AUDITED_NOT_NATIVE_CHECKED')
                q.append(row)
                f,fh=ov.upgrade(deck,name,'fine');s,sh=ov.upgrade(deck,name,'screen')
                assert fh==sh and f.count(b'*Base Motion')==2 and s.count(b'*Base Motion')==2
                assert f.count(b'*Cload')==s.count(b'*Cload')==0
                up.append(ov.job_receipt(row,f,fh,'fine'));screenq.append(ov.job_receipt(row,s,sh,'screen'))
                if sc=='I8R':
                    dest=out/'priority'/(cid+'_'+model+'.inp');dest.write_bytes(s);assert fsha(dest)==screenq[-1]['deck_sha256']
        avg=np.mean(meas,axis=0);navg=np.mean(native,axis=0)
        tar=np.array([target(T,alpha,tg,'T_MINUS_1') for T in periods])
        ref=np.array([target(T,alpha,tg,'GB50191_REFERENCE') for T in periods])
        en=float(max(abs(navg/tar-1))*100)
        assert abs(en-ss['error_pct']['1'])<1e-3,(sc,en,ss['error_pct']['1'])
        e=np.max(abs(avg/tar[:,None]-1),axis=0)*100
        er=np.max(abs(avg/ref[:,None]-1),axis=0)*100
        summ.append(dict(scenario=sc,records=7,target_instrument_PGA_mps2=goal_pga,old_report_error_pct=ss['error_pct']['1'],recomputed_instrument_error_pct=en,
                         global_RotD50_error_pct=float(e[2]),X_error_pct=float(e[0]),Z_error_pct=float(e[1]),
                         global_RotD50_reference_error_pct=float(er[2]),X_reference_error_pct=float(er[0]),Z_reference_error_pct=float(er[1]),
                         instrument_screen_20pct=en<=20,global_rotD50_screen_20pct=bool(e[2]<=20),both_directions_screen_20pct=bool(max(e[:2])<=20),
                         source_record_D10_lt_5T1=sum(provenance[k]['D10_s']<5*periods[0] for k in ss['scales']),formal_release='HOLD'))
        print(sc,'seven actual pairs, 14 native candidates, directional errors',e.tolist(),flush=True)
    assert len(inputs)==63 and len({r['input_sha256'] for r in inputs})==63 and len(q)==len(up)==len(screenq)==126
    assert len(list((out/'priority').glob('*.inp')))==14 and len(sp)==630
    table(out/'queue.csv',q);table(out/'upgrade_receipts.csv',up);table(out/'screen_receipts.csv',screenq);table(out/'input_manifest63.csv',inputs);table(out/'modal_spectra630.csv',sp);table(out/'suite_diagnostics.csv',summ)
    rec=dict(status='HOLD_TEXT_AUDITED_NOT_NATIVE_CHECKED',source_records=21,archived_ASC_reused=sum(x['source_state']=='REUSE_ARCHIVED_ASC' for x in provenance.values()),
             source_refetch=sum(x['source_state']!='REUSE_ARCHIVED_ASC' for x in provenance.values()),inputs=63,unique_input_hashes=63,candidate_decks=126,screen_decks_verified=126,fine_decks_verified=126,priority_standalone_decks=14,
             source_selection_sha256=fsha(suite),native_datacheck=False,native_solve=False,formal_release=False,global_RotD50_pass_count=sum(x['global_rotD50_screen_20pct'] for x in summ),
             both_directions_pass_count=sum(x['both_directions_screen_20pct'] for x in summ),scope='Latest 21-record research matrix, two horizontal components only. Preserve frozen scales and time histories. No re-optimization, no formal code/site acceptance. Original 16 native results are separate historical evidence.')
    dump(out/'completion.json',rec)
    (out/'README.txt').write_text('NEW21 earthquake input candidates, HOLD. 63 signed amplitude pairs, 126 A100/IR120 candidates checked in fine and screen output profiles. 14 priority I8R screen standalone decks are in priority/. Each uses original verified core, PT_BALANCE, Gravity, MODAL_30, dt=.005s and full recorded end time. Use a new D: directory and Python3+NumPy: python prepare_output_v2.py materialize --package . --case NEW21_I8R_R01 --model A100 --dest D:/WT52/new21_I8R_R01_A100 --profile screen . Verify job.json deck_sha256 against screen_receipts.csv (fine against upgrade_receipts.csv); copy RUN_DC_ONLY.ps1 to the generated job directory. Do not submit solver or Data Check during HOLD without local release. DC-only runner does not launch a production solve. Screen field .25s; fine .05s; RNA .005s; plate selected histories .05s. Keep ODB for control frames. All 37 regions, 72 rings, 143 reference cuts per model. Source ASC and record-specific license retained for research use; no public redistribution of third-party records without permission. Directional spectra, duration and filter diagnostics in tables; not a normative acceptance. Prior 16 native results and older 63 inputs are NOT this matrix. No vertical excitation, no nonlinear damage assertion. Base shear, model output warnings and native data check require local verification.\n',encoding='utf8')
    table(out/'file_hashes.csv',[dict(path=p.relative_to(out).as_posix(),bytes=p.stat().st_size,sha256=fsha(p)) for p in sorted(out.rglob('*')) if p.is_file() and '__pycache__' not in p.parts])
    print(json.dumps(rec,indent=2),flush=True)
if __name__=='__main__':
    assert __debug__
    p=argparse.ArgumentParser();p.add_argument('selection',type=P);p.add_argument('old_esm',type=P);p.add_argument('old_package',type=P);p.add_argument('output',type=P);a=p.parse_args();build(a.selection,a.old_esm,a.old_package,a.output)
