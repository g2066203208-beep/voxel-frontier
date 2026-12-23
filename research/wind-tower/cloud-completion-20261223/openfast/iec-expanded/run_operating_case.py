"""One isolated operating sample of the frozen matrix; no new Abaqus run."""
import csv,hashlib,json,math,os,shutil,struct,subprocess,sys
from pathlib import Path
import numpy as np

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def dump(p,x):p.write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def field_stats(path,expected):
    with path.open('rb') as f:
        h=struct.unpack('<h4i6f6fi',f.read(70));f.read(h[-1]);offset=f.tell()
    ident,nz,ny,ntr,nt=h[:5];dz,dy,dt,uh,hub,z0=h[5:11]
    assert (ident,nz,ny,ntr,nt)==(8,51,51,16,14000) and abs(dt-.05)<1e-7
    assert abs(hub-161.368806)<1e-4 and abs(uh-expected['URef'])<2e-6
    assert path.stat().st_size==offset+nt*3*(nz*ny+ntr)*2
    sc=np.array(h[11:16:2]);ofs=np.array(h[12:17:2]);assert np.all(sc!=0)
    a=np.memmap(path,dtype='<i2',mode='r',offset=offset,shape=(nt,nz*ny+ntr,3))
    v=(a[2000:,(nz//2)*ny+ny//2,:].astype(float)-ofs)/sc
    mean=v.mean(0);norm=float(np.linalg.norm(mean))
    angle=math.degrees(math.atan2(mean[2],math.hypot(mean[0],mean[1])))
    sigma=float((v@(mean/norm)).std(ddof=1));target=expected['target_sigma_mps']
    return dict(bts_sha256=sha(path),mean_uvw_mps=mean.tolist(),mean_speed_mps=norm,angle_deg=angle,
                projected_sigma_mps=sigma,target_sigma_mps=target,samples=len(v),
                research_preflight_pass=bool(abs(angle-8)<2 and abs(norm/expected['URef']-1)<.05 and abs(sigma/target-1)<.15),
                tolerance='chosen screening tolerances: angle 2 deg, mean 5%, projected sigma 15%; not IEC tolerance')
def run(prepared,method,data,work,caseid):
    prepared,method,data,work=(x.resolve() for x in (prepared,method,data,work))
    rows=list(csv.DictReader((prepared/'candidate_matrix.csv').open(newline='')))
    row=next(r for r in rows if r['id']==caseid)
    assert row['model'] in ('NTM','1ETM') and row['status'] in ('PREPARE_ONLY','HOLD_CONTROL_BOUNDARY')
    manifest=json.loads((prepared/'manifest.json').read_text())
    expected=manifest['fields'][row['field_id']]
    inp=prepared/'inputs'/(row['field_id']+'.inp')
    assert sha(inp)==expected['sha256']
    sys.path.insert(0,str(method))
    import native
    sys.path.insert(0,str(method/'new21/wind'))
    import transfer_new_wind as transfer
    work.mkdir(parents=True,exist_ok=False)
    os.chdir(work)
    for name in [*('bin/alt_'+x for x in native.binaries),'sources/blade-aero/original-inputs.zip','sources/blade-aero/source_receipt.json']:
        p=Path(name);p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(data/name,p)
        assert sha(p)==sha(data/name)
        if name.startswith('bin/'):assert sha(p)==native.binaries[p.name[4:]][-1]
    key='native-full-'+row['speed_mps']+'-'+row['model'];w=Path(key);w.mkdir();case=w/'case'
    shutil.copyfile(inp,w/'case.inp');bts=w/'case.bts'
    with (w/'TurbSim.log').open('xb') as log:
        subprocess.run([str(Path('bin/alt_TurbSim_x64.exe').resolve()),'case.inp'],cwd=w,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=1200)
    assert 'TurbSim terminated normally' in (w/'TurbSim.log').read_text(errors='replace')
    pre=field_stats(bts,expected);dump(w/'BTS_preflight.json',pre);print(json.dumps(pre),flush=True)
    assert np.isfinite(pre['mean_uvw_mps']).all() and pre['mean_speed_mps']>0
    # Do not reject a stochastic realization solely on finite-window mean/std.
    # Record the screening deviation and retain the seed for review; header and actual input checks remain hard gates.
    wind=dict(key=key,input_sha256=sha(w/'case.inp'),bts_sha256=pre['bts_sha256'],binary_sha256=native.binaries['TurbSim_x64.exe'][-1],
              URef_mps=float(row['speed_mps']),seed=int(row['seed']),model=row['model'],inflow_angle_deg=8.)
    dump(w/'wind.json',wind)
    native.prep(key)
    os.link(bts,case/'new_wind.bts')
    assert sha(case/'new_wind.bts')==wind['bts_sha256']
    with (w/'openfast.log').open('xb') as log:
        subprocess.run([str(Path('bin/alt_openfast_x64.exe').resolve()),'DTU_10MW_RWT.fst'],cwd=case,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=5100)
    assert 'OpenFAST terminated normally' in (w/'openfast.log').read_text(errors='replace')
    assert sha(bts)==sha(case/'new_wind.bts')==wind['bts_sha256']
    native.audit(key)
    transfer.compute(data,work,key)
    a=json.loads((w/'transfer.json').read_text())
    assert a['time_count']==12000 and a['name_count']==150 and a['bts_sha256']==wind['bts_sha256']
    assert sha(work/(key+'.npz'))==a['loads_sha256']
    # Inspect actual vector in the existing OUTB without altering the frozen output list.
    raw=(case/'DTU_10MW_RWT.outb').read_bytes()
    fid,width,n,nt,t0,dt=struct.unpack_from('<hhiidd',raw)
    sc=np.frombuffer(raw,'<f4',n,28).astype(float);ofs=np.frombuffer(raw,'<f4',n,28+4*n).astype(float)
    pos=28+8*n;pos+=4+struct.unpack_from('<i',raw,pos)[0]
    names=[x.decode().strip() for x in np.frombuffer(raw,dtype='S%d'%width,count=n+1,offset=pos)]
    packed=np.frombuffer(raw,dtype='<i2',offset=pos+2*(n+1)*width).reshape(nt,n)
    angle=None
    if all(k in names for k in ('Wind1VelX','Wind1VelY','Wind1VelZ')):
        jj=np.array([names.index(k)-1 for k in ('Wind1VelX','Wind1VelY','Wind1VelZ')])
        mean=((packed[:-1,jj].astype(float)-ofs[jj])/sc[jj]).mean(0)
        angle=math.degrees(math.atan2(mean[2],math.hypot(mean[0],mean[1])))
        assert abs(angle-pre['angle_deg'])<1.0,(angle,pre)
    controller=a['controller']
    dump(work/'pilot_receipt.json',dict(case_id=caseid,source_run_id=os.environ.get('GITHUB_RUN_ID'),
        field_input=expected,BTS_preflight=pre,native_mean_flow_angle_deg=angle,transfer=a,
        mapped_npz=key+'.npz',mapped_npz_sha256=a['loads_sha256'],
        controller_state='BOUNDARY_CONDITIONAL_REVIEW' if row['status']=='HOLD_CONTROL_BOUNDARY' else ('CONDITIONAL_CONTINUOUS_GENERATION' if controller['power_nonpositive_count']==0 else 'REVIEW_NONPOSITIVE_POWER'),
        scope='Native operating sample and one-way mapped loads; 4/25 m/s are prescribed initial-state/controller diagnostics, not verified startup or cutoff. No certification.'))
    print('OPERATING_TRANSFER_COMPLETE',caseid,a['loads_sha256'],flush=True)
if __name__=='__main__':run(*map(Path,sys.argv[1:5]),sys.argv[5])
