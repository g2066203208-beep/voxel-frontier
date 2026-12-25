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
def shear_transform(old,new,alpha):
    with old.open('rb') as f:
        h=list(struct.unpack('<h4i6f6fi',f.read(70)));desc=f.read(h[-1]);offset=f.tell()
    ident,nz,ny,ntr,nt=h[:5];dz,dy,dt,uh,hub,z0=h[5:11]
    assert (ident,nz,ny,ntr,nt)==(8,51,51,16,14000)
    z=np.r_[np.repeat(z0+np.arange(nz)*dz,ny),z0-np.arange(ntr)*dz]
    assert np.all(z>0) and abs(z[(nz//2)*ny+ny//2]-hub)<1e-4
    axis=np.array([math.cos(math.radians(8)),0.,math.sin(math.radians(8))])
    delta=uh*((z/hub)**alpha-(z/hub)**.2)
    dv=delta[:,None]*axis
    N=len(z);sc=np.array(h[11:16:2]);ofs=np.array(h[12:17:2])
    assert np.all(sc>0)
    a=np.memmap(old,dtype='<i2',mode='r',offset=offset,shape=(nt,N,3))
    lo=np.full(3,np.inf);hi=-lo
    for i in range(0,nt,200):
        q=(a[i:i+200].astype(float)-ofs)/sc+dv
        lo=np.minimum(lo,q.min((0,1)));hi=np.maximum(hi,q.max((0,1)))
    newsc=np.array(65530/np.maximum(hi-lo,1e-12),dtype=np.float32).astype(float)
    newofs=np.array(-32765-lo*newsc,dtype=np.float32).astype(float)
    newsc[1]=sc[1];newofs[1]=ofs[1]
    if alpha==.2:
        shutil.copyfile(old,new);newsc=sc;newofs=ofs
    else:
        for k in range(3): h[11+2*k]=newsc[k];h[12+2*k]=newofs[k]
        with new.open('xb') as f:
            f.write(struct.pack('<h4i6f6fi',*h));f.write(desc)
            for i in range(0,nt,200):
                q=(a[i:i+200].astype(float)-ofs)/sc+dv
                v=np.rint(q*newsc+newofs)
                assert v.min()>=-32768 and v.max()<=32767
                v=v.astype('<i2');v[:,:,1]=a[i:i+200,:,1];f.write(v.tobytes())
    b=np.memmap(new,dtype='<i2',mode='r',offset=offset,shape=(nt,N,3))
    max_error=0.;es=np.zeros((N,3));s0=np.zeros((N,3));s1=np.zeros((N,3));ss0=np.zeros((N,3));ss1=np.zeros((N,3))
    for i in range(0,nt,200):
        q=(a[i:i+200].astype(float)-ofs)/sc;w=(b[i:i+200].astype(float)-newofs)/newsc
        e=w-q-dv;max_error=max(max_error,float(np.max(abs(e))))
        assert np.array_equal(a[i:i+200,:,1],b[i:i+200,:,1])
        if i>=2000:
            es+=e.sum(0);s0+=q.sum(0);s1+=w.sum(0);ss0+=(q*q).sum(0);ss1+=(w*w).sum(0)
    n=12000
    sd0=np.sqrt(np.maximum(0,(ss0-s0*s0/n)/(n-1)));sd1=np.sqrt(np.maximum(0,(ss1-s1*s1/n)/(n-1)))
    quant=float(.5*np.max(1/newsc))
    assert max_error<=quant*1.01+1e-8 and np.max(abs(sd1-sd0))<=quant*1.02+1e-8
    center=(nz//2)*ny+ny//2
    assert np.max(abs((s1[center]-s0[center])/n))<=quant*1.01+1e-5
    idx=np.arange(nz)*ny+ny//2
    # Measure effective streamwise exponent, including original finite-window deviations.
    prof0=(s0[idx]/n)@axis;prof1=(s1[idx]/n)@axis
    assert np.all(prof0>0) and np.all(prof1>0)
    fitted0=float(np.polyfit(np.log(z[idx]/hub),np.log(prof0),1)[0])
    fitted1=float(np.polyfit(np.log(z[idx]/hub),np.log(prof1),1)[0])
    assert abs((fitted1-fitted0)-(alpha-.2))<.035,(fitted0,fitted1,alpha)
    del a,b
    return dict(alpha=alpha,base_alpha=.2,base_bts_sha256=sha(old),derived_bts_sha256=sha(new),axis_uvw=axis.tolist(),
        quantisation_max_error_mps=max_error,quantisation_half_step_bound_mps=quant,max_point_mean_error_mps=float(np.max(abs(es/n))),
        max_point_std_change_mps=float(np.max(abs(sd1-sd0))),hub_mean_before_mps=(s0[center]/n).tolist(),
        hub_mean_after_mps=(s1[center]/n).tolist(),hub_std_before_mps=sd0[center].tolist(),hub_std_after_mps=sd1[center].tolist(),
        fitted_grid_alpha_before=fitted0,fitted_grid_alpha_after=fitted1,
        grid_height_m=z[idx].tolist(),grid_streamwise_mean_before_mps=prof0.tolist(),grid_streamwise_mean_after_mps=prof1.tolist(),
        points=N,nt=nt,window='100<=t<700 s',method='Add deterministic power-law mean-speed difference along the fixed embedded 8 deg inflow axis; unchanged pointwise turbulent fluctuations within BTS quantisation.')

def run(prepared,method,data,work,caseid,base,alpha):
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
    shutil.copyfile(base/'TurbSim.log',w/'TurbSim.log')
    shutil.copyfile(base/'case.sum',w/'case.sum') # Original base generation summary; not a derived-field claim.
    assert 'TurbSim terminated normally' in (w/'TurbSim.log').read_text(errors='replace')
    tr=shear_transform(base/'case.bts',bts,alpha);dump(w/'shear_transform.json',tr)
    pre=field_stats(bts,expected);pre['shear_transform']=tr
    dump(w/'BTS_preflight.json',pre);print(json.dumps(pre),flush=True)
    assert np.isfinite(pre['mean_uvw_mps']).all() and pre['mean_speed_mps']>0
    # Do not reject a stochastic realization solely on finite-window mean/std.
    # Record the screening deviation and retain the seed for review; header and actual input checks remain hard gates.
    wind=dict(key=key,input_sha256=sha(w/'case.inp'),bts_sha256=pre['bts_sha256'],binary_sha256=native.binaries['TurbSim_x64.exe'][-1],
              URef_mps=float(row['speed_mps']),seed=int(row['seed']),model=row['model'],inflow_angle_deg=8.)
    dump(w/'wind.json',wind)
    native.prep(key)
    import re
    iw=(case/'DTU_10MW_InflowWind.dat').read_text()
    assert re.search(r'(?m)^\s*0(?:\.0*)?\s+VFlowAng\b',iw) and re.search(r'(?m)^\s*0(?:\.0*)?\s+PropagationDir\b',iw),iw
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
        scope='Independent 11.4 m/s NTM shear screen; fixed embedded 8-deg inflow and 0 yaw; no IEC certification.'))
    print('OPERATING_TRANSFER_COMPLETE',caseid,a['loads_sha256'],flush=True)

def main(prepared,method,data,out,code,seed):
    prepared,method,data,out,code=(p.resolve() for p in (prepared,method,data,out,code))
    sys.path[:0]=[str(code),str(method),str(method/'new21/wind'),str(code.parents[1])]
    import run_batch_shard as batch
    import transfer_new_wind as transfer
    rows=list(csv.DictReader((prepared/'candidate_matrix.csv').open(newline='')))
    row=next(r for r in rows if float(r['speed_mps'])==11.4 and r['model']=='NTM' and int(r['sample_index'])==seed)
    assert int(row['yaw_deg'])==0
    exp=json.loads((prepared/'manifest.json').read_text())['fields'][row['field_id']]
    inp=prepared/'inputs'/(row['field_id']+'.inp')
    assert sha(inp)==exp['sha256']
    from prepare_matrix import field
    assert float(field(inp.read_text(),'PLExp'))==.2 and float(field(inp.read_text(),'VFlowAng'))==8
    assert int(row['seed']) in (20261124,104729,130363)
    out.mkdir(exist_ok=False);base=out/'base';base.mkdir();results=out/'bundles';results.mkdir();receipts=out/'receipts';receipts.mkdir()
    scratch=out/'scratch';scratch.mkdir()
    shutil.copyfile(inp,base/'case.inp')
    batch.solve(data/'bin/alt_TurbSim_x64.exe',['case.inp'],base,base/'TurbSim.log',1200,'TurbSim terminated normally')
    basepre=field_stats(base/'case.bts',exp);dump(base/'BTS_preflight.json',basepre)
    assert abs(basepre['angle_deg']-8)<2
    for alpha in (.2,.1,.3):
        cid=f'U11p4_NTM_S{seed:02d}_A{int(alpha*100):02d}';root=scratch/cid
        try:
            run(prepared,method,data,root,row['id'],base,alpha)
            os.chdir(out)
            rep=json.loads((root/'pilot_receipt.json').read_text());rep['case_id']=cid
            rep['alpha']=alpha;rep['seed_index']=seed;rep['seed']=int(row['seed'])
            w=root/Path(rep['mapped_npz']).stem
            assert rep['BTS_preflight']['shear_transform']['base_bts_sha256']==basepre['bts_sha256']
            assert rep['controller_state']=='CONDITIONAL_CONTINUOUS_GENERATION'
            if alpha==.2:assert sha(w/'case.bts')==basepre['bts_sha256']
            src=transfer.drag.load_functions();z,v,dup=src.read(w/'case.bts',rep['BTS_preflight']['bts_sha256'])
            np.savez_compressed(root/'tower_wind_centerline.npz',height_m=z,velocity_uv_mps=v,time_s=np.arange(12000)*.05+100,source_bts_sha256=rep['BTS_preflight']['bts_sha256'])
            rep=batch.pack(root,w,rep,results,base)
            with np.load(root/rep['mapped_npz'],allow_pickle=False) as q:
                names=list(q['names']);ix=[names.index('R55_RNA_'+k) for k in ('FX','FY','FZ','MX','MY','MZ')]
                vals=q['values'][ix];assert vals.shape==(6,12000)
                rep['mapped_rna_abs_peak']=np.max(abs(vals),axis=1).tolist()
                rep['mapped_rna_mean']=vals.mean(1).tolist();rep['mapped_rna_std']=vals.std(1).tolist()
        except Exception as exc:
            os.chdir(out)
            rep=batch.error_record(dict(id=cid),exc,root,results)
            print(rep,flush=True)
        dump(receipts/(cid+'.json'),rep)
    assert sha(base/'case.bts')==basepre['bts_sha256']
    assert all(json.loads(p.read_text())['state']=='VERIFIED_TRANSFER' for p in receipts.glob('*.json'))
if __name__=='__main__':main(*map(Path,sys.argv[1:6]),int(sys.argv[6]))
