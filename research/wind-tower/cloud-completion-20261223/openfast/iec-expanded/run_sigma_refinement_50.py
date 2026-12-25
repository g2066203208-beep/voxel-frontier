"""Six independent parked 50m/s streamwise turbulence sensitivity cases: same archived seeds, yaw 0 deg."""
from pathlib import Path as P
import csv, json, hashlib, struct, re, zipfile, sys, os
import numpy as np
prepared,method,data,out,reuse,oldroot,code=map(lambda s:P(s).resolve(),sys.argv[1:8])
seed=int(sys.argv[8]); assert seed in (1,2,3)
sys.path.insert(0,str(code))
import run_batch_shard as batch
oldhash={1:'c3202535d3dd36f764b178368e95139beeb20d72f140ddd81aaca6c2a9ca6222',2:'a7db37c7592d5525136a450f84814b8a360b747dcb949db552be17fe98f6d172',3:'30561089ca71f7f62f2a5745fb06a0906816b23f6fc6670dafa7e76fb1614b88'}
bundlehash={1:'781c0e73371b1771a4b8424b4c9c78ee6f79d3326c95727a15b9cddeaa79eeac',2:'073a314f510bc379779e678ea86b7c94546810f12bfdbb99bcfdd242c92caddf',3:'89baecc5692ba970f824e5247112a6a18583ffce4a0228408de0b452bae9d32e'}
prefix=f'U50_1EWM50_S{seed:02d}'
neg=next(oldroot.rglob(prefix+'_YM8.zip'));assert batch.sha(neg)==bundlehash[seed]
with zipfile.ZipFile(neg) as z:
    original_ed=z.read('native/case/DTU_10MW_RWT_ElastoDyn.dat').decode()
    original_log=z.read('native/openfast.log')
    prior=json.loads(z.read('report.json'))
assert prior['BTS_preflight']['bts_sha256']==oldhash[seed]
original_make=batch.make_parked_field
def restore_field(*args):
    bts,pre=original_make(*args)
    if batch.sha(bts)!=oldhash[seed]:
        # TurbSim BTS header records date/time; recover only the original header
        # string from the original OpenFAST log, then require complete byte identity.
        raw=bts.read_bytes(); n=struct.unpack_from('<i',raw,66)[0]
        assert 0<n<1000, n
        fresh=raw[70:70+n]
        print('Generated BTS metadata:',fresh,flush=True)
        # Rebuild the COMPLETE metadata string, not the substring starting at
        # TurbSim.  Preserve the exact newly generated version/prefix, and
        # recover the old date/time from the original archived solver output.
        stamp=rb'\d{1,2}-[A-Za-z]{3}-\d{4}\s+at\s+\d{2}:\d{2}:\d{2}'
        m_fresh=re.search(stamp,fresh)
        assert m_fresh, fresh
        flat=re.sub(rb'\s+',b' ',original_log)
        candidates=[]
        for m in re.finditer(stamp,flat):
            date=re.sub(rb'\s+',b' ',m.group())
            candidates.append(fresh[:m_fresh.start()]+date+fresh[m_fresh.end():])
            # Fortran may blank-pad the single-digit day.
            if re.match(rb'\d-',date):
                for pad in (b'0',b' '):
                    candidates.append(fresh[:m_fresh.start()]+pad+date+fresh[m_fresh.end():])
        print('Archived timestamp candidates:',len(set(candidates)),flush=True)
        found=None
        for x in dict.fromkeys(candidates):
            candidate=raw[:66]+struct.pack('<i',len(x))+x+raw[70+n:]
            if hashlib.sha256(candidate).hexdigest()==oldhash[seed]:
                found=candidate;break
        assert found is not None, 'HOLD: regenerated field does not match original entire BTS; no mixed-field comparison'
        bts.write_bytes(found)
        pre['bts_sha256']=oldhash[seed]
        pre['field_origin']='reconstructed exact original BTS bytes including archived timestamp; SHA matches'
        batch.dump(bts.parent/'BTS_preflight.json',pre)
    assert batch.sha(bts)==pre['bts_sha256']==oldhash[seed]
    assert pre['research_preflight_pass']
    print('Original field recovered exactly:',seed,flush=True)
    return bts,pre

# Existing base input sigma=0.11*50=5.5. External reference envelope TI=8.0–12.2%
# (Wiley 2025 Table 4; not a local site measurement). Range 2.1m/s, step 0.525.
# Perturb fluctuations along the prescribed 8° streamwise axis, at each grid point.
# All times retain their original spatial/spectral phase; means over 100–700 s
# exactly preserved up to BTS quantisation. Original immutable file never edited.
import math, shutil
factor=float(sys.argv[9]); assert factor in (4.975/5.5,6.025/5.5)
tag='SIG4975' if factor<1 else 'SIG6025'
def transform(old,new):
    with old.open('rb') as f:
        raw=f.read(70); h=list(struct.unpack('<h4i6f6fi',raw)); desc=f.read(h[-1]); offset=f.tell()
    ident,nz,ny,ntr,nt=h[:5]; N=nz*ny+ntr
    assert (ident,nz,ny,ntr,nt)==(8,51,51,16,14000)
    sc=np.array(h[11:16:2]); ofs=np.array(h[12:17:2]); assert np.all(sc>0)
    a=np.memmap(old,dtype='<i2',mode='r',offset=offset,shape=(nt,N,3))
    # Mean of exactly the output evaluation window; pointwise wind shear preserved.
    axis=np.array([math.cos(math.radians(8)),0.,math.sin(math.radians(8))])
    mean=np.zeros(N); count=0
    for i in range(2000,nt,200):
        q=(a[i:min(i+200,nt)].astype(float)-ofs)/sc
        mean+=(q@axis).sum(axis=0);count+=q.shape[0]
    mean/=count; assert count==12000
    def desired(i):
        q=(a[i:min(i+200,nt)].astype(float)-ofs)/sc
        d=(q@axis-mean)*(factor-1)
        return q+d[...,None]*axis
    lo=np.full(3,np.inf); hi=-lo
    for i in range(0,nt,200):
        q=desired(i);lo=np.minimum(lo,q.min((0,1)));hi=np.maximum(hi,q.max((0,1)))
    # Quantize with margin, using unchanged original Y integers and scale/offset.
    # Set float32 header coefficients first; use those exact values for encoding.
    newsc=np.array(65530/np.maximum(hi-lo,1e-12),dtype=np.float32).astype(float)
    newofs=np.array(-32765-lo*newsc,dtype=np.float32).astype(float)
    newsc[1]=sc[1];newofs[1]=ofs[1]
    for k in range(3): h[11+2*k]=newsc[k];h[12+2*k]=newofs[k]
    with new.open('xb') as f:
        f.write(struct.pack('<h4i6f6fi',*h));f.write(desc)
        for i in range(0,nt,200):
            q=desired(i);v=np.rint(q*newsc+newofs)
            assert v.min()>=-32768 and v.max()<=32767
            v=v.astype('<i2');v[:,:,1]=a[i:min(i+200,nt),:,1];f.write(v.tobytes())
    b=np.memmap(new,dtype='<i2',mode='r',offset=offset,shape=(nt,N,3))
    max_err=0.; mean_delta=np.zeros((N,3)); old_ss=np.zeros(N);new_ss=np.zeros(N)
    transverse_err=0.
    for i in range(0,nt,200):
        q=(a[i:min(i+200,nt)].astype(float)-ofs)/sc
        w=(b[i:min(i+200,nt)].astype(float)-newofs)/newsc
        e=w-q; qstar=desired(i)
        max_err=max(max_err,float(np.max(abs(w-qstar))))
        transverse_err=max(transverse_err,float(np.max(abs(e-(e@axis)[...,None]*axis))))
        assert np.array_equal(a[i:min(i+200,nt),:,1],b[i:min(i+200,nt),:,1])
        if i>=2000:
            mean_delta+=e.sum(axis=0);old_ss+=((q@axis-mean)**2).sum(axis=0);new_ss+=((w@axis-mean)**2).sum(axis=0)
    max_mean=float(np.max(abs(mean_delta/count)))
    ratio=np.sqrt(new_ss/old_ss)
    max_ratio_err=float(np.max(abs(ratio-factor)))
    quant=float(.5*np.max(1/newsc))
    assert max_err<=quant*1.01+1e-8 and transverse_err<quant*1.6 and max_mean<=quant*1.01+1e-8 and max_ratio_err<.0003
    center=(nz//2)*ny+ny//2
    del a,b
    return dict(axis_uvw=axis.tolist(),factor=factor,reference_sigma_mps=5.5,target_nominal_sigma_mps=5.5*factor,
        reference_interval_mps=[4.0,6.1],reference_source='Wiley et al. 2025 Table 4, Humboldt Bay DLC6.1, TI 8.0 to 12.2%; external reference not JiaYu data',
        quantisation_max_error_mps=max_err,quantisation_half_step_bound_mps=quant,max_per_point_mean_error_mps=max_mean,
        max_transverse_change_mps=transverse_err,max_sigma_ratio_error=max_ratio_err,
        hub_streamwise_std_before_mps=float(np.sqrt(old_ss[center]/(count-1))),
        hub_streamwise_std_after_mps=float(np.sqrt(new_ss[center]/(count-1))),
        evaluated_points=N,nt=nt,analysis_window='100<=t<700 s',original_bts_sha256=batch.sha(old),modified_bts_sha256=batch.sha(new))
def make_modified(prepared,expected,row,data,root,reuse):
    old,pre=restore_field(prepared,expected,row,data,root,reuse)
    assert pre['bts_sha256']==oldhash[seed]
    assert abs(pre['angle_deg']-8)<0.2,pre
    new=root/'perturbed.bts'; receipt=transform(old,new);assert batch.sha(old)==oldhash[seed]
    # Original case.inp continues to document generation of exact archived base;
    # transformation receipt records actual changed input. No false claim TurbSim created perturbed field.
    adjusted=dict(expected);adjusted['target_sigma_mps']=float(expected['target_sigma_mps'])*factor
    newpre=batch.operating.field_stats(new,adjusted)
    # field_stats' projected mean sigma approximates prescribed streamwise axis;
    # exact gate uses transform() on the original 8-degree frame, all 2617 points.
    assert newpre['research_preflight_pass'],newpre
    newpre.update(field_origin='Exact archived base BTS SHA verified, then only streamwise fluctuations scaled',
        original_field_preflight=pre,transform=receipt,actual_input_sha256=batch.sha(root/'case.inp'))
    batch.dump(root/'BTS_preflight.json',newpre);batch.dump(root/'sigma_transform.json',receipt)
    print('STREAMWISE PERTURBATION VERIFIED',json.dumps(receipt),flush=True)
    # Preserve both input and transformed BTS only during run; base reproducible by exact hash.
    return new,newpre
batch.make_parked_field=make_modified
original_prep=batch.parked_prep
def prep(case,data,row,bts):
    identity=original_prep(case,data,row,bts)
    for k,v in prior['actual_modified_inputs'].items():
        if not k.endswith('ElastoDyn.dat'):assert identity[k]==v,(k,identity[k],v)
    def no_yaw(t):
        return re.sub(r'(?m)^\s*[-+0-9.eE]+(?=\s+NacYaw\b)','<yaw>',t.replace('\r\n','\n'))
    assert no_yaw((case/'DTU_10MW_RWT_ElastoDyn.dat').read_text())==no_yaw(original_ed)
    iw=(case/'DTU_10MW_InflowWind.dat').read_text()
    assert re.search(r'(?m)^\s*0\s+VFlowAng\b',iw) and re.search(r'(?m)^\s*0\s+PropagationDir\b',iw)
    return identity
batch.parked_prep=prep
matrix=prepared/'candidate_matrix.csv'
with matrix.open(encoding='utf-8',newline='') as f:
    reader=csv.DictReader(f); fields=reader.fieldnames; rows=list(reader)
src=next(r for r in rows if r['id']==prefix+'_YM8')
assert src['field_id']==prefix and src['speed_mps']=='50'
cid=prefix+'_Y0_'+tag
row=dict(src,id=cid,yaw_deg='0'); rows=[r for r in rows if r['id']!=cid]+[row]
with matrix.open('w',encoding='utf-8',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(rows)
batch.run(prepared,method,data,out,[cid],reuse)
r=json.loads((out/'receipts'/(cid+'.json')).read_text());assert r['state']=='VERIFIED_TRANSFER',r
assert r['BTS_preflight']['transform']['original_bts_sha256']==oldhash[seed]
assert r['BTS_preflight']['transform']['factor']==factor
p=out/'bundles'/(cid+'.zip');assert batch.sha(p)==r['bundle_sha256']
# Actual mapped fields with exactly same outputs/window as yaw.
with zipfile.ZipFile(p) as z:
    import io
    q=np.load(io.BytesIO(z.read('loads.npz')),allow_pickle=False)
    assert q['values'].shape==(150,12000)
    assert list(q['names'][-6:])==['R55_RNA_'+k for k in ('FX','FY','FZ','MX','MY','MZ')]
    v=q['values'][-6:]
    result=dict(cid=cid,seed_index=seed,factor=factor,units=['N','N','N','Nm','Nm','Nm'],
        mapped_rna_abs_peak=np.max(abs(v),axis=1).tolist(),mapped_rna_mean=v.mean(1).tolist(),
        mapped_rna_std=v.std(1).tolist(),joint_force_peak_N=r['transfer']['joint_external_force_horizontal_peak_N'],
        joint_moment_peak_Nm=r['transfer']['joint_external_moment_horizontal_peak_Nm'],
        scope='Controlled local sigma perturbation; no Abaqus; compare to fixed-yaw 0 deg baseline with identical original BTS SHA.')
batch.dump(out/'receipts'/'metrics.json',result)
print(json.dumps(result),flush=True)
