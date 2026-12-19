"""Read R47B Actions outputs and audit their relationship to blade-aero and R54 exports.

With --prepare NTM.zip 1ETM.zip, validate the original Actions zips, and preserve
only the three research outputs listed in MEMBERS. Without arguments, audit the
long-term research archives without requiring the temporary Actions download.
"""
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
import hashlib,io,json,requests,struct,sys
import numpy as np
root=Path(__file__).resolve().parent
repo='g2066203208-beep/voxel-frontier'
ref='255a8f9c5ab4187ac61144dfd511aadcf413a33a'
files='https://raw.githubusercontent.com/'+repo+'/'+ref+'/public/thesis-studio/'
action_run=45616279438
artifacts={
 'NTM':(15023014362,'00b7c9631de1fa40a569c64fd84be1b0b38a3757e5af6065390253f0afc3ec73'),
 '1ETM':(15024656047,'8b8b68c9a17aaebc4c6b3e508f63078dd12879a0fb76698c2949b91d16c257fa')}
MEMBERS=['case/DTU_10MW_RWT.outb','global_hub_wrench.csv','global_wrench_receipt.json']
def get(file):
    r=requests.get(files+file,timeout=60)
    r.raise_for_status()
    return r.content
def sha(b):return hashlib.sha256(b).hexdigest()
def decode(b):
    fid,L,n,k,t0,dt=struct.unpack_from('<hhiidd',b)
    assert fid==4 and n==1387 and k==12001 and abs(t0-100)<1e-10 and abs(dt-.05)<1e-10
    scales,shifts=np.frombuffer(b,dtype='<f4',count=2*n,offset=28).reshape(2,n).astype(float)
    start=28+8*n
    length=struct.unpack_from('<i',b,start)[0]
    assert b'v3.5.3' in b[start+4:start+4+length]
    start+=4+length
    names=[x.decode().strip() for x in np.frombuffer(b,dtype='S%d'%L,count=n+1,offset=start)]
    packed=np.frombuffer(b,dtype='<i2',offset=start+(n+1)*L*2).reshape(k,n)
    def channels(axis):
        cols=[names.index('RtAero'+c+j+axis)-1 for c in 'FM' for j in 'xyz']
        return (packed[:,cols].astype(float)-shifts[cols])/scales[cols],np.abs(.5/scales[cols])
    return t0+np.arange(k)*dt,channels('h'),channels('i')
def data(b):
    x=np.loadtxt(io.StringIO(b.decode('utf-8-sig').replace('\r','')),skiprows=1,delimiter=',')
    assert x.shape==(12001,7)
    return x
def check_case(c,archive,detail):
    with ZipFile(archive) as z:
        assert sorted(z.namelist())==sorted(MEMBERS)
        b,csv,receipt=[z.read(key) for key in MEMBERS]
    receipt=json.loads(receipt)
    assert receipt['case']==c
    rec=rotation['cases'][c]
    assert sha(b)==receipt['source_sha256']==rec['source_outb_sha256']
    assert sha(csv)==receipt['global_csv_sha256']==rec['source_csv_sha256']
    t,(hub,dh),(inertial,di)=decode(b)
    reference=get('wind-figures/blade-aero/'+c+'/rotor_aero_wrench.csv')
    assert sha(reference)==next(x for x in rated if x['case']==c)['csv_sha256']
    axes=get('inp-archive/R54_GLOBAL_WRENCH/'+c+'_R44_axes_moving_hub.csv')
    assert sha(axes)==rec['rotated_csv_sha256']
    x,y,z=data(reference),data(csv),data(axes)
    for a in (x,y,z):
        assert np.max(abs(a[:,0]-t))<1e-8
    hub_diff=np.max(abs(hub-x[:,1:]),axis=0)
    # prepare_global_output.py rotates each triple (x,y,z) to (x,z,-y).
    # R54 then rotates (X,Y,Z) to (-Z,Y,X). The composition is (y,z,x).
    raw_axis_difference=np.max(abs(inertial-y[:,1:]),axis=0)
    first=inertial[:,[0,2,1,3,5,4]]*np.array([1,1,-1]*2)
    inertial_diff=np.max(abs(first-y[:,1:]),axis=0)
    rotated=np.column_stack((-y[:,3],y[:,2],y[:,1],-y[:,6],y[:,5],y[:,4]))
    axis_diff=np.max(abs(rotated-z[:,1:]),axis=0)
    direct_diff=np.max(abs(inertial[:,[1,2,0,4,5,3]]-z[:,1:]),axis=0)
    assert np.max(hub_diff)==0 and np.max(inertial_diff)<1e-5 and np.max(axis_diff)==0 and np.max(direct_diff)<1e-5
    idx=(slice(None,3),slice(3,None))
    diff=[np.max(abs(np.linalg.norm(hub[:,j],axis=1)-np.linalg.norm(inertial[:,j],axis=1))) for j in idx]
    bounds=[np.linalg.norm(dh[j])+np.linalg.norm(di[j]) for j in idx]
    assert np.all(np.array(diff)<np.array(bounds))
    print(c,hub_diff,inertial_diff,axis_diff,diff,bounds,flush=True)
    detail.update(output_zip=archive.name,output_zip_sha256=sha(archive.read_bytes()),output_bytes=archive.stat().st_size,
        samples=len(t),channels=1387,global_outb_sha256=sha(b),global_csv_sha256=sha(csv),r54_csv_sha256=sha(axes),
        hub_axis_outb_to_blade_aero_csv_max_abs_error_N_Nm=hub_diff.tolist(),
        unmapped_different_axes_not_error_N_Nm=raw_axis_difference.tolist(),
        mapped_inertial_axis_outb_to_r47b_csv_max_abs_error_N_Nm=inertial_diff.tolist(),
        mapped_inertial_axis_outb_to_r54_csv_max_abs_error_N_Nm=direct_diff.tolist(),
        r47b_to_r54_axis_rotation_max_abs_error_N_Nm=axis_diff.tolist(),
        hub_inertial_norm_max_abs_error_N_Nm=diff,combined_half_step_bound_N_Nm=bounds)
    return detail
if __name__=='__main__':
    outputs=root/'archives'
    prepared=root/'r47b_sources.json'
    preparation=len(sys.argv)>1
    if preparation:
        assert len(sys.argv)==4 and sys.argv[1]=='--prepare'
        info={}
        outputs.mkdir(exist_ok=True)
        for i,(c,(ident,digest)) in enumerate(artifacts.items()):
            path=Path(sys.argv[i+2])
            assert sha(path.read_bytes())==digest
            with ZipFile(path) as z:
                assert z.testzip() is None
                wind=json.loads(z.read('run_config.json'))['wind_sha256']
                members={k:sha(z.read(k)) for k in z.namelist()}
                with ZipFile(outputs/('r47b-'+c+'-outputs.zip'),'w') as out:
                    for key in MEMBERS:
                        out.writestr(ZipInfo(key),z.read(key),compress_type=ZIP_DEFLATED,compresslevel=6)
            info[c]=dict(id=ident,name='r47b-global-'+c+'-700s',source_zip_sha256=digest,
                         bytes=path.stat().st_size,member_digests=members,wind_sha256_from_config=wind)
        prepared.write_text(json.dumps(dict(repo=repo,run=action_run,artifacts=info),indent=2)+'\n')
    else:
        info=json.loads(prepared.read_text())['artifacts']
    bts=json.loads((root/'bts.json').read_text())['records']
    rated=json.loads((root/'rated_aero.json').read_text())['results']
    rotation=json.loads(get('inp-archive/R54_GLOBAL_WRENCH/receipt.json'))
    results=[]
    for c,(ident,digest) in artifacts.items():
        assert info[c]['id']==ident and info[c]['source_zip_sha256']==digest
        assert info[c]['wind_sha256_from_config']==next(x for x in bts if x['case']=='rated_'+c)['manifest_sha256']
        archive=outputs/('r47b-'+c+'-outputs.zip')
        with ZipFile(archive) as z:
            for k in MEMBERS:assert sha(z.read(k))==info[c]['member_digests'][k]
        results.append(check_case(c,archive,dict(case=c,action_artifact_id=ident)))
    (root/'r47b.json').write_text(json.dumps(dict(ref=ref,run=action_run,
        rotation='OpenFAST (x,y,z) -> R47B (x,z,-y) -> R54 (y,z,x), both force and moment',
        results=results),indent=2)+'\n')
