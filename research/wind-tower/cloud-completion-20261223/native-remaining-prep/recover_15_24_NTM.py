"""Recover historical 15/24 m/s NTM full loads without re-solving OpenFAST.
Only accept exact original BTS SHA after restoring descriptive timestamp bytes.
All six rotor channels originate from the old completed solver CSV. No substitute wind.
"""
from pathlib import Path as P
import csv,hashlib,importlib.util,json,math,os,re,shutil,struct,subprocess,sys
import numpy as np
def sha(b):return hashlib.sha256(b).hexdigest()
def fsha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def js(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def dump(p,x):p.write_text(json.dumps(x,indent=2,allow_nan=False)+'\n',encoding='utf8')
def canonical(p,h):
    raw=p.read_bytes()
    for x in (raw,raw.replace(b'\r\n',b'\n'),raw.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')):
        if sha(x)==h:return x
    raise RuntimeError(('source bytes mismatch',p,h))
def run(history,source,basis,exe,speed,out):
    out.mkdir(parents=True,exist_ok=False);history=history.resolve();exe=exe.resolve()
    work=out/'scratch';work.mkdir()
    w=js(history/'wind.json');f=js(history/'fast.json');tr=js(history/'transfer.json')
    assert w['key']==f['key']==tr['key']=='native-full-%d-NTM'%speed
    assert w['bts_sha256']==f['bts_sha256']==tr['bts_sha256']
    assert fsha(exe)==w['binary_sha256']=='4dc06dd324d45663eef87ee445bc048d09df8e24641ea2624bd8d30e3559648b'
    inp=canonical(history/'case.inp',w['input_sha256']);(work/'case.inp').write_bytes(inp)
    rot=canonical(history/'rotor.csv',f['csv_sha256'])
    oldlog=canonical(history/'openfast.log',f['log_sha256'])
    assert b'OpenFAST terminated normally' in oldlog
    with (out/'restoration_TurbSim.log').open('wb') as log:
        q=subprocess.run([str(exe),'case.inp'],cwd=work,stdout=log,stderr=subprocess.STDOUT,timeout=3600)
    assert q.returncode==0 and 'TurbSim terminated normally' in (out/'restoration_TurbSim.log').read_text(errors='replace')
    path=work/'case.bts';b=path.read_bytes()
    n=struct.unpack_from('<i',b,66)[0];desc=b[70:70+n].decode('ascii')
    want=w['bts_sha256'];before=sha(b);good=b if before==want else None
    pat=r'\d{2}-[A-Za-z]{3}-\d{4}\s+at\s+\d{2}:\d{2}:\d{2}'
    dates=[]
    for name in ('case.sum','TurbSim.log','openfast.log'):
        for m in re.findall(pat,(history/name).read_text(errors='replace')):
            if m not in dates:dates.append(m)
    for dt in dates:
        d=re.sub(pat,dt,desc).encode('ascii')
        if len(d)==n:
            x=b[:70]+d+b[70+n:]
            if sha(x)==want:good=x;break
    dump(out/'field_restore.json',dict(expected_sha256=want,before_sha256=before,old_dates=dates,description=desc,exact_match=good is not None))
    assert good is not None,('HOLD: no exact historical wind match; do not combine new wind with old rotor',want,before)
    path.write_bytes(good);del b,good
    gfile=out/'geometry.csv';gfile.write_bytes(canonical(source/'geometry.csv','4d70f6399cfc7c8cf59ceff4d525fc82e3e372de8f04201b7207511c9367188a'))
    sfile=out/'calculate_tower_drag.py';sfile.write_bytes(canonical(source/'calculate_tower_drag.py','ace2e7446090b518beaa9b6b2654314f60b3e84f189cdd23cc2f506cc498e870'))
    spec=importlib.util.spec_from_file_location('drag',sfile);drag=importlib.util.module_from_spec(spec);spec.loader.exec_module(drag);drag.selftest()
    geom={}
    with gfile.open(encoding='utf-8-sig',newline='') as fp:
        for r in csv.DictReader(fp):geom.setdefault(r['part'],[]).append([float(r['z_m']),float(r['outer_diameter_m'])])
    g=[(k,*np.array(v).T) for k,v in geom.items()]
    lo=np.array([z[0] for _,z,_ in g]);hi=np.array([z[-1] for _,z,_ in g]);assert len(g)==36 and lo[0]==0 and hi[-1]==158 and np.array_equal(lo[1:],hi[:-1])
    z,v,dup=drag.read(path,want)
    F,M,area=drag.integrate(g,z,v,3);F5,M5,_=drag.integrate(g,z,v,5)
    errf=float(np.max(abs(F-F5))/max(1.,np.max(abs(F5))));errm=float(np.max(abs(M-M5))/max(1.,np.max(abs(M5))))
    assert max(errf,errm)<.002
    upper=(M-lo[None,:,None]*F)/(hi-lo)[None,:,None];lower=F-upper
    assert np.max(abs(upper+lower-F))<1e-8
    assert np.max(abs(upper*hi[None,:,None]+lower*lo[None,:,None]-M))<1e-6
    t=np.arange(12000)*.05
    data={}
    for name,q in [('L',lower),('U',upper)]:
        for j in range(36):
            data['R46_%02d_%s_D1'%(j+1,name)]=q[:,j,0]
            data['R46_%02d_%s_D3'%(j+1,name)]=-q[:,j,1]
    a=np.loadtxt(__import__('io').BytesIO(rot),delimiter=',',skiprows=1)
    assert a.shape==(12001,11) and np.max(abs(a[:-1,0]-(100+t)))<1e-8
    r=np.array([[float(format(x,'.12e')) for x in rr] for rr in a[:-1,[2,3,1,5,6,4]]])
    force=r[:,:3];hub=np.array([0.,161.36880577351,-7.0729823564514]);rp=np.array([0.,160.,0.])
    moment=r[:,3:]+np.cross(hub-rp,force)
    for k,q in zip(['FX','FY','FZ','MX','MY','MZ'],np.c_[force,moment].T):data['R55_RNA_'+k]=q
    assert fsha(basis)=='28606531f7d696a1f1f48c19211c3f882746565ce1de49b23f0fbd3343d96873'
    with np.load(basis,allow_pickle=False) as m:names=m['names']
    assert set(names)==set(data) and len(names)==150
    s=np.minimum(1,t/10);values=np.stack([data[str(n)] for n in names])*(s*s*(3-2*s))
    assert values.shape==(150,12000) and np.isfinite(values).all()
    # Check all 150 archived numerical statistics, not only RNA peaks.
    with (history/'columns.csv').open(encoding='utf-8-sig',newline='') as fp:old={r['channel']:r for r in csv.DictReader(fp)}
    assert set(old)==set(names)
    errors=[];checks=[]
    for n,row in zip(names,values):
        n=str(n);rr=old[n];calc={'minimum':float(row.min()),'maximum':float(row.max()),'peak_abs':float(abs(row).max()),'mean':float(row.mean()),'std_ddof1':float(row.std(ddof=1))}
        e=max(abs(v-float(rr[k]))/max(1.,float(rr['peak_abs'])) for k,v in calc.items());assert e<1e-9,(n,e)
        j=int(abs(row).argmax());assert abs(t[j]-float(rr['time_peak_abs_s']))<1e-7 or abs(abs(row[int(round(float(rr['time_peak_abs_s'])/.05))])-calc['peak_abs'])<1e-8*max(1.,calc['peak_abs'])
        errors.append(e);checks.append(dict(channel=n,max_normalized_stat_difference=e,peak_abs=calc['peak_abs'],source_peak_abs=float(rr['peak_abs'])))
    p=out/('native-full-%d-NTM.npz'%speed);np.savez_compressed(p,names=names,time_s=t,values=values,speed_mps=float(speed),turbulence='NTM')
    np.savez_compressed(out/'tower_wind_centerline.npz',height_m=z,velocity_uv_mps=v,time_s=t+100,source_bts_sha256=want)
    with (out/'channel_check.csv').open('w',newline='',encoding='utf-8') as fp:
        writer=csv.DictWriter(fp,fieldnames=list(checks[0]));writer.writeheader();writer.writerows(checks)
    for name in ('wind.json','fast.json','transfer.json','tower.json','case.inp','case.sum','columns.csv','rotor.csv','openfast.log','TurbSim.log'):shutil.copy2(history/name,out/name)
    receipt=dict(status='VERIFIED_EXACT_BTS_RECONSTRUCTED_150_CHANNELS',speed_mps=speed,source_bts_sha256=want,source_outb_sha256=f['outb_sha256'],source_rotor_csv_sha256=f['csv_sha256'],source_npz_sha256=tr['loads_sha256'],new_npz_sha256=fsha(p),original_npz_byte_identical=fsha(p)==tr['loads_sha256'],native_openfast_rerun=False,original_outb_recovered=False,numeric_values=values.size,max_channel_stat_normalized_difference=max(errors),quadrature_rel_force=errf,quadrature_rel_moment=errm,scope='Exact historical BTS reconstructed and hashed; old completed native rotor CSV and tower integration, no new OpenFAST solve. All archived channel statistics and time of peaks checked. If NPZ SHA differs, do not assert all old samples byte-identical.')
    dump(out/'completion.json',receipt)
    shutil.rmtree(work)
    print(json.dumps(receipt,indent=2),flush=True)
if __name__=='__main__':run(P(sys.argv[1]),P(sys.argv[2]),P(sys.argv[3]),P(sys.argv[4]),int(sys.argv[5]),P(sys.argv[6]))
