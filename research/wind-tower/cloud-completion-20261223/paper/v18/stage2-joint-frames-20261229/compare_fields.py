"""Postprocess existing native Abaqus results. No solver invocation.
All paths relative to the pilot directory. NumPy only. Coordinates in m; S22 is the axial component.
The analysis uses identical physical sectors to compare response across C31 meshes.
"""
from pathlib import Path as P
import numpy as np, hashlib, csv, json, sys
H=P(__file__).resolve().parent
Q=H.parent; OP=Q/'operating_20261226'; C48=Q/'stage1_synthesis_20261226/C48'
M=Q/'stage2_joint_20261227/localE_20261228/balanceA100'
L=Q/'paper_v18_20261227/load_path'
def read(p):return json.loads(p.read_text('utf-8-sig'))
hashes={}
def sha(p):
    tag=p.relative_to(Q).as_posix()
    if tag not in hashes:
        h=hashlib.sha256()
        with p.open('rb') as f:
            for b in iter(lambda:f.read(1<<20),b''):h.update(b)
        hashes[tag]=h.hexdigest()
    return hashes[tag]
def save(name,rows):
    with (H/(name+'.csv')).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader();w.writerows(rows)
def arr(p):
    sha(p);return np.load(p,mmap_mode='r')
def geometry(c):
    # Abaqus C3D8 order, face pairs are checked against the projected Y coordinate.
    m=(c[:,[0,3,7,4]]+c[:,[1,2,6,5]])/2
    x,z=m[:,:,0],m[:,:,2]
    assert np.max(np.ptp(m[:,:,1],axis=1))<1.e-5
    x2,z2=np.roll(x,-1,axis=1),np.roll(z,-1,axis=1)
    cr=x*z2-x2*z;a=cr.sum(1)/2
    X=np.sum((x+x2)*cr,1)/(6*a); Z=np.sum((z+z2)*cr,1)/(6*a)
    return np.abs(a),X,Z
def section(c,stress,A,W):
    a,x,z=geometry(c)
    s=stress.mean(axis=2,dtype=float)*1.e-6
    n=s@a;mx=s@(-a*z);mz=s@(a*x)
    mv=np.hypot(mx,mz)
    nom=abs(n)/A+mv/W
    i=abs(s).argmax(axis=1)
    l=s[np.arange(len(s)),i]
    ratio=np.divide(abs(l),nom,where=nom>1e-7,out=np.full_like(l,np.nan))
    return n,mx,mz,mv,nom,l,ratio,i
def sig(m):return '%.10g'%float(m)
def gpvol(c,n):
    # Gauss order 1..8 for C3D8I. Use 8-point geometric volume for reduced integration.
    S=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
    v=[]
    for g in S/np.sqrt(3):
        D=np.stack([S[:,i]*np.prod(1+S[:,j]*g[j],axis=1)/8 for i in range(3) for j in [[k for k in range(3) if k!=i]]],axis=1)
        v.append(np.linalg.det(c.transpose(0,2,1)@D))
    w=np.stack(v,axis=1);assert (w>0).all()
    return w if n==8 else w.sum(axis=1,keepdims=True)
def reduce(s,w,order):
    # weight each integration point by det J, then sum subelements within parent
    v=w[order].sum(axis=(1,2))
    val=(np.asarray(s,dtype=float)*w).sum(axis=2)
    return val[:,order].sum(axis=2)/v*1.e-6,v
src=read(L/'sources.json')
assert sha(OP/'whole_frames.npz')==src['../operating_20261226/whole_frames.npz']
orig=arr(OP/'whole_frames.npz');ini=arr(C48/'initial.npz')
assert sha(C48/'initial.npz')==src['../stage1_synthesis_20261226/C48/initial.npz']
for f in ('section_geometry.csv','section_nominals.csv'):sha(L/f)
ref=list(csv.DictReader((L/'section_nominals.csv').open(encoding='utf-8-sig')))
geo={r['part']:r for r in csv.DictReader((L/'section_geometry.csv').open(encoding='utf-8-sig')) if r['section']!='edge'}
cor={};cuts={}
for tag in ['CSEG_31','SSEG_01']:
    x=orig[tag+'_xyz_m'].astype(float); el=orig[tag+'_connectivity'].astype(int)-1; cor[tag]=x[el]
    gg=geo[tag]
    cuts[tag]=(np.flatnonzero(abs(cor[tag][:,:,1].mean(1)-float(gg['height_m']))<1.e-4),float(gg['area_m2']),float(gg['W_m3']))
wrefs=[]; events=[]; states=[]; sectors=[]; mesh=[];freq=[];checks=[]
for k,d in [('W','W_114'),('E','E_D05'),('WE','WE_114_D05'),('E7',None),('WE7',None)]:
    ext=None if d else arr(H/k/'field.npz')
    shift=30 if k in ('E','E7') else 0
    for tag in ['CSEG_31','SSEG_01']:
        s=tag[0];c=cor[tag]
        if ext is None:
            field=arr(OP/d/(tag+'_dS.npy'))
            time=np.minimum(np.arange(len(field))*.25,len(field)*.25-.255)+shift
        else:
            field=ext[s+'_d'];time=ext['time']+shift
            assert np.max(abs(ext[s+'_x'][ext[s+'_e']]-c))<1.e-5
            assert sha(H/k/'field.npz')==read(H/k/'extraction.json')['array_sha256']
        ii,A,W=cuts[tag]
        n,mx,mz,mv,nom,loc,ratio,idx=section(c[ii],field[:,:,:,1][:,ii,:],A,W)
        watch={'peak_abs_local':int(np.argmax(abs(loc))),'peak_moment':int(np.argmax(mv))}
        if ext is None:
            for j in (237,240,242,374):
                ix=j-4*shift
                assert np.allclose(field[ix],orig[f'{tag}_{k}_{j}_S_Pa'],rtol=0,atol=0)
                refx=next(r for r in ref if r['part']==tag and r['load']==k and abs(float(r['time_s'])-time[ix])<1e-5)
                a0=float(refx['FE_over_nominal']);b0=float(refx['m_solid_MNm'])
                wrefs.append(dict(case=k,part=tag,t_s=time[ix],stored_M_MNm=sig(b0),check_M_MNm=sig(mv[ix]),stored_ratio=sig(a0),check_ratio=sig(ratio[ix]),ratio_abs_error=sig(abs(ratio[ix]-a0)),signed_increment_MPa=sig(loc[ix]),element=ii[idx[ix]]+1))
                watch['fixed_%d'%j]=ix
        else:watch['D07_95.75']=int(np.argmin(abs(time-95.75)))
        for why,ix in watch.items():
            z=sig
            events.append(dict(case=k,part=tag,selection=why,t_common_s=z(time[ix]),N_MN=z(n[ix]),Mx_MNm=z(mx[ix]),Mz_MNm=z(mz[ix]),M_MNm=z(mv[ix]),nominal_MPa=z(nom[ix]),delta_S22_absmax_signed_MPa=z(loc[ix]),element=ii[idx[ix]]+1,abs_ratio=z(ratio[ix]),delta_S22_max_MPa=z(field[ix,ii,:,1].astype(float).mean(1).max()*1.e-6),delta_S22_min_MPa=z(field[ix,ii,:,1].astype(float).mean(1).min()*1.e-6)))
assert len(wrefs)==24
save('check24',wrefs);save('events',events)
print('max ratio diff',max(float(r['ratio_abs_error']) for r in wrefs))
assert max(float(r['ratio_abs_error']) for r in wrefs)<1.e-4
# C31 regions: same 48 inner and 48 outer parent cells in 111.30-112.00 m.
C=cor['CSEG_31']
top=cuts['CSEG_31'][0]
rr=np.linalg.norm(C[top].mean(1)[:,[0,2]],axis=1)
inner=top[np.argsort(rr)[:48]];outer=top[np.argsort(rr)[48:]]
assert 162-1 in outer and 306-1 in outer
for reg in [inner,outer]:
    ang=np.arctan2(C[reg,:,2].mean(1),C[reg,:,0].mean(1))%(2*np.pi)
    reg[:]=reg[np.argsort(ang)]
assert np.max(abs(C[top,:,1].min(1)-111.3))<1.e-5 and np.max(abs(C[top,:,1].max(1)-112.0))<1.e-5
base_vol=None; raw={}
for k in ['R2','I2','R4','I4']:
    if k=='R2':
        c=C; parent=np.arange(len(c))
        vals=arr(C48/'CSEG_31_dS.npy')[:,:,:,1]; grav=ini['Gravity_CSEG_31'][:,:,1]
        steel=arr(C48/'SSEG_01_dS.npy')[:,:,:,1]; steelc=ini['steel_nodes'][ini['steel_conn']-1].astype(float)
        tt=np.minimum(np.arange(541)/4.,134.995);ff=ini['freq'].ravel()
    else:
        p=H/k; a=arr(p/'field.npz'); receipt=read(p/'extraction.json')
        assert sha(p/'field.npz')==receipt['array_sha256']
        key='I2_recovery' if k=='I2' else k
        mp=arr(M/key/'map.npz'); c=a['C_x'][a['C_e']];parent=mp['parent']
        assert np.array_equal(a['C_e'],mp['el']) and sha(M/key/'map.npz')==read(p/'case.json')['map']
        assert np.max(abs(a['C_x']-mp['x']-np.array([0.,109.2,0.])))<1.e-5
        vals=a['C_d'][:,:,:,1];grav=a['C_G'][:,:,1]
        steel=a['S_d'][:,:,:,1];steelc=a['S_x'][a['S_e']];tt=a['time'];ff=a['frequency'].ravel()
        assert np.max(abs(sc0-steelc))<1.e-5
        dc,run=[read(p/(job+'_review.json')) for job in ('dc','cont')]
        for job,r in zip(['dc','cont'],[dc,run]):
            assert r.get('complete',r.get('released')) and r['errors']==0 and r['input']==sha(p/'restart.inp')
            assert r['msg']==sha(p/(job+'.msg')) and r['dat']==sha(p/(job+'.dat'))
            checks.append(dict(case=k,job=job,seconds=r['seconds'],complete=r.get('complete',r.get('released')),errors=r['errors'],warnings=r['warning_count'],parent_warnings=len(r['parent_warnings']),frames=541 if job=='cont' else 0,sha_input=r['input']))
    assert len(ff)==30 and len(tt)==541 and np.allclose(tt,np.minimum(np.arange(541)/4.,134.995),atol=1e-5,rtol=0)
    for j,v in enumerate(ff):freq.append(dict(case=k,mode=j+1,Hz=sig(v)))
    if k=='R2':sc0=steelc
    sel=np.where(abs(steelc[:,:,1].mean(1)-113.4875)<1.e-4)[0]
    assert len(sel)==48
    sm=steel[:,sel,:].mean(axis=2,dtype=float)*1e-6
    w=gpvol(c,vals.shape[-1])
    for regname,reg in [('inner',inner),('outer',outer)]:
        o=np.stack([np.flatnonzero(parent==i) for i in reg])
        assert len(np.unique(o))==o.size
        assert np.min(c[o][:,:,:,1])>111.29998
        gt,vol=reduce(grav[None,:,:],w,o);gt=gt[0]
        delta,V=reduce(vals,w,o)
        if k=='R2':raw[regname]=V
        vol_diff=np.max(abs(V/raw[regname]-1)); assert vol_diff<5e-5
        total=delta+gt
        for j in [237,374]:
            for a0,eid in enumerate(reg):
                sectors.append(dict(case=k,region=regname,parent_element=eid+1,t_s=tt[j],volume_m3=sig(V[a0]),gravity_MPa=sig(gt[a0]),delta_MPa=sig(delta[j,a0]),total_MPa=sig(total[j,a0])))
        ia,ib=np.unravel_index(np.argmax(abs(delta)),delta.shape)
        ic,id1=np.unravel_index(np.argmax(total),total.shape)
        for typ,j in [('frame59',237),('frame93',374),('max_abs_delta',ia),('max_total',ic)]:
            a0=np.argmax(abs(delta[j]));b0=np.argmax(total[j])
            states.append(dict(case=k,region=regname,selection=typ,t_s=sig(tt[j]),parent_abs=reg[a0]+1,delta_absmax_signed_MPa=sig(delta[j,a0]),parent_tension=reg[b0]+1,total_max_MPa=sig(total[j,b0]),gravity_at_max_MPa=sig(gt[b0]),delta_at_max_MPa=sig(delta[j,b0]),steel_absmax_MPa=sig(abs(sm[j]).max())))
        if regname=='outer':
            ix=np.where(reg==161)[0][0]
            mesh.append(dict(case=k,n_elem=len(c),nip=vals.shape[2],max_volume_diff_ppm=sig(1e6*vol_diff),f1_Hz=sig(ff[0]),gravity_ring_MPa=sig(np.average(gt,weights=vol)),gravity_162_MPa=sig(gt[ix]),delta_162_59_MPa=sig(delta[237,ix]),total_162_59_MPa=sig(total[237,ix]),max_tension_region_MPa=sig(total[ic,id1]),max_parent=reg[id1]+1,max_t_s=tt[ic],max_delta_abs_59_MPa=sig(abs(delta[237]).max()),max_steel_abs_59_MPa=sig(abs(sm[237]).max())))
            print(k,[round(float(v),5) for v in list(mesh[-1].values())[4:]])
save('mesh',mesh);save('same_volume',sectors);save('envelopes',states);save('modes',freq);save('runs',checks)
(H/'hashes.json').write_text(json.dumps(hashes,indent=2,sort_keys=True))
