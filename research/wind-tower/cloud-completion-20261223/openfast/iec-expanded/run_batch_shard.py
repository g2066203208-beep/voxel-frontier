"""Execute a shard of the approved 324-case matrix without overwriting any case.
One exact BTS is shared by parked yaw pairs. No Abaqus. Preserve actual solver outputs,
150 channels, sampled tower winds and checksums; omit bulk full-grid BTS from new shards.
"""
from pathlib import Path as P
import csv,hashlib,json,math,os,re,shutil,subprocess,sys,traceback,zipfile
import numpy as np
import run_operating_case as operating
from prepare_matrix import field
from collections import Counter

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def dump(p,x):
    p.write_text(json.dumps(x,indent=2,allow_nan=False,ensure_ascii=False)+'\n',encoding='utf-8')
def safezip(path,dest):
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        assert all((dest/n).resolve().is_relative_to(dest.resolve()) for n in z.namelist())
        z.extractall(dest)
def solve(exe,args,cwd,log,timeout,termination):
    with log.open('xb') as f:
        subprocess.run([str(exe),*args],cwd=cwd,stdout=f,stderr=subprocess.STDOUT,check=True,timeout=timeout)
    assert termination in log.read_text(errors='replace'),log
def model_channels(p,cs,aero=False):
    lines=p.read_text().splitlines()
    start=next(i for i,x in enumerate(lines) if x.strip().startswith('OutList'))
    end=next(i for i in range(start+1,len(lines)) if lines[i].strip().upper().startswith('END'))
    tail=lines[end:end+1]
    if aero:tail+=['---------------------- NODE OUTPUTS --------------------------------------------','0 BldNd_BladesOut','0 BldNd_BlOutNd','OutList','END']
    p.write_text('\n'.join(lines[:start+1]+['"'+x+'"' for x in cs]+tail)+'\n',encoding='utf-8')
def parked_prep(case,data,row,bts):
    import native
    case.mkdir()
    safezip(data/'sources/blade-aero/original-inputs.zip',case)
    entries=json.loads((data/'sources/blade-aero/source_receipt.json').read_bytes())['inputs']
    assert len(entries)==17
    for e in entries:assert sha(case/e['name'])==e['sha256']
    fst=case/'DTU_10MW_RWT.fst';ed=case/'DTU_10MW_RWT_ElastoDyn.dat'
    iw=case/'DTU_10MW_InflowWind.dat';ad=case/'Rotor/DTU_10MW_RWT_AeroDyn15.dat'
    assert float(field(ed.read_text(),'TowerHt'))==158 and float(field(ed.read_text(),'TowerBsHt'))==0
    for k in ('PtfmSgDOF','PtfmSwDOF','PtfmHvDOF','PtfmRDOF','PtfmPDOF','PtfmYDOF'):
        assert field(ed.read_text(),k).lower()=='false'
    settings={
        fst:{'AeroFile':'"Rotor/DTU_10MW_RWT_AeroDyn15.dat"','TMax':700,'TStart':100,'DT_Out':0.05,'OutFileFmt':3,'CompServo':0,'CompInflow':1,'CompAero':2,'Linearize':'False'},
        ed:{'GenDOF':'False','DrTrDOF':'False','RotSpeed':0,'BlPitch(1)':90,'BlPitch(2)':90,'BlPitch(3)':90,'Azimuth':30,'NacYaw':int(row['yaw_deg']),'YawDOF':'False','TwFADOF1':'True','TwFADOF2':'True','TwSSDOF1':'True','TwSSDOF2':'True','FlapDOF1':'True','FlapDOF2':'True','EdgeDOF':'True','TTDspFA':0,'TTDspSS':0,'OoPDefl':0,'IPDefl':0},
        iw:{'WindType':3,'FileName_BTS':'"ewm.bts"'},
        ad:{'WakeMod':0,'AFAeroMod':1,'TwrAero':'False'}}
    for p,vals in settings.items():
        for k,v in vals.items():native.modify(p,k,v)
    for j in (1,2,3):
        k=f'BldFile({j})';v=field(ed.read_text(),k).strip('"').replace('\\','/')
        if v.startswith('../Rotor/'):v=v[3:];native.modify(ed,k,'"'+v+'"')
        assert (case/v).is_file()
    model_channels(ed,['RotSpeed','BldPitch1','BldPitch2','BldPitch3','Azimuth','NacYaw','YawBrTDxt','YawBrTDyt','TwrBsFxt','TwrBsFyt','TwrBsMxt','TwrBsMyt'])
    model_channels(ad,['RtAero'+k+a for a in 'ih' for k in ('Fx','Fy','Fz','Mx','My','Mz')],True)
    lines=iw.read_text().splitlines()
    i=next(i for i,l in enumerate(lines) if l.strip().startswith('OutList'))
    j=next(i for i in range(i+1,len(lines)) if lines[i].strip().upper().startswith('END'))
    missing=[k for k in ('Wind1VelX','Wind1VelY','Wind1VelZ') if k not in '\n'.join(lines[i+1:j])]
    if missing:iw.write_text('\n'.join(lines[:j]+['"'+k+'"' for k in missing]+lines[j:])+'\n',encoding='utf-8')
    os.link(bts,case/'ewm.bts')
    return {p.relative_to(case).as_posix():sha(p) for p in (fst,ed,iw,ad)}

def make_parked_field(prepared,expected,row,data,root,reuse):
    root.mkdir()
    inp=root/'case.inp';bts=root/'case.bts';log=root/'TurbSim.log'
    if row['sample_index']=='1':
        # Existing +yaw seed 1 must be paired with its original exact full field,
        # not a merely same-seed regenerated field. Both archived bytes are checked.
        v=int(row['speed_mps'])
        rep=json.loads((reuse/'evidence'/f'EWM_{v}_report.json').read_text())
        zipath=reuse/'evidence'/f'EWM_{v}_native_and_tower_evidence.zip'
        assert rep['source_run_id']=='51240342314' and rep['wind_field']['same_run_verified']
        assert sha(zipath)==rep['native_and_tower_evidence_zip_sha256']
        with zipfile.ZipFile(zipath) as z:
            raw=z.read('native/ewm.inp');lg=z.read('native/turbsim.log')
        assert hashlib.sha256(raw).hexdigest()==rep['source_evidence_sha256']['ewm.inp']
        assert hashlib.sha256(lg).hexdigest()==rep['source_evidence_sha256']['turbsim.log']
        inp.write_bytes(raw);log.write_bytes(lg)
        original=reuse/'field/ewm.bts'
        assert sha(original)==rep['wind_field']['bts_sha256_before_openfast']==rep['wind_field']['bts_sha256_after_openfast']
        os.link(original,bts)
        for k,val in expected['params'].items():
            original_value=field(inp.read_text(encoding='utf-8-sig'),k)
            try:assert float(original_value)==float(val),(k,original_value,val)
            except ValueError:assert original_value==str(val),(k,original_value,val)
        field_origin='exact archived 51240342314 BTS; reused without TurbSim rerun'
    else:
        src=prepared/'inputs'/(row['field_id']+'.inp')
        assert sha(src)==expected['sha256'];shutil.copyfile(src,inp)
        solve(data/'bin/alt_TurbSim_x64.exe',['case.inp'],root,log,1200,'TurbSim terminated normally')
        field_origin='new field shared by both parked yaw directions'
    pre=operating.field_stats(bts,expected)
    pre.update(field_origin=field_origin,actual_input_sha256=sha(inp))
    dump(root/'BTS_preflight.json',pre)
    assert np.isfinite(pre['mean_uvw_mps']).all() and pre['mean_speed_mps']>0
    return bts,pre

def endpoints(transfer,data,bts,bts_sha):
    names=transfer.stage(data)
    drag=transfer.drag
    src=drag.load_functions()
    g,lo,hi=drag.geometry()
    z,v,dup=src.read(bts,bts_sha)
    F,M,area=src.integrate(g,z,v,3);F5,M5,_=src.integrate(g,z,v,5)
    relF=float(np.max(abs(F-F5))/max(1.,np.max(abs(F5))))
    relM=float(np.max(abs(M-M5))/max(1.,np.max(abs(M5))))
    assert max(relF,relM)<.002
    up=(M-lo[None,:,None]*F)/(hi-lo)[None,:,None];low=F-up
    ef=float(np.max(abs(low+up-F)));em=float(np.max(abs(low*lo[None,:,None]+up*hi[None,:,None]-M)))
    assert ef<1e-8 and em<1e-6
    return names,g,lo,hi,z,v,dup,F,M,area,up,low,relF,relM,ef,em

def run_parked(row,root,fieldroot,bts,pre,transfer,data):
    from iec_parked_transfer import rotor
    case=root/'case';root.mkdir()
    identity=parked_prep(case,data,row,bts)
    solve(data/'bin/alt_openfast_x64.exe',['DTU_10MW_RWT.fst'],case,root/'openfast.log',5100,'OpenFAST terminated normally')
    assert sha(bts)==sha(case/'ewm.bts')==pre['bts_sha256']
    rf,rm,rm_rp,hub,delta=rotor(case,{'yaw_deg':int(row['yaw_deg'])})
    textout=(case/'DTU_10MW_RWT.out').read_text().splitlines()
    i=next(i for i,l in enumerate(textout) if l.split()[:1]==['Time'])
    keys=textout[i].split();units=textout[i+1].split();a=np.loadtxt(textout[i+2:])
    assert a.shape==(12001,len(keys)) and np.isfinite(a).all()
    mean=a[:-1,[keys.index(k) for k in ('Wind1VelX','Wind1VelY','Wind1VelZ')]].mean(0)
    angle=math.degrees(math.atan2(mean[2],math.hypot(mean[0],mean[1])))
    assert abs(angle-pre['angle_deg'])<1.
    names,g,lo,hi,z,v,dup,F,M,area,up,low,eF,eM,ef,em=endpoints(transfer,data,bts,pre['bts_sha256'])
    table={}
    for side,q in [('L',low),('U',up)]:
        for j in range(36):
            table[f'R46_{j+1:02d}_{side}_D1']=q[:,j,0]
            table[f'R46_{j+1:02d}_{side}_D3']=-q[:,j,1]
    for k,q in zip(('FX','FY','FZ','MX','MY','MZ'),np.c_[rf,rm_rp].T):table['R55_RNA_'+k]=q
    assert len(names)==150 and set(names)==set(table)
    t=np.arange(12000)*.05;s=np.minimum(1,t/10);values=np.stack([table[str(n)] for n in names])*(s*s*(3-2*s))
    assert values.shape==(150,12000) and np.isfinite(values).all() and np.all(values[:,0]==0)
    np.savez_compressed(root/'loads.npz',names=names,time_s=t,values=values,speed_mps=float(row['speed_mps']),turbulence=row['model'])
    with np.load(root/'loads.npz',allow_pickle=False) as q:assert np.array_equal(q['values'],values)
    np.savez_compressed(root/'tower_wind_centerline.npz',height_m=z,velocity_uv_mps=v,time_s=t+100,source_bts_sha256=pre['bts_sha256'])
    mask=lo>=112.;assert mask.sum()==5 and lo[mask][0]==112.
    uf=F[:,mask,:].sum(1);um=(M[:,mask,:]-112*F[:,mask,:]).sum(1)
    tf=rf+np.c_[uf[:,1],np.zeros(len(t)),uf[:,0]]
    tm=rm+np.cross(hub-np.array([0.,112.,0.]),rf)+np.c_[um[:,0],np.zeros(len(t)),-um[:,1]]
    summary=dict(case_id=row['id'],source_run_id=os.environ['GITHUB_RUN_ID'],field_input=row,BTS_preflight=pre,
      native_mean_flow_angle_deg=angle,mapped_npz='loads.npz',mapped_npz_sha256=sha(root/'loads.npz'),
      tower_wind_centerline_sha256=sha(root/'tower_wind_centerline.npz'),
      actual_modified_inputs=identity,controller_state='LOCKED_FEATHERED_FIXED_YAW',
      transfer=dict(name_count=150,time_count=12000,bts_sha256=pre['bts_sha256'],
        outb_sha256=sha(case/'DTU_10MW_RWT.outb'),load_npz_sha256=sha(root/'loads.npz'),
        binary_text_relative_max=delta,quadrature_relative_force=eF,quadrature_relative_moment=eM,
        force_closure_N=ef,moment_closure_Nm=em,hub_FE_m=hub.tolist(),
        tower_force_peak_N=float(np.linalg.norm(F.sum(1),axis=1).max()),
        joint_external_force_horizontal_peak_N=float(np.linalg.norm(tf[:,[0,2]],axis=1).max()),
        joint_external_moment_horizontal_peak_Nm=float(np.linalg.norm(tm[:,[0,2]],axis=1).max())),
      scope='one-way locked feathered numerical sample; no complete IEC certification')
    dump(root/'pilot_receipt.json',summary)
    return summary

def include(p):
    # Preserve native actual inputs, logs, solver binary output (not executable), and mapped arrays.
    return p.is_file() and p.suffix.lower() not in ('.bts','.twr','.hh','.dll','.exe','.bin','.chkp','.lin')
def pack(root,w,rep,results,fieldroot=None):
    cid=rep['case_id'];dest=results/(cid+'.zip')
    paths={}
    def add(base,prefix):
        for p in sorted(base.rglob('*')):
            if include(p) and p.name not in ('loads.npz','tower_wind_centerline.npz','receipt_final.json'):paths[prefix+p.relative_to(base).as_posix()]=p
    add(w,'native/')
    if fieldroot is not None:add(fieldroot,'wind_field/')
    loads=root/rep['mapped_npz']
    assert sha(loads)==rep['mapped_npz_sha256']
    paths['loads.npz']=loads
    assert 'native/case/DTU_10MW_RWT.outb' in paths
    center=root/'tower_wind_centerline.npz'
    assert center.is_file()
    paths['tower_wind_centerline.npz']=center
    rep['tower_wind_centerline_sha256']=sha(center)
    rep['full_grid_BTS_retained_in_this_batch']=False
    rep['member_sha256']={name:sha(p) for name,p in paths.items()}
    dump(root/'receipt_final.json',rep)
    paths['report.json']=root/'receipt_final.json'
    with zipfile.ZipFile(dest,'x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for n,p in paths.items():z.write(p,n)
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
        for n,h in rep['member_sha256'].items():
            with z.open(n) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h
    rep['bundle_sha256']=sha(dest)
    rep['bundle_bytes']=dest.stat().st_size
    rep['state']='VERIFIED_TRANSFER' if rep['BTS_preflight']['research_preflight_pass'] else 'TRANSFER_COMPLETE_FIELD_STATS_REVIEW'
    return rep

def operating_case(row,prepared,method,data,root,transfer,results):
    # Existing pilot procedure, generalized only in row identity and speed.
    try:operating.run(prepared,method,data,root,row['id'])
    finally:os.chdir(root.parent)
    rep=json.loads((root/'pilot_receipt.json').read_text())
    w=root/P(rep['mapped_npz']).stem
    src=transfer.drag.load_functions()
    z,v,dup=src.read(w/'case.bts',rep['BTS_preflight']['bts_sha256'])
    np.savez_compressed(root/'tower_wind_centerline.npz',height_m=z,velocity_uv_mps=v,
                        time_s=np.arange(12000)*.05+100,source_bts_sha256=rep['BTS_preflight']['bts_sha256'])
    return pack(root,w,rep,results)
def error_record(row,exc,scratch,results):
    cid=row['id'];p=results/(cid+'_diagnostic.zip')
    with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        if scratch.exists():
            for q in sorted(scratch.rglob('*')):
                if q.is_file() and q.suffix.lower() in ('.json','.log','.inp','.sum','.fst','.dat','.outb'):
                    z.write(q,q.relative_to(scratch).as_posix())
    return dict(case_id=cid,state='FAILED_OR_HELD',error=repr(exc),traceback=traceback.format_exc(),diagnostic_sha256=sha(p),source_run_id=os.environ.get('GITHUB_RUN_ID'))
def run(prepared,method,data,out,group,reuse):
    prepared,method,data,out,reuse=(p.resolve() for p in (prepared,method,data,out,reuse))
    allrows=list(csv.DictReader((prepared/'candidate_matrix.csv').open(encoding='utf-8',newline='')))
    lookup={row['id']:row for row in allrows}
    rows=[lookup[c] for c in group]
    assert all(x['status'] in ('PREPARE_ONLY','HOLD_CONTROL_BOUNDARY') for x in rows)
    manifest=json.loads((prepared/'manifest.json').read_text())
    sys.path[:0]=[str(method),str(method/'new21/wind'),str(P(__file__).resolve().parents[1].parent)]
    # ewm helper lives in cloud-completion-20261223, two levels above openfast/iec-expanded
    sys.path.insert(0,str(P(__file__).resolve().parents[2]))
    import transfer_new_wind as transfer
    out.mkdir(exist_ok=False);results=out/'bundles';results.mkdir();receipts=out/'receipts';receipts.mkdir()
    scratch=out/'scratch';scratch.mkdir()
    fieldroot=None;bts=None;pre=None;field_exc=None
    if rows[0]['model'].startswith('1EWM'):
        assert len({x['field_id'] for x in rows})==1
        row=rows[0];fieldroot=scratch/'field'
        try:bts,pre=make_parked_field(prepared,manifest['fields'][row['field_id']],row,data,fieldroot,reuse)
        except Exception as e:field_exc=e
    for row in rows:
        root=scratch/row['id']
        try:
            if fieldroot is not None:
                if field_exc is not None:raise RuntimeError('Shared field held: '+repr(field_exc))
                rep=run_parked(row,root,fieldroot,bts,pre,transfer,data)
                rep=pack(root,root,rep,results,fieldroot)
            else:rep=operating_case(row,prepared,method,data,root,transfer,results)
        except Exception as e:
            rep=error_record(row,e,fieldroot if fieldroot is not None and not root.exists() else root,results)
            print('HOLD',row['id'],repr(e),flush=True)
        finally:
            os.chdir(out)
        dump(receipts/(row['id']+'.json'),rep)
        print(row['id'],rep['state'],flush=True)
        if root.exists():shutil.rmtree(root)
    if fieldroot and fieldroot.exists():shutil.rmtree(fieldroot)
    print('Shard receipts',len(list(receipts.glob('*.json'))),flush=True)
if __name__=='__main__':
    run(*map(P,sys.argv[1:5]),json.loads(os.environ['CASE_GROUP']),P(sys.argv[5]))
