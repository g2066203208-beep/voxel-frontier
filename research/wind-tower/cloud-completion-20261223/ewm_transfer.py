"""Restore original EWM wind fields and transfer existing native loads.
No OpenFAST rerun. No Abaqus solve. Fail closed if wind-field identity cannot be proven.
"""
from pathlib import Path as P
import csv, hashlib, json, math, os, re, shutil, struct, subprocess, sys, zipfile
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from numpy.polynomial.legendre import leggauss

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def readj(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def writej(p,obj): p.write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
def normpeak(a): return float(np.linalg.norm(a,axis=1).max())
def stable_source(p,expected):
    b=p.read_bytes()
    for x in [b,b.replace(b'\r\n',b'\n'),b.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')]:
        if hashlib.sha256(x).hexdigest()==expected: return x
    raise ValueError(('source hash mismatch',str(p)))
def geometry(p):
    rows={}
    for r in csv.DictReader(p.read_text(encoding='utf-8-sig').splitlines()):
        rows.setdefault(r['part'],[]).append([float(r['z_m']),float(r['outer_diameter_m'])])
    g=[(k,*np.array(v).T) for k,v in rows.items()]
    lo=np.array([z[0] for _,z,_ in g]);hi=np.array([z[-1] for _,z,_ in g])
    assert len(g)==36 and lo[0]==0 and hi[-1]==158 and np.array_equal(lo[1:],hi[:-1])
    assert all(np.all(np.diff(z)>0) and np.min(d)>0 for _,z,d in g)
    return g,lo,hi

def restore_bts(p,exe):
    wanted=readj(p/'bts_hash.json')
    if isinstance(wanted,list): assert len(wanted)==1;wanted=wanted[0]
    wanted=wanted['Hash'].lower()
    assert re.fullmatch('[0-9a-f]{64}',wanted)
    with (p/'restoration.log').open('wb') as log:
        q=subprocess.run([str(exe.resolve()),'ewm.inp'],cwd=p,stdout=log,stderr=subprocess.STDOUT)
    assert q.returncode==0 and 'TurbSim terminated normally' in (p/'restoration.log').read_text(errors='replace')
    b=(p/'ewm.bts').read_bytes(); n=struct.unpack_from('<i',b,66)[0]
    desc=b[70:70+n].decode('ascii')
    pat=r'\d{2}-[A-Za-z]{3}-\d{4}\s+at\s+\d{2}:\d{2}:\d{2}'
    good=b if hashlib.sha256(b).hexdigest()==wanted else None
    candidates=[]
    for fn in ['turbsim.log','ewm.sum','openfast.log','DTU_10MW_RWT.sum','DTU_10MW_RWT.out']:
        if (p/fn).exists():
            for s in re.findall(pat,(p/fn).read_text(errors='replace')):
                if s not in candidates: candidates.append(s)
    for dt in candidates:
        v=re.sub(pat,dt,desc).encode('ascii')
        if len(v)==n:
            q=b[:70]+v+b[70+n:]
            if hashlib.sha256(q).hexdigest()==wanted: good=q;break
    assert good is not None,('HOLD: regenerated field does not match exact original BTS SHA256',wanted,hashlib.sha256(b).hexdigest(),desc,candidates)
    (p/'ewm.bts').write_bytes(good)
    return wanted,{'original_bts_sha256':wanted,'regenerated_before_description_restore':hashlib.sha256(b).hexdigest(),'numerical_payload_sha256':hashlib.sha256(good[70+n:]).hexdigest(),'description_restored':good!=b,'openfast_rerun':False}

def rotor(p,identity):
    txt=(p/'DTU_10MW_RWT.out').read_text().splitlines()
    i=next(i for i,l in enumerate(txt) if l.split()[:1]==['Time'])
    keys=txt[i].split();units=txt[i+1].split();d=np.loadtxt(txt[i+2:])
    keys6=['RtAero'+k+a+'i' for k in 'FM' for a in 'xyz']
    idx=[keys.index(k) for k in keys6]
    assert [units[j] for j in idx]==['(N)']*3+['(N-m)']*3
    t=d[:,0];assert len(t)==12001 and np.max(abs(t-(100+np.arange(12001)*.05)))<1e-7
    assert np.isfinite(d).all()
    for name,val in [('NacYaw',15),('Azimuth',30),('RotSpeed',0),('BldPitch1',90),('BldPitch2',90),('BldPitch3',90)]:assert np.max(abs(d[:,keys.index(name)]-val))<.05
    # Use packed binary where available; compare independently against native text.
    raw=(p/'DTU_10MW_RWT.outb').read_bytes()
    kind=struct.unpack_from('<h',raw)[0]
    if kind==4:
        kind,width,n,nt,t0,dt=struct.unpack_from('<hhiidd',raw);start=28
    elif kind==2:
        n,nt,t0,dt=struct.unpack_from('<iidd',raw,2);width=10;start=26
    else: raise ValueError(('unsupported native output binary format',kind))
    assert nt==12001 and abs(t0-100)<1e-8 and abs(dt-.05)<1e-8
    sc,shift=np.frombuffer(raw,dtype='<f4',count=2*n,offset=start).reshape(2,n).astype(float)
    off=start+8*n;length=struct.unpack_from('<i',raw,off)[0]
    assert b'v3.5.3' in raw[off+4:off+4+length]
    off+=4+length
    h=np.frombuffer(raw,dtype='S%d'%width,count=2*(n+1),offset=off).reshape(2,n+1)
    names,un=[[x.decode().strip() for x in row] for row in h]
    assert names[0]=='Time'
    ix=np.array([names.index(k) for k in keys6]);assert [un[j] for j in ix]==['(N)']*3+['(N-m)']*3
    pack=np.frombuffer(raw,dtype='<i2',offset=off+2*(n+1)*width).reshape(nt,n)
    ci=ix-1
    assert np.all(sc[ci]!=0)
    v=(pack[:,ci].astype(float)-shift[ci])/sc[ci]
    delta=np.max(abs(v-d[:,idx]),axis=0)/np.maximum(1,np.max(abs(v),axis=0))
    assert np.max(delta)<.002,delta
    assert np.isfinite(v).all()
    # Inertial (x,y,z) -> historical right-handed FE (y,z,x).
    F=v[:-1,[1,2,0]];M=v[:-1,[4,5,3]]
    yaw=math.radians(15);overhang=-7.1*math.cos(math.radians(5))
    hub=np.array([overhang*math.sin(yaw),158+2.75+7.1*math.sin(math.radians(5)),overhang*math.cos(yaw)])
    rp=np.array([0.,160.,0.])
    mq=M+np.cross(hub-rp,F)
    assert np.max(abs(M+np.cross(hub,F)-mq-np.cross(rp,F)))<1e-5
    return F,M,mq,hub,delta.tolist()

def calculate(p,exe,src,g,lo,hi,names,root,speed,original_report):
    meta=readj(p/'input_identity.json')
    assert meta['mean_hub_mps']==speed and meta['seed']==20261222
    assert meta['turbulence']['IEC_WindType'] in ['"1EWM1"','"1EWM50"']
    assert sha(p/'DTU_10MW_RWT.out')==original_report['raw_output_sha256']
    assert 'OpenFAST terminated normally' in (p/'openfast.log').read_text(errors='replace')
    for fn,h in meta['modified_inputs'].items():assert sha(p/fn)==h
    expected,rest=restore_bts(p,exe)
    z,v,dup=src.read(p/'ewm.bts',expected)
    F,M,area=src.integrate(g,z,v,3);F5,M5,_=src.integrate(g,z,v,5)
    eF=float(np.max(abs(F-F5))/max(1.,np.max(abs(F5))))
    eM=float(np.max(abs(M-M5))/max(1.,np.max(abs(M5))))
    assert max(eF,eM)<.002
    up=(M-lo[None,:,None]*F)/(hi-lo)[None,:,None];low=F-up
    ef=float(np.max(abs(low+up-F)));em=float(np.max(abs(low*lo[None,:,None]+up*hi[None,:,None]-M)))
    assert ef<1e-8 and em<1e-6
    rf,rm,rp_m,hub,delta=rotor(p,meta)
    t=np.arange(12000)*.05
    table={}
    for label,values in [('L',low),('U',up)]:
        for j in range(36):
            table[f'R46_{j+1:02d}_{label}_D1']=values[:,j,0]
            table[f'R46_{j+1:02d}_{label}_D3']=-values[:,j,1]
    for k,val in zip(['FX','FY','FZ','MX','MY','MZ'],np.c_[rf,rp_m].T):table['R55_RNA_'+k]=val
    assert len(names)==150 and set(names)==set(table)
    s=np.minimum(1,t/10);ramp=s*s*(3-2*s)
    values=np.stack([table[str(n)] for n in names])*ramp
    assert values.shape==(150,12000) and np.isfinite(values).all() and np.all(values[:,0]==0)
    # Actual external forces at 112 m, NOT the FE section's internal response.
    mask=lo>=112.;assert mask.sum()==5 and lo[mask][0]==112.
    uf=F[:,mask,:].sum(1);um=(M[:,mask,:]-112*F[:,mask,:]).sum(1)
    totF=rf+np.c_[uf[:,1],np.zeros(len(t)),uf[:,0]]
    rotorM=rm+np.cross(hub-np.array([0.,112.,0.]),rf)
    totM=rotorM+np.c_[um[:,0],np.zeros(len(t)),-um[:,1]]
    tf=F.sum(1);tm=M.sum(1)
    fn=root/f'EWM_{speed}_150ch.npz'
    np.savez_compressed(fn,names=names,time_s=t,values=values,speed_mps=speed,turbulence=meta['model'])
    with np.load(fn,allow_pickle=False) as q:assert np.array_equal(q['values'],values) and np.array_equal(q['names'],names)
    np.savetxt(root/f'EWM_{speed}_112m_external.csv',np.c_[t,rf,rotorM,uf,um,totF,totM],delimiter=',',header='time_s,rotor_FX_N,rotor_FY_N,rotor_FZ_N,rotor_MX_Nm,rotor_MY_Nm,rotor_MZ_Nm,tower_upper_Fu_N,tower_upper_Fv_N,tower_upper_Mu_Nm,tower_upper_Mv_Nm,total_FX_N,total_FY_N,total_FZ_N,total_MX_Nm,total_MY_Nm,total_MZ_Nm',comments='')
    rep={'speed_mps':speed,'scope':'one-way candidate loads on historical fixed RNA reference and 36-segment tower, no FE run; nominal 15 deg hub offset, no motion-dependent remapping; original rotor-only native response is unchanged','samples':12000,'dt_s':.05,'raw_window_s':[100,699.95],'ramp_s':10,'wind_field':rest,'geometry_area_m2':float(sum(area)),'Cd':.5,'rho_kg_m3':1.225,'ground_wind':'zero below lowest grid point interpolated','quadrature_relative_force':eF,'quadrature_relative_moment':eM,'force_closure_N':ef,'moment_closure_Nm':em,'binary_text_relative_max':delta,'hub_FE_m':hub.tolist(),'tower_full_force_horizontal_peak_N':normpeak(tf),'tower_full_first_moment_horizontal_peak_Nm':normpeak(tm),'upper_tower_force_horizontal_peak_N':normpeak(uf),'upper_tower_first_moment_horizontal_peak_Nm':normpeak(um),'joint_external_force_horizontal_peak_N':normpeak(totF[:,[0,2]]),'joint_external_moment_horizontal_peak_Nm':normpeak(totM[:,[0,2]]),'load_npz_sha256':sha(fn),'outb_sha256':sha(p/'DTU_10MW_RWT.outb'),'raw_out_sha256':sha(p/'DTU_10MW_RWT.out'),'low_grid_m':float(z[0]),'duplicate_grid_velocity_max':dup}
    writej(root/f'EWM_{speed}_report.json',rep)
    print(json.dumps(rep,ensure_ascii=False),flush=True)
    return rep,t,totF,totM

def steady(source,g,lo,hi,root):
    # Previously validated fixed-pose OpenFAST results; reconstruct full tower steady drag.
    data=readj(source/'records.json')
    assert len(data)==114
    rows=[];channels=[]
    nodes,w=leggauss(12)
    for rec in data.values():
        m=rec['case'];speed=m['U_mps'];yaw=m['yaw_deg'];az=m['azimuth_deg']
        if speed not in (56,70):continue
        assert m['exp']==.11
        for n,h in m['outputs'].items():assert hashlib.sha256(rec['raw'][n].encode('ascii')).hexdigest()==h
        assert 'OpenFAST terminated normally' in rec['raw']['openfast.log']
        ls=rec['raw']['DTU_10MW_RWT.out'].splitlines();i=next(i for i,l in enumerate(ls)if l.split()[:1]==['Time'])
        keys=ls[i].split();units=dict(zip(keys,ls[i+1].split()));d=np.loadtxt(ls[i+2:]);r=dict(zip(keys,d[-1]))
        assert len(d)==6 and np.max(np.ptp(d[1:,1:],axis=0))<1e-4
        kf=['RtAeroF'+a+'i' for a in 'xyz'];km=['RtAeroM'+a+'i' for a in 'xyz']
        assert all(units[k]=='(N)' for k in kf) and all(units[k]=='(N-m)' for k in km)
        F=np.array([r[k] for k in kf])[[1,2,0]];M=np.array([r[k] for k in km])[[1,2,0]]
        a=-7.1*math.cos(math.radians(5));h=np.array([a*math.sin(math.radians(yaw)),158+2.75+7.1*math.sin(math.radians(5)),a*math.cos(math.radians(yaw))])
        Mr=M+np.cross(h-np.array([0.,160.,0.]),F)
        f=[];moment=[]
        for _,Z,D in g:
            x=((Z[1:]+Z[:-1])[:,None]/2+(Z[1:]-Z[:-1])[:,None]*nodes/2).ravel()
            qw=((Z[1:]-Z[:-1])[:,None]*w/2).ravel()
            q=.5*1.225*.5*np.interp(x,Z,D)*speed**2*(x/h[1])**.22
            f.append(float(qw@q));moment.append(float(qw@(q*x)))
        f=np.array(f);moment=np.array(moment);upper=(moment-lo*f)/(hi-lo);lower=f-upper
        assert np.max(abs(upper+lower-f))<1e-8 and np.max(abs(upper*hi+lower*lo-moment))<1e-6
        mask=lo>=112;totF=F+np.array([0,0,f[mask].sum()]);totM=M+np.cross(h-np.array([0.,112.,0.]),F)+np.array([(moment[mask]-112*f[mask]).sum(),0,0])
        rows.append(dict(speed_mps=speed,yaw_deg=yaw,azimuth_deg=az,full_tower_drag_N=float(f.sum()),full_tower_first_moment_Nm=float(moment.sum()),joint_external_FX_N=float(totF[0]),joint_external_FZ_N=float(totF[2]),joint_external_MX_Nm=float(totM[0]),joint_external_MZ_Nm=float(totM[2]),joint_external_MH_Nm=float(np.hypot(totM[0],totM[2]))))
        for j,(name,_,_) in enumerate(g):
            for side,val in [('L',lower[j]),('U',upper[j])]:
                channels.extend([dict(speed_mps=speed,yaw_deg=yaw,azimuth_deg=az,channel=f'R46_{j+1:02d}_{side}_D1',value_N_or_Nm=val),dict(speed_mps=speed,yaw_deg=yaw,azimuth_deg=az,channel=f'R46_{j+1:02d}_{side}_D3',value_N_or_Nm=0.)])
        channels.extend(dict(speed_mps=speed,yaw_deg=yaw,azimuth_deg=az,channel='R55_RNA_'+k,value_N_or_Nm=float(v)) for k,v in zip(['FX','FY','FZ','MX','MY','MZ'],np.r_[F,Mr]))
    assert len(rows)==56 and len(channels)==56*150
    # Check independent previously published 112m section actions; reject inconsistent coordinate/arm.
    old=list(csv.DictReader((source/'actions.csv').read_text().splitlines()))
    for x in rows:
        r=next(q for q in old if float(q['Cd'])==.5 and all(float(q[k])==x[v] for k,v in [('U_mps','speed_mps'),('yaw_deg','yaw_deg'),('azimuth_deg','azimuth_deg')]))
        assert abs(x['joint_external_MH_Nm']/1e6-float(r['M_horizontal_MNm']))<.0001
    for name,items in [('steady_56_70_joint.csv',rows),('steady_56_70_150ch.csv',channels)]:
        with (root/name).open('w',newline='',encoding='utf-8') as q:
            wri=csv.DictWriter(q,fieldnames=list(items[0]));wri.writeheader();wri.writerows(items)
    print('Steady transfer verified: 56 existing poses, 8400 channel entries, no solver',flush=True)
    return rows

def main():
    root=P(sys.argv[1]);root.mkdir(parents=True,exist_ok=True)
    current=P(sys.argv[2]);source=P(sys.argv[3]);method=P(sys.argv[4]);exe=P(sys.argv[5])
    drag=source/'public/thesis-studio/wind-figures/tower-drag'
    sg=stable_source(drag/'geometry.csv','4d70f6399cfc7c8cf59ceff4d525fc82e3e372de8f04201b7207511c9367188a')
    sc=stable_source(drag/'calculate_tower_drag.py','ace2e7446090b518beaa9b6b2654314f60b3e84f189cdd23cc2f506cc498e870')
    (root/'geometry.csv').write_bytes(sg);(root/'calculate_tower_drag.py').write_bytes(sc)
    import importlib.util
    spec=importlib.util.spec_from_file_location('old_drag',root/'calculate_tower_drag.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    mod.selftest()
    g,lo,hi=geometry(root/'geometry.csv')
    basis=method/'research/wind-tower/simplified-study/2026-12-03/inputs/simple_modes.npz'
    assert sha(basis)=='28606531f7d696a1f1f48c19211c3f882746565ce1de49b23f0fbd3343d96873'
    with np.load(basis,allow_pickle=False) as q:names=q['names']
    parked=method/'research/wind-tower/manuscript-history/2026-12-20-multispeed/new21/boundary15/parked'
    rows=steady(parked,g,lo,hi,root)
    orig=current/'research/wind-tower/parked-ewm-20261222'
    reports=readj(orig/'native_reports.json');receipts=readj(orig/'concurrent_peaks.json')
    fig,ax=plt.subplots(2,1,figsize=(9,6),sharex=True,layout='constrained')
    results=[];errors=[]
    for speed in (40,50):
        try:
            zipath=orig/f'raw_{speed}_mps.zip'
            assert sha(zipath)==next(r['archive_sha256'] for r in receipts if r['speed_mps']==speed)
            p=P('restore')/str(speed);p.mkdir(parents=True,exist_ok=True)
            with zipfile.ZipFile(zipath) as z:
                assert z.testzip() is None and all((p/n).resolve().is_relative_to(p.resolve()) for n in z.namelist())
                z.extractall(p)
            rep,t,F,M=calculate(p,exe,mod,g,lo,hi,names,root,speed,next(r for r in reports if r['speed_mps']==speed))
            results.append(rep)
            ax[0].plot(t,np.linalg.norm(F[:,[0,2]],axis=1)/1e3,label=f'{speed} m/s',lw=.6)
            ax[1].plot(t,np.linalg.norm(M[:,[0,2]],axis=1)/1e6,label=f'{speed} m/s',lw=.6)
        except Exception as e:
            errors.append({'speed_mps':speed,'error':repr(e)})
            print('HOLD',speed,repr(e),flush=True)
    if results:
        ax[0].set_ylabel('External force at 112 m (kN)');ax[1].set_ylabel('External moment at 112 m (MN m)');ax[1].set_xlabel('Time after warm-up (s)')
        for a in ax:a.legend();a.grid(alpha=.2)
        fig.savefig(root/'EWM_112m_external.png',dpi=180)
    writej(root/'wind_completion.json',{'steady_cases':len(rows),'dynamic_cases_verified':results,'holds':errors,'scope':'candidate external load histories only; no new OpenFAST or FE solve; steady is static, not turbulence time history'})
    if errors:sys.exit(2)
if __name__=='__main__':main()
