"""Vectorized full-time native blade transfer to virtual moving R57 nodes.
Does not invoke FE solver or write production CLOAD cards.
The virtual target geometry is not a solved FE configuration.
"""
import argparse,json,hashlib,xml.etree.ElementTree as ET,itertools
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--topology',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
a=p.parse_args();a.out.mkdir(exist_ok=False,parents=True)
def one(root,pat):
    fs=list(root.rglob(pat));assert len(fs)==1,(root,pat,fs);return fs[0]
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def points(p):
    arr=ET.parse(p).getroot().find('./PolyData/Piece/Points/DataArray')
    return np.fromstring(arr.text,sep=' ').reshape(-1,3)
R=np.array([[0,1,0],[0,0,1],[1,0,0]])
top=json.loads(a.topology.read_text());p=top['parts']['RNA_FLEX_DPM'];nd={int(k):np.array(v) for k,v in p['nodes'].items()}
assert top['instances']['RNA_FLEX_DPM-1']['placement']==[]
adj={}
for e in p['elements'].values():
    if e['type'].upper().startswith('B3'):
        i,j=e['nodes'];adj.setdefault(i,[]).append(j);adj.setdefault(j,[]).append(i)
labels=[];target=[]
for i in (100001,101001,102001):
    path=[i]
    while True:
        ns=[n for n in adj[path[-1]] if n not in path]
        if not ns:break
        assert len(ns)==1;path.append(ns[0])
    assert len(path)==51
    labels.append(path);target.append([nd[n] for n in path])
labels=np.array(labels);target=np.array(target);hub=nd[900001]
src=one(a.source,'moving_blade_point_loads.npz')
with np.load(src) as d:t=d['time_s'];x=d['position_m'];f=d['force_N'];m=d['moment_Nm'];h=d['hub_m']
assert x.shape==f.shape==m.shape==(len(t),3,40,3) and h.shape==(len(t),3)
assert np.isfinite(x).all() and np.isfinite(f).all() and np.isfinite(m).all()
x=(x-h[:,None,None,:])@R.T+hub;f=f@R.T;m=m@R.T
rh=points(one(a.source,'*AD_HubMotion_Reference.vtp'))[0]
ref=(np.array([points(one(a.source,f'*AD_Blade{b}_Reference.vtp')) for b in (1,2,3)])-rh)@R.T+hub
assert ref.shape==(3,40,3)
def arc(x):return np.r_[0,np.cumsum(np.linalg.norm(np.diff(x,axis=0),axis=1))]
def cost(o):return sum(np.sum((ref[b,[0,-1]]-target[k,[0,-1]])**2) for b,k in enumerate(o))
order=min(itertools.permutations(range(3)),key=cost)
assert np.sqrt(cost(order)/6)<.1
# Use three real root vectors to fit the instantaneous rotation; no invented
# rotor angle. Do not use the fit for prescribed FE displacements.
u=ref[:,0]-hub;v=x[:,:,0]-hub
A=np.einsum('ni,tnj->tij',u,v);U,_,Vt=np.linalg.svd(A)
D=np.broadcast_to(np.eye(3),A.shape).copy();D[:,2,2]=np.linalg.det(U@Vt)
Q=np.transpose(U@D@Vt,(0,2,1))
assert np.max(abs(Q@Q.transpose(0,2,1)-np.eye(3)))<1e-10
res=np.linalg.norm(np.einsum('tij,nj->tni',Q,u)-v,axis=2)
def interp(s,z,q):
    ix=np.clip(np.searchsorted(s,q,side='right')-1,0,len(s)-2);w=(q-s[ix])/(s[ix+1]-s[ix])
    return ix,w,z[...,ix,:]*(1-w[:,None])+z[...,ix+1,:]*w[:,None]
X=np.zeros((len(t),3,51,3));F=np.zeros_like(X);M=np.zeros_like(X);C=np.zeros_like(X)
dist=np.zeros((len(t),3,40))
for b,k in enumerate(order):
    ss=arc(ref[b]);ss/=ss[-1];ts=arc(target[k]);ts/=ts[-1]
    _,_,s0=interp(ss,ref[b],ts)
    _,_,s1=interp(ss,x[:,b],ts)
    X[:,k]=s1+np.einsum('tij,nj->tni',Q,target[k]-s0)
    ii,w,xx=interp(ts,X[:,k],ss)
    dist[:,b]=np.linalg.norm(x[:,b]-xx,axis=2)
    corr=np.cross(x[:,b]-xx,f[:,b])
    for j in range(40):
        for i,wt in ((ii[j],1-w[j]),(ii[j]+1,w[j])):
            F[:,k,i]+=wt*f[:,b,j];M[:,k,i]+=wt*(m[:,b,j]+corr[:,j]);C[:,k,i]+=wt*corr[:,j]
SF=f.sum((1,2));SM=(m+np.cross(x-hub,f)).sum((1,2));DF=F.sum((1,2));DM=(M+np.cross(X-hub,F)).sum((1,2))
ef=float(np.max(np.linalg.norm(DF-SF,axis=1))/max(np.max(np.linalg.norm(SF,axis=1)),1))
em=float(np.max(np.linalg.norm(DM-SM,axis=1))/max(np.max(np.linalg.norm(SM,axis=1)),1))
assert max(ef,em)<1e-10
cn=np.linalg.norm(C,axis=3).sum((1,2));mn=np.linalg.norm(m,axis=3).sum((1,2))
status='VIRTUAL_TRANSFER_PASS_FE_DYNAMICS_HOLD'
if dist.max()>.5 or res.max()>.25:status='HOLD_GEOMETRIC_CORRESPONDENCE'
receipt={'source_sha256':sha(src),'topology_sha256':sha(a.topology),'samples':len(t),'source_to_target_blades':list(order),'root_rotation_fit_max_m':float(res.max()),'position_mismatch_max_m':float(dist.max()),'offset_couple_sum_peak_Nm':float(cn.max()),'max_offset_to_native_couple_ratio':float(np.max(cn/np.maximum(mn,1))),'force_rel':ef,'moment_rel':em,'status':status,'scope':'virtual moving target from OpenFAST; not validated Abaqus rotating model or applied load cards'}
(a.out/'receipt.json').write_text(json.dumps(receipt,indent=2))
np.savez_compressed(a.out/'virtual_transfer.npz',time_s=t,labels=labels,position_m=X,force_N=F,moment_Nm=M,offset_couples_Nm=C)
np.savetxt(a.out/'diagnostic.csv',np.column_stack([t,dist.max((1,2)),res.max(1),cn,mn,SF,SM,DF,DM]),delimiter=',',header='time_s,max_position_difference_m,max_root_rotation_fit_m,offset_couple_sum_Nm,source_couple_sum_Nm,source_Fx,source_Fy,source_Fz,source_Mx,source_My,source_Mz,dest_Fx,dest_Fy,dest_Fz,dest_Mx,dest_My,dest_Mz',comments='')
print('VIRTUAL_FULL_TRANSFER',json.dumps(receipt),flush=True)
assert status=='VIRTUAL_TRANSFER_PASS_FE_DYNAMICS_HOLD'
