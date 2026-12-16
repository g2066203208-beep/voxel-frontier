"""Static R57 blade mapping diagnostic. No Abaqus, no production load release.
Preserve native moving-source wrench on the stationary FE reference geometry
using force interpolation and offset couples. This proves equilibrium only,
not local equivalence or rotating dynamic response.
"""
from pathlib import Path
import json,csv,itertools,hashlib,xml.etree.ElementTree as ET,re
import numpy as np
out=Path('fixed-map');out.mkdir(exist_ok=False)
def only(root,pattern):
    fs=list(Path(root).rglob(pattern));assert len(fs)==1,(root,pattern,fs);return fs[0]
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
topfile=only('topology','topology.json');top=json.loads(topfile.read_text())
part=top['parts']['RNA_FLEX_DPM'];nodes={int(k):np.asarray(v,float) for k,v in part['nodes'].items()}
assert top['instances']['RNA_FLEX_DPM-1']['placement']==[]
beams=[e['nodes'] for e in part['elements'].values() if e['type'].upper().startswith('B3')]
adj={}
for a,b in beams:adj.setdefault(a,[]).append(b);adj.setdefault(b,[]).append(a)
assert len(beams)==150
# Use actual root IDs, verified in native topology; follow actual connectivity.
target=[];labels=[]
for root in (100001,101001,102001):
    path=[root]
    while True:
        candidates=[n for n in adj[path[-1]] if n not in path]
        if not candidates:break
        assert len(candidates)==1
        path.append(candidates[0])
    assert len(path)==51
    labels.append(path);target.append([nodes[n] for n in path])
target=np.asarray(target);labels=np.asarray(labels)
hub=nodes[900001]
datafile=only('pilot','moving_blade_point_loads.npz')
with np.load(datafile) as d:
    t=d['time_s'];p=d['position_m'];f=d['force_N'];m=d['moment_Nm'];h=d['hub_m']
assert p.shape==f.shape==m.shape==(len(t),3,40,3)
R=np.array([[0,1,0],[0,0,1],[1,0,0]])
assert np.linalg.det(R)==1
# Wrenches are about the native moving hub; target hub translation is NOT
# transferred as a second imposed kinematic action.
p=(p-h[:,None,None,:])@R.T+hub
f=f@R.T;m=m@R.T
def vtp_points(path):
    a=ET.parse(path).getroot().find('./PolyData/Piece/Points/DataArray')
    return np.fromstring(a.text,sep=' ').reshape(-1,3)
ref=np.asarray([vtp_points(only('pilot',f'*AD_Blade{b}_Reference.vtp')) for b in (1,2,3)])
refhub=vtp_points(only('pilot','*AD_HubMotion_Reference.vtp'))[0]
ref=(ref-refhub)@R.T+hub
def arc(x):
    l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(x,axis=0),axis=1))]
    assert np.all(np.diff(l)>0)
    return l
# Match reference blades by minimum root-and-tip mismatch (all six permutations).
def cost(order):
    return sum(np.linalg.norm(ref[b,0]-target[k,0])**2+np.linalg.norm(ref[b,-1]-target[k,-1])**2 for b,k in enumerate(order))
perms=sorted(itertools.permutations(range(3)),key=cost)
order=perms[0]
source_span=np.stack([arc(x) for x in ref])
target_span=np.stack([arc(x) for x in target])
# Use normalized span as an explicit diagnostic assumption. The actual radial
# offsets and root/tip span discrepancies are reported, never hidden.
interp=[]
for b,k in enumerate(order):
    q=source_span[b]/source_span[b,-1]*target_span[k,-1]
    ix=np.clip(np.searchsorted(target_span[k],q,side='right')-1,0,49)
    w=(q-target_span[k,ix])/(target_span[k,ix+1]-target_span[k,ix])
    interp.append((ix,w))
print('REFERENCE_GEOMETRY',json.dumps({'hub':hub.tolist(),'source_hub_fast':refhub.tolist(),'blade_assignment':order,'source_length':source_span[:,-1].tolist(),'target_length':target_span[:,-1].tolist(),'reference_root_tip_rms_m':float(np.sqrt(cost(order)/6))}),flush=True)
def map_case(use_offsets):
    F=np.zeros((len(t),3,51,3));M=np.zeros_like(F);C=np.zeros_like(F)
    for b,k in enumerate(order):
        ix,w=interp[b]
        for j in range(40):
            i=ix[j];a=w[j]
            x=(1-a)*target[k,i]+a*target[k,i+1]
            corr=np.cross(p[:,b,j]-x,f[:,b,j])
            local=m[:,b,j]+corr if use_offsets else m[:,b,j]
            for nn,ww in ((i,1-a),(i+1,a)):
                F[:,k,nn]+=ww*f[:,b,j];M[:,k,nn]+=ww*local;C[:,k,nn]+=ww*corr
    srcF=f.sum((1,2));srcM=(m+np.cross(p-hub,f)).sum((1,2))
    dstF=F.sum((1,2));dstM=(M+np.cross(target[None,:,:,:]-hub,F)).sum((1,2))
    fscale=max(np.max(np.linalg.norm(srcF,axis=1)),1)
    mscale=max(np.max(np.linalg.norm(srcM,axis=1)),1)
    ef=float(np.max(np.linalg.norm(dstF-srcF,axis=1))/fscale)
    em=float(np.max(np.linalg.norm(dstM-srcM,axis=1))/mscale)
    return F,M,C,ef,em,srcF,srcM,dstF,dstM
F,M,C,ef,em,sf,sm,df,dm=map_case(True)
_,_,_,ef0,em0,*_=map_case(False)
assert max(ef,em)<1e-10
corr_sum=np.linalg.norm(C,axis=-1).sum((1,2))
physical_sum=np.linalg.norm(m,axis=-1).sum((1,2))
ratio=corr_sum/np.maximum(physical_sum,1.)
dist=np.zeros((len(t),3,40))
for b,k in enumerate(order):
    i,w=interp[b];xx=(1-w[:,None])*target[k,i]+w[:,None]*target[k,i+1]
    dist[:,b]=np.linalg.norm(p[:,b]-xx,axis=-1)
np.savez_compressed(out/'diagnostic_only.npz',time_s=t,labels=labels,forces_N=F,moments_Nm=M,offset_couples_Nm=C)
np.savetxt(out/'diagnostic.csv',np.column_stack([t,np.max(dist,axis=(1,2)),corr_sum,physical_sum,ratio,sf,df,sm,dm]),delimiter=',',header='t,max_position_mismatch_m,sum_offset_couple_norm_Nm,sum_physical_couple_norm_Nm,ratio,Fx,Fy,Fz,Fx_fixed,Fy_fixed,Fz_fixed,Mx,My,Mz,Mx_fixed,My_fixed,Mz_fixed',comments='')
res={'source_pilot_sha256':sha(datafile),'source_topology_sha256':sha(topfile),'time_samples':len(t),'target_nodes':labels.tolist(),'source_to_target_blades':list(order),'hub_reference_m':hub.tolist(),'source_span_m':source_span[:,-1].tolist(),'target_span_m':target_span[:,-1].tolist(),'reference_root_tip_rms_m':float(np.sqrt(cost(order)/6)),'max_position_mismatch_m':float(dist.max()),'max_position_mismatch_at_first_frame_m':float(dist[0].max()),'force_residual_rel':ef,'moment_residual_rel':em,'moment_residual_without_offset_rel':em0,'max_offset_couple_to_physical_couple_ratio':float(ratio.max()),'max_offset_couple_sum_Nm':float(corr_sum.max()),'status':'EQUILIBRIUM_PASS_LOCAL_DYNAMICS_HOLD','scope':'fixed geometry wrench-equivalence diagnostic, not validated rotating local forces or formal R57 input'}
(out/'receipt.json').write_text(json.dumps(res,indent=2))
print('FIXED_MAP_DIAGNOSTIC',json.dumps({k:v for k,v in res.items() if k!='target_nodes'}),flush=True)

# Second diagnostic: virtual moving R57 target geometry follows the measured
# native blade centerline, with the small reference geometry difference rotated
# by the native hub motion. This is a load-transfer test, not a solved FE motion.
def orientations(path,prefix):
    piece=ET.parse(path).getroot().find('./PolyData/Piece')
    a=np.stack([np.fromstring(piece.find(f"./PointData/DataArray[@Name='{prefix}{k}']").text,sep=' ').reshape(-1,3)[0] for k in 'XYZ'])
    assert np.max(abs(a@a.T-np.eye(3)))<2e-4 and np.linalg.det(a)>0,(path,a)
    u,_,vh=np.linalg.svd(a)
    return u@vh
href=only('pilot','*AD_HubMotion_Reference.vtp')
A0=orientations(href,'RefOrientation')
hfiles={}
for pth in Path('pilot').rglob('*.vtp'):
    match=re.search(r'\.AD_HubMotion\.(\d+)\.vtp$',pth.name,re.I)
    if match:hfiles[int(match[1])]=pth
assert set(hfiles)==set(range(len(t)))
A=np.stack([orientations(hfiles[i],'Orientation') for i in range(len(t))])
Q=R[None]@np.transpose(A,(0,2,1))@A0[None]@R.T[None]
assert np.max(abs(Q@np.transpose(Q,(0,2,1))-np.eye(3)))<1e-10
def interp_xyz(s,xyz,q):
    return np.stack([np.interp(q,s,xyz[:,i]) for i in range(3)],axis=-1)
moving=np.zeros((len(t),3,51,3))
for b,k in enumerate(order):
    sv=source_span[b]/source_span[b,-1];tv=target_span[k]/target_span[k,-1]
    delta=target[k]-interp_xyz(sv,ref[b],tv)
    motion=np.stack([interp_xyz(sv,p[ti,b],tv) for ti in range(len(t))])
    moving[:,k]=motion+np.einsum('tij,nj->tni',Q,delta)
F2=np.zeros((len(t),3,51,3));M2=np.zeros_like(F2);C2=np.zeros_like(F2)
distance=np.zeros((len(t),3,40))
for b,k in enumerate(order):
    ix,w=interp[b]
    for j in range(40):
        i=ix[j];a=w[j]
        x=(1-a)*moving[:,k,i]+a*moving[:,k,i+1]
        distance[:,b,j]=np.linalg.norm(p[:,b,j]-x,axis=1)
        corr=np.cross(p[:,b,j]-x,f[:,b,j])
        for nn,ww in ((i,1-a),(i+1,a)):
            F2[:,k,nn]+=ww*f[:,b,j];M2[:,k,nn]+=ww*(m[:,b,j]+corr);C2[:,k,nn]+=ww*corr
df2=F2.sum((1,2));dm2=(M2+np.cross(moving-hub,F2)).sum((1,2))
e2=float(np.max(np.linalg.norm(df2-sf,axis=1))/max(np.max(np.linalg.norm(sf,axis=1)),1))
em2=float(np.max(np.linalg.norm(dm2-sm,axis=1))/max(np.max(np.linalg.norm(sm,axis=1)),1))
assert max(e2,em2)<1e-10
cs=np.linalg.norm(C2,axis=-1).sum((1,2))
ratio2=cs/np.maximum(physical_sum,1.)
res2={'time_samples':len(t),'max_position_mismatch_m':float(distance.max()),'max_offset_couple_sum_Nm':float(cs.max()),'max_offset_couple_to_physical_couple_ratio':float(ratio2.max()),'force_residual_rel':e2,'moment_residual_rel':em2,'scope':'virtual moving R57 target nodes interpolated from OpenFAST motion; not Abaqus solved geometry, not an approved boundary prescription','status':'MOVING_TRANSFER_EQUILIBRIUM_PASS_FE_MODEL_HOLD'}
(out/'moving_transfer_receipt.json').write_text(json.dumps(res2,indent=2))
np.savez_compressed(out/'virtual_moving_transfer.npz',time_s=t,labels=labels,virtual_position_m=moving,forces_N=F2,moments_Nm=M2,offset_couples_Nm=C2)
np.savetxt(out/'fixed_vs_moving.csv',np.column_stack([t,dist.max((1,2)),distance.max((1,2)),corr_sum,cs,physical_sum]),delimiter=',',header='time_s,fixed_max_position_difference_m,moving_max_position_difference_m,fixed_couple_sum_Nm,moving_couple_sum_Nm,native_couple_sum_Nm',comments='')
print('MOVING_MAP_DIAGNOSTIC',json.dumps(res2),flush=True)
