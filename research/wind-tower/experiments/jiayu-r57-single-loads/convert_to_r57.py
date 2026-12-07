"""R57 one-case frozen input, not a structural solve."""
import json,re,struct,hashlib,zipfile
from pathlib import Path
import numpy as np

def sha(p):
    with open(p,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def fields(p):
    with p.open('rb') as f:
        h=struct.unpack('<h4i6f6fi',f.read(70));f.read(h[-1]);off=f.tell()
    pid,nz,ny,ntr,nt=h[:5];dz,dy,dt,us,hub,z0=h[5:11]
    assert (pid,nz,ny)==(8,51,51) and ntr>=16 and nt>=14000 and abs(dt-.05)<1e-7
    assert p.stat().st_size==off+nt*3*(nz*ny+ntr)*2
    a=np.memmap(p,dtype='<i2',mode='r',offset=off,shape=(nt,nz*ny+ntr,3))[2000:14000]
    sc=np.array(h[11:16:2]);ofs=np.array(h[12:17:2]);assert np.all(sc!=0)
    ct=a[:,:nz*ny].reshape(len(a),nz,ny,3)[:,:,ny//2,:2]
    v=np.concatenate([a[:,nz*ny+1:,:2],ct],axis=1)
    z=np.r_[z0-np.arange(1,ntr)*dz,z0+np.arange(nz)*dz]
    i=np.argsort(z);z=z[i];v=(v[:,i].astype(float)-ofs[:2])/sc[:2]
    assert 0<z[0]<2 and z[-1]>158 and np.all(np.diff(z)>0)
    return z,v

def read_fe(p):
    with zipfile.ZipFile(p) as z:
        lock=json.loads(z.read('R57/sha256.json'))
        d={}
        for n in ['prefix.inc','structure.inc','NTM_FULL_step.inc']:
            data=z.read('R57/data/'+n)
            assert hashlib.sha256(data).hexdigest()==lock['data/'+n]
            d[n]=data
    return d

def textamp(k,t,y):
    p=[f'{a:.5f},{b:.12e}' for a,b in zip(t,y)]
    s='\n'.join(','.join(p[i:i+4]) for i in range(0,len(p),4))
    q=np.fromstring(s.replace('\n',','),sep=',').reshape(-1,2)
    assert np.max(abs(t-q[:,0]))<1e-8 and np.allclose(y,q[:,1],rtol=6e-13,atol=1e-10)
    return f'*Amplitude, name={k}, time=STEP TIME\n'+s+'\n'

def convert(bts,t,gi,source,out):
    import sys
    sys.path.insert(0,str(source))
    from tower_drag import geom,integrate
    d=read_fe(source/'R57.zip')
    # R57 contains real Abaqus nodes. Infer diameters and exact z directly from this deck.
    g=geom(d['prefix.inc']); assert len(g)==36
    z,v=fields(bts)
    assert t.shape==(12001,) and np.allclose(t,100+np.arange(12001)*.05,rtol=0,atol=1e-7)
    assert gi.shape==(12001,6) and np.isfinite(gi).all()
    t=t[:-1]-100;gi=gi[:-1]
    fs,ms,area=integrate(g,z,v,4)
    lo=np.array([k[1][0] for k in g]);hi=np.array([k[1][-1] for k in g]);dz=(hi-lo)[None,:,None]
    up=(ms-fs*lo[None,:,None])/dz;low=fs-up
    errf=float(np.max(abs(low+up-fs)));errm=float(np.max(abs(low*lo[None,:,None]+up*hi[None,:,None]-ms)))
    assert errf<1e-7 and errm<1e-6
    ramp=np.clip(t/10,0,1);ramp=ramp*ramp*(3-2*ramp)
    # OpenFAST inertial (u,v,up) -> R57 (v,up,u); proper cyclic rotation.
    F=gi[:,:3][:,[1,2,0]]; M=gi[:,3:][:,[1,2,0]]
    Q=np.array([0,160,0]);P=np.array([0,161.36880577351,-7.0729823564514])
    MR=M+np.cross(P-Q,F)
    transport=float(np.max(abs(M+np.cross(P,F)-MR-np.cross(Q,F))))
    assert transport<1e-5
    src=d['NTM_FULL_step.inc'].decode('ascii')
    def card_set(name):
        pat=rb'(?im)^\*Nset, nset='+name.encode()+rb',([^\r\n]*)\r?\n([^*]+)(?=^\*)'
        q=re.search(pat,d['prefix.inc'])
        if q is None: raise ValueError('missing '+name)
        raw=[int(x) for x in re.findall(rb'\d+',q[2])]
        if b'generate' in q[1].lower():
            assert len(raw)%3==0
            n=sum((raw[j+1]-raw[j])//raw[j+2]+1 for j in range(0,len(raw),3))
        else:n=len(set(raw))
        return n,q[1].decode()
    specs=re.findall(r'(?im)^\*Cload, op=NEW, amplitude=([^\r\n]+)\r?\n([^,]+), *([136245]), *([^\r\n]+)',src)
    assert len(specs)==150
    vals={}
    for j,(part,_,_) in enumerate(g,1):
        for suf,forces in [('L',low[:,j-1]),('U',up[:,j-1])]:
            name=f'R46_{j:02d}_{suf}'
            n,tag=card_set(name)
            assert 'instance='+part.lower()+'-1' in tag.lower() and n>=8,(name,tag,n)
            expected={name+'_D1':(3,1),name+'_D3':(1,-1)}
            for key,(dof,sign) in expected.items():
                q=next(x for x in specs if x[0]==key)
                assert q[1]==name and int(q[2])==dof and abs(float(q[3])*n-sign)<5e-6,(q,n)
            vals[name+'_D1']=forces[:,0]*ramp
            vals[name+'_D3']=-forces[:,1]*ramp
    for j,(s,w) in enumerate(zip(['FX','FY','FZ','MX','MY','MZ'],np.column_stack([F,MR]).T),1):
        vals['R55_RNA_'+s]=w*ramp
        assert ('R55_RNA_'+s,'SET_RNA_RP',str(j),'1.') in specs
    assert set(vals)=={a for a,_,_,_ in specs}
    assert all(np.isfinite(x).all() and x[0]==0 for x in vals.values())
    with (out/'R57_9p343881_NTM_S01_FULL.inp').open('wb') as f:
        f.write(d['prefix.inc'].rstrip()+b'\n')
        for k,s in vals.items():f.write(textamp(k,t,s).encode('ascii'))
        f.write(d['structure.inc'].rstrip()+b'\n')
        f.write(src.replace('DYN_NTM_FULL','DYN_9P343881_NTM_S01').encode('ascii'))
    nms=list(vals);np.savetxt(out/'applied_load_amplitudes.csv',np.column_stack([t]+[vals[k] for k in nms]),delimiter=',',fmt='%.10g',header='step_time_s,'+','.join(nms),comments='')
    q=out/'R57_9p343881_NTM_S01_FULL.inp'
    (out/'fe_load_audit.json').write_text(json.dumps(dict(BTS_sha256=sha(bts),input_sha256=sha(q),lowest_resolved_wind_height_m=float(z[0]),near_ground_assumption='zero at ground, interpolate to lowest tower output',time_points=len(t),interval_s=.05,first_s=0,last_s=float(t[-1]),tower_amplitudes=144,rotor_amplitudes=6,segment_force_abs_error_N=errf,segment_moment_abs_error_Nm=errm,reference_point_translation_abs_error_Nm=transport,tower_Cd=.5,rho_kg_m3=1.225,rotor_mapping='nominal hub position; not exact moving hub transport',native_Abaqus_Data_Check=False),indent=2))
