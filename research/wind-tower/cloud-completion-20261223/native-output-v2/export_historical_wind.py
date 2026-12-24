"""Independent historical evidence audit. Read existing bytes; never run a solver.
One case per job. Explicitly distinguish full array readback, reconstruction with
summary comparison, and partial CSV-only evidence. Fail closed for hash mismatch.
"""
from pathlib import Path as P
import csv,hashlib,io,json,os,struct,sys,traceback,zipfile,time
import numpy as np
import requests
import importlib.util
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def loadj(p):return json.loads(p.read_bytes())
def dump(p,x):p.write_text(json.dumps(x,indent=2,allow_nan=False,ensure_ascii=False)+'\n',encoding='utf-8')
def check(ok,msg):
    if not ok:raise ValueError(msg)
def canon(b,h):
    for v in (b,b.replace(b'\r\n',b'\n'),b.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')):
        if sha(v)==h:return v
    raise ValueError(('hash mismatch',sha(b),h))
def exact(p,h):return canon(p.read_bytes(),h)
def member(z,name,h=None):
    candidates=[n for n in z.namelist() if n==name or n.endswith('/'+name)]
    if h is not None:
        found=[]
        for n in candidates:
            b=z.read(n)
            if sha(b)==h:found.append((n,b))
        check(len(found)>=1,('member hash not found',name,h,candidates))
        return found[0]
    check(len(candidates)==1,('ambiguous member',name,candidates))
    return candidates[0],z.read(candidates[0])
def outb(b):
    kind,width,n,nt,t0,dt=struct.unpack_from('<hhiidd',b)
    check(kind==4 and n in (1381,1387) and nt==12001 and abs(t0-100)<1e-9 and abs(dt-.05)<1e-9,'OUTB header')
    sc,sh=np.frombuffer(b,dtype='<f4',count=2*n,offset=28).reshape(2,n).astype(float)
    off=28+8*n;length=struct.unpack_from('<i',b,off)[0]
    check(b'v3.5.3' in b[off+4:off+4+length],'solver version')
    off+=4+length
    names,units=[[x.decode().strip() for x in a] for a in np.frombuffer(b,dtype='S%d'%width,count=2*(n+1),offset=off).reshape(2,n+1)]
    off+=2*(n+1)*width
    check(len(b)==off+nt*n*2 and len(set(names))==n+1,'OUTB length and channels')
    a=np.frombuffer(b,dtype='<i2',offset=off).reshape(nt,n)
    def get(keys):
        j=np.array([names.index(k)-1 for k in keys]);check(np.all(sc[j]!=0),'OUTB scaling')
        v=(a[:,j].astype(float)-sh[j])/sc[j]
        check(np.isfinite(v).all(),'nonfinite OUTB')
        return v
    keys=['RtAero'+k+a+'i' for k in 'FM' for a in 'xyz']
    check(all(k in names for k in keys),'global six rotor channels absent')
    check([units[names.index(k)] for k in keys]==['(N)']*3+['(N-m)']*3,'rotor units')
    series=get(keys+['Wind1VelX','RotSpeed','BldPitch1','GenPwr'])
    return series,dict(channels=n,samples=nt,time=[t0,t0+dt*(nt-1)],dt=dt,bytes=len(b),sha256=sha(b))
def stats(a):
    return [dict(mean=float(x.mean()),std=float(x.std(ddof=1)),minimum=float(x.min()),maximum=float(x.max()),peak_abs=float(abs(x).max())) for x in a.T]
def rotor_loads(a):
    x=a[:-1,[1,2,0,4,5,3]]
    x=np.array([[float(format(v,'.12e')) for v in row] for row in x])
    F=x[:,:3];M=x[:,3:]+np.cross(np.array([0.,1.36880577351,-7.0729823564514]),F)
    t=np.arange(12000)*.05;s=np.minimum(1,t/10);r=s*s*(3-2*s)
    return np.c_[F,M]*r[:,None]
def mapped(a,tower):
    r=rotor_loads(a);s=np.minimum(1,np.arange(12000)*.05/10);ramp=s*s*(3-2*s)
    with np.load(io.BytesIO(tower),allow_pickle=False) as x:
        l=x['lower_uv_N'];u=x['upper_uv_N'];lo=x['z_lower_m'];hi=x['z_upper_m'];t=x['time_s']
        check(l.shape==u.shape==(12000,36,2) and np.max(abs(t-(100+np.arange(12000)*.05)))<1e-8,'tower dimensions/time')
        check(lo[0]==0 and hi[-1]==158 and np.allclose(lo[1:],hi[:-1]),'tower section levels')
        w=np.stack((l,u),axis=2).reshape(12000,144)*np.tile([1,-1],72)
    names=[f'R46_{j:02d}_{side}_D{d}' for j in range(1,37) for side in ('L','U') for d in (1,3)]+['R55_RNA_'+k for k in ('FX','FY','FZ','MX','MY','MZ')]
    return names,np.c_[w*ramp[:,None],r].T
def compare_npz(b,names,v):
    with np.load(io.BytesIO(b),allow_pickle=False) as q:
        check(q['values'].shape==(150,12000),'NPZ shape')
        check(np.max(abs(q['time_s']-np.arange(12000)*.05))<1e-8,'NPZ time')
        idx=[list(q['names']).index(k) for k in names]
        old=q['values'][idx]
        err=np.max(abs(old-v),axis=1)/np.maximum(1,np.max(abs(old),axis=1))
        check(float(err.max())<1e-8,('150-channel reconstruction error',float(err.max())))
        return dict(array_values_checked=int(v.size),max_normalized_error=float(err.max()),npz_sha256=sha(b))
def peak_compare(v,expected):
    calc=np.max(abs(v[-6:]),axis=1)
    old=np.r_[expected['RNA_Fxyz_abs_max_N'],expected['RNA_Mxyz_abs_max_Nm']]
    err=float(np.max(abs(calc-old)/np.maximum(1,abs(old))))
    check(err<1e-8,('historical 6-channel peak mismatch',err))
    return err
def validate_fast(a,b,f):
    check(sha(b)==f['outb_sha256'],'OUTB SHA')
    for i,k in enumerate(('Wind1VelX','RotSpeed','BldPitch1','GenPwr'),6):
        x=a[:,i];ref=f[k]
        check(np.allclose([x.min(),x.max(),x.mean()],[ref['min'],ref['max'],ref['mean']],rtol=1e-9,atol=1e-8),k)
    check(np.isclose(a[:,0].mean(),f['mean_Fx_N'],rtol=1e-9),'mean thrust')
def check_bts(b,ref):
    check(sha(b)==ref,'BTS SHA')
    h=struct.unpack('<h4i6f6fi',b[:70])
    typ,nz,ny,ntr,nt=h[:5];off=70+h[-1]
    check((typ,nz,ny,ntr,nt)==(8,51,51,16,14000),'BTS header')
    check(len(b)==off+nt*3*(nz*ny+ntr)*2 and abs(h[7]-.05)<1e-7,'BTS size')
    return dict(bytes=len(b),sha256=sha(b),grid=[nz,ny,ntr],samples=nt)
def get_volumes(manifest,dst):
    x=loadj(manifest);token=os.environ['GH_TOKEN']
    with dst.open('xb') as out:
        for p in x['parts']:
            for i in range(3):
                url=p['url']
                q=requests.get(url,params={'audit':int(time.time())},headers={'Authorization':'Bearer '+token,'Accept':'application/octet-stream','X-GitHub-Api-Version':'2022-11-28'},timeout=(20,180))
                if q.ok and len(q.content)==p['size'] and sha(q.content)==p['digest'].split(':')[1]:
                    out.write(q.content);print('volume verified',p['id'],p['size'],flush=True);break
                if i==2:raise RuntimeError(('draft archive unavailable or mismatched',p['id'],q.status_code,len(q.content)))
    check(dst.stat().st_size==x['size'] and digest(dst)==x['sha256'],'joined archive SHA')
    return x['sha256']
def find_archived_npz(z,h):
    candidates=[n for n in z.namelist() if n.endswith('.npz')]
    for n in candidates:
        b=z.read(n)
        if sha(b)==h:return n,b
    return None,None
def read_samples(a):
    return [dict(time_s=100+i*.05,axial_force_N=float(a[i,0]),wind_mps=float(a[i,6]),rpm=float(a[i,7]),pitch_deg=float(a[i,8]),power_kW=float(a[i,9])) for i in (0,1,2,200,6000,12000)]
def run(case,hist,archive,source,current,output):
    speed,model=case.split('_');speed=speed[1:];model='1ETM' if model=='ETM' else 'NTM'
    key='native-full-'+speed+'-'+model
    hist=hist/'research/wind-tower/manuscript-history/2026-12-20-multispeed'
    cloud=current/'research/wind-tower/cloud-completion-20261223/openfast/iec-expanded'
    old=current/'research/wind-tower/etm-transfer-20261223'
    pub=source/'public/thesis-studio/wind-figures'
    rated=archive/'research/wind-tower/manuscript-history/2026-12-19-advisor-scope/wind_readback/archives'
    oldref={x['case']:x for x in loadj(hist/'results/wind_transfer.json')['actions']}
    rep=dict(case_id=case,speed_mps=float(speed),model=model,solver_rerun=False,native_outb_read=False,full_bts_read=False,complete_mapped_npz_read=False,scope='')
    out=output/(case+'.json');output.mkdir(exist_ok=True,parents=True)
    try:
        if speed=='10':
            p=cloud/'recovery-results/51293221161'/('U10_'+model+'_S01');ref=loadj(p/'report.json')
            check(digest(p/'native_evidence.zip')==ref['evidence_zip_sha256'],'native archive SHA')
            with zipfile.ZipFile(p/'native_evidence.zip') as z:
                for n,h in ref['member_sha256'].items():check(sha(z.read(n))==h,n)
                b=z.read('native/case/DTU_10MW_RWT.outb');a,h=outb(b);f=loadj(p/'report.json')
                check(h['sha256']==f['native_output_sha256'],'native OUTB expected')
                tower=z.read('native/paired_endpoint_loads.npz')
                check(sha(tower)==f['transfer']['endpoint_sha256'],'tower SHA')
                names,v=mapped(a,tower);n=(p/'loads.npz').read_bytes()
                check(sha(n)==ref['mapped_npz_sha256']==sha(z.read('loads.npz')),'NPZ SHA')
                rep.update(native_outb_read=True,complete_mapped_npz_read=True,outb=h,array_check=compare_npz(n,names,v),samples=read_samples(a),native_statistics=stats(a),peak_error=peak_compare(v,ref['transfer']),scope='All mapped values independently reconstructed from OUTB and exact archived tower endpoints; full BTS was verified during recovery run 51293221161, not redownloaded here.',state='PASS_MAPPED_ARRAY_READBACK')
        elif speed in ('15','24') and model=='NTM':
            p=hist/'new21/wind'/key;f=loadj(p/'fast.json');t=loadj(p/'transfer.json')
            raw=exact(p/'rotor.csv',f['csv_sha256']);log=exact(p/'openfast.log',f['log_sha256'])
            check(b'OpenFAST terminated normally' in log,'native log')
            d=np.loadtxt(io.BytesIO(raw),delimiter=',',skiprows=1)
            check(d.shape==(12001,11) and np.max(abs(d[:,0]-(100+np.arange(12001)*.05)))<1e-8 and np.isfinite(d).all(),'CSV data')
            a=d[:,1:];r=rotor_loads(a)
            cols=list(csv.DictReader((p/'columns.csv').open(newline='')))
            check(len(cols)==150 and len({x['channel'] for x in cols})==150,'150 channel statistics')
            calc=np.max(abs(r),axis=0);peaks=np.array([float(x['peak_abs']) for x in cols[-6:]])
            e=float(np.max(abs(calc-peaks)/np.maximum(1,abs(peaks))));check(e<1e-8,'RNA peak compare')
            for i,k in enumerate(('Wind1VelX','RotSpeed','BldPitch1','GenPwr'),6):
                x=a[:,i];ref=f[k];check(np.allclose([x.min(),x.max(),x.mean()],[ref['min'],ref['max'],ref['mean']],rtol=1e-9,atol=1e-8),k)
            rep.update(state='PARTIAL_NATIVE_CSV_VERIFIED',csv_sha256=sha(raw),log_sha256=sha(log),samples=read_samples(a),native_statistics=stats(a),rna_reconstructed_values=r.size,rna_peak_normalized_error=e,recorded_mapped_npz_sha256=t['loads_sha256'],scope='Verified complete numerical rotor CSV and native completion log; rederived six RNA channels and checked all six archived peaks. Original OUTB, BTS and final mapped NPZ not located remotely; 144 tower arrays NOT independently read.')
        elif speed in ('15','24') and model=='1ETM':
            ref=next(x for x in loadj(old/'verified_reports.json') if x['speed_mps']==float(speed));p=old/('raw_transfer_'+speed+'_mps.zip')
            check(digest(p)==ref['raw_archive_sha256'],'ETM archive SHA')
            with zipfile.ZipFile(p) as z:
                check(z.testzip() is None,'ETM CRC')
                n,b=member(z,'DTU_10MW_RWT.outb',ref['fast']['outb_sha256']);a,h=outb(b);validate_fast(a,b,ref['fast'])
                n,tower=member(z,'paired_endpoint_loads.npz',ref['transfer']['endpoint_sha256'])
                names,v=mapped(a,tower)
                n,q=find_archived_npz(z,ref['transfer']['loads_sha256']);check(q is not None,'archived mapped NPZ missing')
                rep.update(state='PASS_MAPPED_ARRAY_READBACK',native_outb_read=True,complete_mapped_npz_read=True,outb=h,array_check=compare_npz(q,names,v),samples=read_samples(a),native_statistics=stats(a),peak_error=peak_compare(v,ref['transfer']),scope='ETM archived OUTB, tower endpoints and final mapped NPZ read and independently reconstructed. Full BTS was exact-hash restored in prior run, not restored again here.')
        elif speed=='11.4':
            ref=oldref[speed+'-'+model];p=rated/('r47b-'+model+'-outputs.zip')
            expected={'NTM':'57ca2bc8619a4259d99965303da66da2008c45a214b7a5844a9c797609a05da3','1ETM':'ee369e094483c919686865548fae6af68838ace235231cf8d790b7d6f7ae9621'}
            check(digest(p)==expected[model],'rated raw archive SHA')
            with zipfile.ZipFile(p) as z:n,b=member(z,'DTU_10MW_RWT.outb',ref['outb_sha256'])
            a,h=outb(b)
            tower=(pub/'tower-drag/timeseries'/(key+'_endpoint_loads.npz')).read_bytes()
            check(sha(tower)==ref['tower_sha256'],'rated tower SHA')
            names,v=mapped(a,tower)
            rows=[x for x in csv.DictReader((hist/'baseline/rated_channel_checks.csv').open()) if x['case']==speed+'-'+model]
            oldpeak={x['name']:float(x['reference_peak_abs']) for x in rows}
            check(len(oldpeak)==150,'rated 150 archived peaks')
            new=np.max(abs(v),axis=1);expected=np.array([oldpeak[n] for n in names])
            e=float(np.max(abs(new-expected)/np.maximum(1,abs(expected))))
            check(e<1e-8,('rated all 150 channel peaks',e))
            rep.update(state='PASS_RECONSTRUCTED_150_PEAKS',native_outb_read=True,outb=h,reconstructed_values=int(v.size),all_150_peak_normalized_error=e,samples=read_samples(a),native_statistics=stats(a),peak_error=peak_compare(v,ref),scope='Read exact historical global-axis OUTB used by original FE transfer, reconstructed 150x12000, checked every archived channel peak; original Abaqus amplitude deck not downloaded here, no claim of fresh pointwise deck comparison.')
        else:
            ref=oldref[speed+'-'+model];p=hist/'windcheck'/key;f=loadj(p/'fast.json')
            raw=exact(p/'openfast.log',f['log_sha256']);check(b'OpenFAST terminated normally' in raw,'native log')
            rep['archive_expected']=ref
            dst=P('historical-native.zip')
            zsha=get_volumes(hist/'assets'/('R52_'+key+'_20261220.zip.volumes.json'),dst)
            rep['archive_sha256']=zsha
            with zipfile.ZipFile(dst) as z:
                check(z.testzip() is None,'native ZIP CRC')
                # Whole archive checksum manifest is authoritative; do not infer names of arbitrary arrays.
                for n,h in json.loads(z.read('checksums.json')).items():
                    with z.open(n) as stream:check(hashlib.file_digest(stream,'sha256').hexdigest()==h,n)
                n,b=member(z,'DTU_10MW_RWT.outb',ref['outb_sha256']);a,h=outb(b);validate_fast(a,b,f)
                n,bt=member(z,'case.bts',ref['bts_sha256']);rep['BTS']=check_bts(bt,ref['bts_sha256']);rep['full_bts_read']=True
                rep.update(native_outb_read=True,outb=h,samples=read_samples(a),native_statistics=stats(a))
                try:
                    n,tower=member(z,'paired_endpoint_loads.npz',ref['tower_sha256'])
                except ValueError:
                    # Native archive can omit the subsequent tower arrays. Re-integrate exact stored BTS.
                    src=pub/'tower-drag/calculate_tower_drag.py';gfile=pub/'tower-drag/geometry.csv'
                    P('case.bts').write_bytes(bt)
                    bsrc=exact(src,'ace2e7446090b518beaa9b6b2654314f60b3e84f189cdd23cc2f506cc498e870')
                    gbytes=exact(gfile,'4d70f6399cfc7c8cf59ceff4d525fc82e3e372de8f04201b7207511c9367188a')
                    P('drag.py').write_bytes(bsrc)
                    spec=importlib.util.spec_from_file_location('drag',P('drag.py'));mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);mod.selftest()
                    sections={}
                    for q in csv.DictReader(io.StringIO(gbytes.decode('utf-8-sig'))):sections.setdefault(q['part'],[]).append([float(q['z_m']),float(q['outer_diameter_m'])])
                    g=[(k,*np.array(q).T) for k,q in sections.items()]
                    lo=np.array([q[0] for _,q,_ in g]);hi=np.array([q[-1] for _,q,_ in g]);zv,vel,dup=mod.read(P('case.bts'),ref['bts_sha256'])
                    F,M,A=mod.integrate(g,zv,vel,3);F5,M5,_=mod.integrate(g,zv,vel,5)
                    check(np.max(abs(F-F5))/max(1,np.max(abs(F5)))<.002,'tower quadrature')
                    up=(M-lo[None,:,None]*F)/(hi-lo)[None,:,None];low=F-up
                    check(np.max(abs(low+up-F))<1e-8 and np.max(abs(low*lo[None,:,None]+up*hi[None,:,None]-M))<1e-6,'tower balance')
                    mem=io.BytesIO();np.savez_compressed(mem,time_s=100+np.arange(12000)*.05,part=np.array(list(sections)),z_lower_m=lo,z_upper_m=hi,lower_uv_N=low,upper_uv_N=up);tower=mem.getvalue()
                    rep['tower_reintegrated_from_exact_BTS']=True
                names,v=mapped(a,tower);e=peak_compare(v,ref);n,q=find_archived_npz(z,ref['npz_sha256'])
                rep.update(reconstructed_values=int(v.size),peak_error=e)
                if q is not None:
                    rep.update(complete_mapped_npz_read=True,array_check=compare_npz(q,names,v),state='PASS_MAPPED_ARRAY_READBACK',scope='Exact source archive, BTS, OUTB and final NPZ verified; 1.8m mapped values compared.')
                else:
                    rep.update(state='PASS_NATIVE_BTS_RECONSTRUCTED',scope='Original multi-volume ZIP, member hashes, full exact BTS and OUTB read, 150x12000 loads reconstructed and RNA peaks verified; final NPZ held in separate signed archive not downloaded in this job.')
    except Exception as e:
        rep.update(state='HOLD_READBACK',error=repr(e),traceback=traceback.format_exc(),scope='Actual archive access or independent check failed; retain all historical evidence, do not fabricate completion.')
    # Preserve actual reconstructed signed 150-channel values, only on accepted audit.
    # This is a new numerical transfer file from the verified historical sources, not a claim
    # that the original missing final NPZ byte stream was recovered.
    if rep['state'] in ('PASS_MAPPED_ARRAY_READBACK','PASS_RECONSTRUCTED_150_PEAKS','PASS_NATIVE_BTS_RECONSTRUCTED'):
        check(v.shape==(150,12000) and len(set(names))==150 and np.isfinite(v).all() and np.all(v[:,0]==0),'mapped history shape')
        p=output/(case+'.npz')
        np.savez_compressed(p,names=np.array(names),time_s=np.arange(12000)*.05,values=v,speed_mps=float(speed),turbulence=model)
        with np.load(p,allow_pickle=False) as z:
            check(np.array_equal(z['values'],v) and np.array_equal(z['names'],names),'export round trip')
        rep['exported_load_npz_sha256']=digest(p)
        rep['exported_values']=int(v.size)
    dump(out,rep);print(json.dumps(rep,ensure_ascii=False),flush=True)
if __name__=='__main__':run(sys.argv[1],*map(P,sys.argv[2:]))
