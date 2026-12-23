"""Reproduce the archived R47B v3.5.3 setup for the four off-rated wind fields.
Run in the same data directory as restore.py. No FE solver. Python 3.11+.
"""
import json,re,subprocess,hashlib,shutil,os,sys,zipfile,struct
from pathlib import Path as P
from restore import keys
from bts import hashfile

binaries={
    'TurbSim_x64.exe':('OpenFAST/openfast',174516625,'4dc06dd324d45663eef87ee445bc048d09df8e24641ea2624bd8d30e3559648b'),
    'openfast_x64.exe':('OpenFAST/openfast',161786442,'0cc8147fdda188365b8eacda8a831e74fafef59440d71185d66c3272af9e176a'),
    'libdiscon.dll':('NatLabRockies/ROSCO',75611214,'7aebb0d2166c0cc095d11c2b7bc13da136547c557b0f331dcdce84fe181802aa')
}

def setup():
    import requests
    P('bin').mkdir(exist_ok=True)
    for name,(slug,asset,expected) in binaries.items():
        p=P('bin')/('alt_'+name)
        if not p.is_file():
            r=requests.get('https://api.github.com/repos/'+slug+'/releases/assets/'+str(asset),
                           headers={'Accept':'application/octet-stream'},timeout=(20,160))
            r.raise_for_status()
            assert hashlib.sha256(r.content).hexdigest()==expected
            p.write_bytes(r.content)
        assert hashfile(p)==expected

def modify(p,k,value):
    s=p.read_text(encoding='utf-8-sig')
    pat=r'(?m)^(\s*)(?:"[^"\r\n]*"|[^ \t\r\n]+)([ \t]+'+re.escape(k)+r'(?=[ \t]|$)[^\r\n]*)'
    old=re.findall(r'(?m)^\s*("[^"\r\n]+"|\S+)[ \t]+'+re.escape(k)+r'(?=[ \t]|$)',s)
    assert len(old)==1,(k,old)
    s,n=re.subn(pat,lambda m:m[1]+str(value)+m[2],s)
    assert n==1
    p.write_text(s,encoding='utf8')
    return [p.name,k,old[0],str(value)]

def prep(key):
    w=P(key);zroot=P('sources/blade-aero')
    case=w/'case';case.mkdir(exist_ok=True,parents=True)
    assert not (case/'DTU_10MW_RWT.outb').exists()
    with zipfile.ZipFile(zroot/'original-inputs.zip') as z:
        assert z.testzip() is None
        for item in z.namelist():
            assert (case/item).resolve().is_relative_to(case.resolve())
        z.extractall(case)
    entries=json.loads((zroot/'source_receipt.json').read_bytes())['inputs']
    assert len(entries)==17
    for item in entries:assert hashfile(case/item['name'])==item['sha256']
    fst=case/'DTU_10MW_RWT.fst'
    ifw=case/'DTU_10MW_InflowWind.dat'
    ed=case/'DTU_10MW_RWT_ElastoDyn.dat'
    ad=case/'Rotor/DTU_10MW_RWT_AeroDyn15.dat'
    srv=case/'Control/DTU_10MW_RWT_ServoDyn.dat'
    edits=[(fst,'AeroFile','"Rotor/DTU_10MW_RWT_AeroDyn15.dat"'),(fst,'TMax',700.0),(fst,'TStart',100),
           (fst,'DT_Out',0.05),(fst,'OutFileFmt',2),(ifw,'WindType',3),(ifw,'FileName_BTS','"new_wind.bts"'),
           (srv,'DLL_FileName','"libdiscon.dll"')]
    for i in (1,2,3):
        f='BldFile(%d)'%i
        val=re.search(r'(?m)^\s*("[^"\r\n]+"|\S+)[ \t]+'+re.escape(f),ed.read_text())[1]
        path=val.strip('"').replace('\\','/')
        if path.startswith('../Rotor/'):
            path=path[3:]
            edits.append((ed,f,'"'+path+'"'))
        assert (case/path).is_file()
    changes=[modify(*args) for args in edits]
    text=ad.read_text(encoding='utf-8-sig')
    assert re.search(r'(?im)^\s*false\s+TwrAero\b',text) and 'BldNd_BladesOut' not in text
    pos=re.search(r'(?m)^END[^\r\n]*',text)
    channels=['RtAero'+c+a for a in 'hi' for c in ['Fx','Fy','Fz','Mx','My','Mz']]
    text=(text[:pos.start()]+''.join('"'+n+'"\n' for n in channels)+text[pos.start():pos.end()]+
          '\n---------------------- NODE OUTPUTS --------------------------------------------\n'
          '3 BldNd_BladesOut\n99 BldNd_BlOutNd\nOutList\n"Fx"\n"Fy"\n"Mm"\n"Fn"\n"Ft"\n"Fl"\n"Fd"\n"VRel"\n"Alpha"\nEND\n')
    ad.write_text(text,encoding='utf8')
    dll=P('bin/alt_libdiscon.dll')
    assert hashfile(dll)==binaries['libdiscon.dll'][-1]
    shutil.copyfile(dll,case/'Control/libdiscon.dll')
    log=dict(original_files_checked=len(entries),edits=changes,channels=channels,
             inputs={p.relative_to(case).as_posix():hashfile(p) for p in (fst,ifw,ed,srv,ad)},
             controller_sha256=hashfile(dll),solver_sha256=binaries['openfast_x64.exe'][-1])
    (w/'input.json').write_text(json.dumps(log,indent=2))
    return log

def audit(key):
    import numpy as np
    w=P(key);outb=w/'case/DTU_10MW_RWT.outb'
    raw=outb.read_bytes()
    fid,width,n,nt,t0,dt=struct.unpack_from('<hhii dd',raw)
    assert (fid,width,n,nt)==(4,12,1387,12001) and abs(dt-.05)<1e-10 and abs(t0-100)<1e-8
    off=28
    sc=np.frombuffer(raw,"<f4",n,off).astype(float);off+=4*n
    ofs=np.frombuffer(raw,"<f4",n,off).astype(float);off+=4*n
    off+=4+struct.unpack_from("<i",raw,off)[0]
    def labels(o):
        return [raw[o+i*width:o+(i+1)*width].decode().strip() for i in range(n+1)]
    names=labels(off);off+=(n+1)*width
    units=labels(off);off+=(n+1)*width
    assert len(set(names))==n+1 and len(raw)==off+nt*n*2 and np.all(sc!=0)
    data=np.frombuffer(raw,"<i2",nt*n,off).reshape(nt,n)
    vals={};bound={}
    for a in 'hi':
        idx=[names.index('RtAero'+k+a) for k in ['Fx','Fy','Fz','Mx','My','Mz']]
        assert [units[j] for j in idx]==['(N)']*3+['(N-m)']*3
        q=np.array(idx)-1
        vals[a]=(data[:,q].astype(float)-ofs[q])/sc[q]
        bound[a]=.5/np.abs(sc[q])
        assert np.all(np.isfinite(vals[a]))
    out=dict(key=key,solver='OpenFAST 3.5.3',duration_s=700,first_s=t0,dt_s=dt,samples=nt,channels=n,
             bts_sha256=hashfile(w/'case/new_wind.bts'),outb_sha256=hashfile(outb),log_sha256=hashfile(w/'openfast.log'))
    for tag,pick,margin in [('F_N',slice(0,3),2.),('M_Nm',slice(3,6),30.)]:
        err=np.max(abs(np.linalg.norm(vals['i'][:,pick],axis=1)-np.linalg.norm(vals['h'][:,pick],axis=1)))
        lim=sum(np.linalg.norm(bound[a][pick]) for a in 'hi')+margin
        assert err<=lim,(tag,err,lim)
        out[tag]={'max_norm_error':float(err),'R47B_limit':float(lim)}
    columns=['Wind1VelX','RotSpeed','BldPitch1','GenPwr']
    t=np.arange(nt)*dt+t0
    extra=[]
    for name in columns:
        j=names.index(name)-1
        series=(data[:,j].astype(float)-ofs[j])/sc[j]
        out[name]={'unit':units[j+1],'min':float(series.min()),'max':float(series.max()),'mean':float(series.mean())}
        extra.append(series)
    out['mean_Fx_N']=float(vals['i'][:,0].mean())
    names6=['RtAero'+c+'i' for c in ['Fx','Fy','Fz','Mx','My','Mz']]
    np.savetxt(w/'rotor.csv',np.column_stack([t,vals['i'],*extra]),delimiter=',',
               header=','.join(['time_s',*names6,*columns]),comments='',fmt='%.17g')
    out['csv_sha256']=hashfile(w/'rotor.csv')
    (w/'fast.json').write_text(json.dumps(out,indent=2))
    print(key,'verified',out['outb_sha256'],flush=True)

def run(key):
    assert key in keys
    w=P(key);case=w/'case'
    receipt=json.loads((w/'wind.json').read_bytes())
    # Use the new realization for BOTH endpoints and rotor. Preserve archive differences.
    assert receipt['key']==key and hashfile(w/'case.bts')==receipt['bts_sha256']
    assert hashfile(w/'case.inp')==hashfile(P('sources/native')/key/'case.inp')==receipt['input_sha256']
    assert 'TurbSim terminated normally' in (w/'TurbSim.log').read_text(errors='replace') and (w/'case.bts').stat().st_size==219828166
    exe=P('bin/alt_openfast_x64.exe').resolve()
    assert hashfile(exe)==binaries['openfast_x64.exe'][-1]
    if not (w/'openfast.log').is_file():
        prep(key)
        wind=case/'new_wind.bts'
        if not wind.exists():os.link(w/'case.bts',wind)
        assert hashfile(wind)==receipt['bts_sha256']
        with (w/'openfast.log').open('xb') as log:
            r=subprocess.run([str(exe),'DTU_10MW_RWT.fst'],cwd=case,stdout=log,stderr=subprocess.STDOUT)
            assert r.returncode==0
    assert 'OpenFAST terminated normally' in (w/'openfast.log').read_text(errors='replace')
    audit(key)

if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg=='setup':setup()
        elif arg=='prepare':
            for k in keys:print(k,prep(k)['inputs'])
        else:run(arg)
