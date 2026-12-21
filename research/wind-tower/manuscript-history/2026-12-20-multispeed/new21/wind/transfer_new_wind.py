"""Postprocess only. No new FE solve. Use the same 36-segment geometry and 150 signed columns as transfer.py."""
from pathlib import Path as P
import os,sys,json,csv,shutil,hashlib
here=P(__file__).resolve().parent
job=here.parents[1]
sys.path[:0]=[str(job/'tower'),str(job)]
import tower as drag
import numpy as np
import transfer as tx

def savejson(p,d):
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')

def stage(source):
    folder=source/'analysis/tower/source/tower-drag'
    if folder.exists():
        drag.ORIGINAL=folder/'calculate_tower_drag.py'
        drag.GEOM=folder/'geometry.csv'
    simple=job.parents[1]/'simplified-study/2026-12-03/inputs/simple_modes.npz'
    assert tx.sha(simple)==tx.ROM['inputs/simple_modes.npz']
    with np.load(simple,allow_pickle=False) as bx:
        names=bx['names']
    return names
def compute(source,root,key,control=False):
    names=stage(source)
    tag=key.split('-');speed=float(tag[2]);model=tag[3]
    w=(source if control else root)/key
    save=(root/'crosscheck' if control else root)
    save.mkdir(exist_ok=True)
    checkdir=save/key;checkdir.mkdir(exist_ok=True)
    size=12000
    bts=w/'case.bts';inp=w/'case.inp';outb=w/'case/DTU_10MW_RWT.outb'
    wind=json.loads((w/'wind.json').read_bytes())
    fast=json.loads((w/'fast.json').read_bytes())
    assert key==wind['key']==fast['key']
    assert 'TurbSim terminated normally' in (w/'TurbSim.log').read_text(errors='replace')
    assert 'OpenFAST terminated normally' in (w/'openfast.log').read_text(errors='replace')
    assert drag.sha(inp)==wind['input_sha256'] and drag.sha(outb)==fast['outb_sha256']
    assert drag.sha(bts)==wind['bts_sha256']==fast['bts_sha256']==drag.sha(w/'case/new_wind.bts')
    assert drag.sha(w/'rotor.csv')==fast['csv_sha256']
    assert drag.sha(w/'openfast.log')==fast['log_sha256']
    src=drag.load_functions()
    g,lo,hi=drag.geometry()
    z,v,dup=src.read(bts,wind['bts_sha256'])
    hub,steps=drag.hub(bts,key)
    assert np.max(abs(hub[:,:2]-v[:,40,:]))<1e-5
    F,M,area=src.integrate(g,z,v,3)
    F5,M5,_=src.integrate(g,z,v,5)
    relF=float(np.max(abs(F-F5))/max(1.,np.max(abs(F5))))
    relM=float(np.max(abs(M-M5))/max(1.,np.max(abs(M5))))
    assert max(relF,relM)<.002
    upper=(M-lo[None,:,None]*F)/(hi-lo)[None,:,None]
    lower=F-upper
    ef=float(np.max(abs(lower+upper-F)))
    em=float(np.max(abs(lower*lo[None,:,None]+upper*hi[None,:,None]-M)))
    assert ef<1e-8 and em<1e-6
    tower=checkdir/'paired_endpoint_loads.npz'
    data=dict(time_s=drag.TIME,part=np.array([n for n,_,_ in g]),z_lower_m=lo,z_upper_m=hi,
              lower_uv_N=lower,upper_uv_N=upper)
    np.savez_compressed(tower,**data)
    with np.load(tower,allow_pickle=False) as a:
        assert all(np.array_equal(x,a[k]) for k,x in data.items())
    info=dict(key=key,bts_sha256=wind['bts_sha256'],npz_sha256=drag.sha(tower),geometry_sha256=drag.GEOM_SHA,
        source_commit=drag.COMMIT,original_script_sha256=drag.ORIGINAL_SHA,samples=size,start_s=100.,last_s=699.95,
        dt_s=.05,sections=36,channels=144,area_m2=float(sum(area)),Cd=.5,rho_kg_m3=1.225,ground='zero',
        lowest_z_m=float(z[0]),duplicate_z0_velocity_diff_m_s=dup,quadrature_order=3,quadrature_rel_F=relF,
        quadrature_rel_M=relM,mapping_residual_N=ef,mapping_residual_Nm=em)
    savejson(checkdir/'tower.json',info)
    loads,qa=tx.transfer(outb.read_bytes(),tower,names)
    assert loads.shape==(150,size)
    t=tx.TIME
    # Independent check from the physical channel CSV, without reusing the OUTB decoder.
    rot=np.loadtxt(w/'rotor.csv',delimiter=',',skiprows=1)
    assert rot.shape==(size+1,11) and np.max(abs(rot[:-1,0]-100-t))<1.e-8
    f=rot[:-1,[2,3,1]]
    m=rot[:-1,[5,6,4]]+np.cross(tx.HUB-tx.RP,f)
    ramp=np.where(t<10,3*(t/10)**2-2*(t/10)**3,1.)
    own=np.c_[np.stack([lower,upper],axis=2).reshape(size,-1)*np.tile([1,-1],72),f,m]*ramp[:,None]
    dif=np.max(abs(own.T-loads),axis=1)
    assert dif[:144].max()<1e-6 and dif[144:147].max()<1e-5 and dif[147:].max()<1e-3
    tmp=save/(key+'.pending.npz')
    np.savez_compressed(tmp,names=names,time_s=t,values=loads,speed_mps=speed,turbulence=model)
    with np.load(tmp,allow_pickle=False) as test:
        assert np.array_equal(test['values'],loads) and np.array_equal(test['names'],names)
    qa.update(key=key,ramp_s=10.,rotor_channels='y,z,x; hub to reference via cross product',
        rotor_csv_RNA_Fmax_abs_diff_N=float(dif[144:147].max()),rotor_csv_RNA_Mmax_abs_diff_Nm=float(dif[147:].max()),
        tower_Fmax_abs_diff_N=float(dif[:144].max()),rp=tx.RP.tolist(),hub=tx.HUB.tolist(),
        loads_sha256=drag.sha(tmp),outb_sha256=fast['outb_sha256'],bts_sha256=wind['bts_sha256'],
        endpoint_sha256=drag.sha(tower),name_count=len(names),time_count=len(t),first_time_s=t[0],last_time_s=t[-1],
        physical_input_s='100.00–699.95',numpy=np.__version__,script_sha256=drag.sha(P(__file__)),
        source_transfer_sha256=drag.sha(job/'transfer.py'),source_tower_sha256=drag.sha(job/'tower/tower.py'))
    if control:
        reference=source/'bf8/full/npz'/(key+'.npz')
        with np.load(reference,allow_pickle=False) as ref:
            assert np.array_equal(loads,ref['values']) and np.array_equal(t,ref['time_s']) and np.array_equal(names,ref['names'])
        qa.update(reference_sha256=drag.sha(reference),reproduced_all_samples=True,verified_values=int(loads.size))
    state={}
    for i,k in enumerate(['Wind1VelX_mps','RotSpeed_rpm','BldPitch1_deg','GenPwr_kW'],7):
        a=rot[:-1,i]
        state[k]=dict(mean=float(a.mean()),minimum=float(a.min()),maximum=float(a.max()),std_ddof1=float(a.std(ddof=1)))
    state.update(power_nonpositive_count=int((rot[:-1,10]<=0.).sum()),winds_above_25_mps_count=int((rot[:-1,7]>25.).sum()),
                 mean_rotor_Fxi_N=float(rot[:-1,1].mean()),mean_tower_longitudinal_N=float(F[:,:,0].sum(1).mean()),
                 total_tower_Fx_peak_N=float(np.max(abs(F[:,:,0].sum(1)))),samples=size,
                 qualification='Output channels only. No closure on pitch/stop logic or certified shutdown.')
    qa.update(controller_timing='100.00–699.95 s',controller=state)
    savejson(checkdir/'transfer.json',qa)
    with (checkdir/'columns.csv').open('w',encoding='utf8',newline='') as file:
        ws=csv.writer(file,lineterminator='\n')
        ws.writerow(['key','channel','unit','minimum','maximum','peak_abs','time_peak_abs_s','mean','std_ddof1'])
        for k,(n,x) in enumerate(zip(names,loads)):
            j=int(abs(x).argmax());ws.writerow([key,n,'N' if k<147 else 'N m',x.min(),x.max(),abs(x[j]),t[j],x.mean(),x.std(ddof=1)])
    dest=here/('control' if control else key)
    dest.mkdir(exist_ok=True)
    for f in ['transfer.json','tower.json','columns.csv']:
        shutil.copyfile(checkdir/f,dest/f)
    if not control:
        for f in ['input.json','case.inp','wind.json','fast.json','TurbSim.log','openfast.log','case.sum','rotor.csv']:
            shutil.copyfile(w/f,dest/f)
    tmp.replace(save/(key+'.npz'))
    print(key,'ready',save/(key+'.npz'),qa['loads_sha256'],state,flush=True)
if __name__=='__main__':
    compute(P(sys.argv[1]).resolve(),P(sys.argv[2]).resolve(),sys.argv[3],control='--control' in sys.argv[4:])
