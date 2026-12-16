"""Prepare synchronized 22 m/s distributed rotor + tower load fragments.
The RNA part requires a validated rotating FE model; no standalone production INP.
Never start Abaqus. Keep all nominal-reference and motion assumptions explicit.
"""
import argparse, csv, hashlib, json, struct, re, shutil
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--kind',choices=['NTM','1ETM'],required=True)
a=p.parse_args()
out=Path('combined-load-prep')/a.kind;out.mkdir(parents=True,exist_ok=False)
def one(root,name):
    x=list(Path(root).rglob(name));assert len(x)==1,(root,name,x);return x[0]
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
mp=one('mapping','virtual_transfer.npz')
mr=json.loads(one('mapping','receipt.json').read_text())
native=one('native','moving_blade_point_loads.npz')
nr=json.loads(one('native','mesh_inventory.json').read_text())
assert mr['source_sha256']==sha(native) and mr['status']=='VIRTUAL_TRANSFER_PASS_FE_DYNAMICS_HOLD'
assert nr['status']=='NATIVE_WRENCH_PASS' and nr['frames']==12001
with np.load(mp) as d:
    t=d['time_s'];labels=d['labels'];x=d['position_m'];F=d['force_N'];M=d['moment_Nm']
assert labels.shape==(3,51) and len(np.unique(labels))==153
assert F.shape==M.shape==x.shape==(12001,3,51,3)
assert np.isfinite(F).all() and np.isfinite(M).all()
assert np.allclose(t,100+np.arange(12001)*.05,rtol=0,atol=1e-7)
towerroot=Path('tower')
towerp=one(towerroot/a.kind,'candidate_mapped_end_ring_forces.npz') if (towerroot/a.kind).is_dir() else None
if towerp is None:
    found=[f for f in towerroot.rglob('candidate_mapped_end_ring_forces.npz') if f.parent.name==a.kind]
    assert len(found)==1,found;towerp=found[0]
with np.load(towerp) as d:
    tt=d['time_s'];tf=d['force_resultant_N'];tm=d['moment_about_tower_base_Nm']
assert np.allclose(tt,t-100,rtol=0,atol=1e-7)
assert tf.shape==tm.shape==(12001,3)
for name in ('assembly_nsets.inc','amplitudes.inc','dynamic_cloads.inc'):
    shutil.copy2(towerp.parent/name,out/('tower_'+name))
ta=(out/'tower_amplitudes.inc').read_text()
assert len(re.findall(r'(?im)^\*Amplitude\b',ta))==144
time=t-100;ramp=np.where(time<10,3*(time/10)**2-2*(time/10)**3,1.)
# Do not impose OpenFAST's displacement as well as its aerodynamic force.
# Global force components here are nonfollower loads and require compatible
# actual rotating geometry, verified via native Abaqus first.
fr=F*ramp[:,None,None,None];mm=M*ramp[:,None,None,None]
rf=fr.sum((1,2))
rm=(mm+np.cross(x,fr)).sum((1,2))
# Same global reference as tower: base origin. Virtual geometry uses nominal
# hub translation; actual tower/hub motion feedback is not represented.
with np.load(native) as d:
    nx=d['position_m'];nh=d['hub_m'];nf=d['force_N'];nm=d['moment_Nm']
R=np.array([[0,1,0],[0,0,1],[1,0,0]])
hub=np.array([0.,161.368805,-7.07298231])
orig_pos=(nx-nh[:,None,None,:])@R.T+hub
orig_f=(nf@R.T)*ramp[:,None,None,None];orig_m=(nm@R.T)*ramp[:,None,None,None]
ref_f=orig_f.sum((1,2));ref_m=(orig_m+np.cross(orig_pos,orig_f)).sum((1,2))
ef=float(np.max(np.linalg.norm(rf-ref_f,axis=1)))
em=float(np.max(np.linalg.norm(rm-ref_m,axis=1)))
assert ef<1e-6 and em<.001,(ef,em)
# Read raw binary OUTB channel header and packed output independently.
b=one('native','*.outb')
with b.open('rb') as f:
    fid,=struct.unpack('<h',f.read(2))
    assert fid in (2,4),fid
    width=struct.unpack('<h',f.read(2))[0] if fid==4 else 10
    nc,nt=struct.unpack('<ii',f.read(8))
    t0,dt=struct.unpack('<dd',f.read(16))
    assert nt==12001 and abs(t0-100)<1e-6 and abs(dt-.05)<1e-8
    scale=np.frombuffer(f.read(nc*4),dtype='<f4').astype(float)
    offset=np.frombuffer(f.read(nc*4),dtype='<f4').astype(float)
    ndesc,=struct.unpack('<i',f.read(4));assert 0<=ndesc<1000000
    f.read(ndesc)
    names=[f.read(width).decode('ascii').strip('\x00 ') for _ in range(nc+1)]
    units=[f.read(width).decode('ascii').strip('\x00 ()') for _ in range(nc+1)]
    pos=f.tell()
assert b.stat().st_size-pos==nc*nt*2
mmapped=np.memmap(b,mode='r',dtype='<i2',offset=pos,shape=(nt,nc))
lookup={s.casefold():i-1 for i,s in enumerate(names) if i}
keys=['Azimuth','RotSpeed','BldPitch1','BldPitch2','BldPitch3']
def get(k,u):
    i=lookup[k.casefold()];assert units[i+1].casefold()==u.casefold(),(k,units[i+1])
    assert scale[i]!=0
    return (mmapped[:,i].astype(float)-offset[i])/scale[i]
az=get('Azimuth','deg');rpm=get('RotSpeed','rpm')
pitch=np.column_stack([get(k,'deg') for k in keys[2:]])
angle=np.unwrap(np.deg2rad(az));omega=rpm*np.pi/30
# Native azimuth sign is independently checked against the actual root vectors.
axis=np.array([0.,-np.sin(np.deg2rad(5)),np.cos(np.deg2rad(5))])
rv=orig_pos[:,0,0]-hub
rv=rv-(rv@axis)[:,None]*axis
rv=rv/np.linalg.norm(rv,axis=1)[:,None]
dtheta=np.arctan2(np.cross(rv[:-1],rv[1:])@axis,np.einsum('ni,ni->n',rv[:-1],rv[1:]))
da=np.diff(angle)
sign=1 if np.dot(dtheta,da)>0 else -1
err=float(np.max(np.abs(dtheta-sign*da)))
# Root position may contain elastic/yaw/tilt variation; no exact imposed motion release.
assert err<.02,(sign,err)
speed_error=float(np.max(abs(np.diff(angle)/.05-(omega[:-1]+omega[1:])/2)))
assert speed_error<.05,speed_error
np.savetxt(out/'native_rotor_schedule.csv',np.column_stack([time,az,angle,sign*(angle-angle[0]),rpm,omega*sign,pitch]),delimiter=',',header='time_s,azimuth_deg,unwrapped_native_azimuth_rad,signed_relative_spin_rad,rot_speed_rpm,signed_angular_velocity_rad_s,pitch1_deg,pitch2_deg,pitch3_deg',comments='')
with (out/'rna_node_sets.inc').open('w') as sets,(out/'rna_amplitudes.inc').open('w') as amps,(out/'rna_cloads.inc').open('w') as loads:
    for bi in range(3):
        for ni in range(51):
            label=int(labels[bi,ni]);name=f'ROT22_B{bi+1}_N{ni+1:02d}'
            sets.write(f'*Nset, nset={name}, instance=RNA_FLEX_DPM-1\n{label},\n')
            for dof in range(1,7):
                aname=name+'_D'+str(dof)
                values=fr[:,bi,ni,dof-1] if dof<=3 else mm[:,bi,ni,dof-4]
                amps.write(f'*Amplitude, name={aname}, time=STEP TIME\n')
                for ti,v in zip(time,values):amps.write(f'{ti:.8f}, {v:.14e}\n')
                loads.write(f'*Cload, amplitude={aname}\n{name}, {dof}, 1.\n')
# Candidate external resultants only; no tower-base response or interface reaction.
totalf=rf+tf;totalm=rm+tm
np.savetxt(out/'external_resultants.csv',np.column_stack([time,rf,rm,tf,tm,totalf,totalm]),delimiter=',',header='time_s,rotor_Fx_N,rotor_Fy_N,rotor_Fz_N,rotor_Mx_Nm,rotor_My_Nm,rotor_Mz_Nm,tower_Fx_N,tower_Fy_N,tower_Fz_N,tower_Mx_Nm,tower_My_Nm,tower_Mz_Nm,total_Fx_N,total_Fy_N,total_Fz_N,total_Mx_Nm,total_My_Nm,total_Mz_Nm',comments='')
files={}
for f in sorted(out.iterdir()):files[f.name]={'sha256':sha(f),'bytes':f.stat().st_size}
stats=lambda q:{'mean':np.mean(q,axis=0).tolist(),'min':np.min(q,axis=0).tolist(),'max':np.max(q,axis=0).tolist(),'peak_norm':float(np.max(np.linalg.norm(q,axis=1)))}
receipt={'case':a.kind,'source_native_sha256':sha(native),'source_mapped_sha256':sha(mp),'source_tower_sha256':sha(towerp),'samples':len(time),'time_range_s':[0.,600.],'ramp_s':10,'rna_node_sets':153,'rna_amplitudes':918,'tower_amplitudes':144,'total_amplitudes':1062,'base_reference_rotor_force_residual_N':ef,'base_reference_rotor_moment_residual_Nm':em,'axis':axis.tolist(),'spin_sign':sign,'native_initial_azimuth_deg':float(az[0]),'native_azimuth_root_increment_max_diff_rad':err,'native_speed_azimuth_derivative_max_diff_rad_s':speed_error,'rpm_range':[float(rpm.min()),float(rpm.max())],'pitch_range_deg':[float(pitch.min()),float(pitch.max())],'rotor_force':stats(rf),'tower_force':stats(tf),'rotor_moment':stats(rm),'tower_moment':stats(tm),'total_force':stats(totalf),'total_moment':stats(totalm),'files':files,'status':'STATIC_DISTRIBUTED_FRAGMENTS_ONLY_ROTATING_FE_HOLD','scope':'Abaqus compatible fragment candidates only, no standalone production INP, no generator/brake model or machine surface drag, no actual rotating FE geometry validation'}
(out/'receipt.json').write_text(json.dumps(receipt,indent=2))
print('COMBINED_DISTRIBUTED_PREP',json.dumps({k:v for k,v in receipt.items() if k!='files'}),flush=True)
