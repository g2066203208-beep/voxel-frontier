"""Compare equal volumes, not a moving maximum. Read extracted PT_BALANCE fields locally."""
from pathlib import Path as P
import numpy as np,csv,hashlib,json,itertools,sys
def save(name,rows):
    with open(name+'.csv','w',encoding='utf-8-sig',newline='')as a:
        w=csv.DictWriter(a,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def sha(f):return hashlib.sha256(P(f).read_bytes()).hexdigest()
def geo(x,e):
    c=x[e]
    sign=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])
    jac=[]
    for q in sign/np.sqrt(3):
        D=np.array([sign[:,i]*np.prod(np.delete(1+sign*q,i,axis=1),axis=1)/8 for i in range(3)])
        a=np.linalg.det(D@c);assert a.min()>0;jac.append(a)
    return c.mean(1),np.array(jac).T
h=P.cwd().resolve();assert __debug__
old=np.load('I2/map.npz')
cent,jac=geo(old['x'],old['el'])
Y=np.round(cent[:,1]+109.2,3);layers=sorted(set(Y));assert len(layers)==4
rad=np.linalg.norm(cent[:,[0,2]],axis=1)
inside=np.zeros(len(cent),bool)
for y in layers:inside[Y==y]=rad[Y==y]<rad[Y==y].mean()
base=np.load('R2_reference.npz')
sumtable=[];wall=[];bands=[];sub=[]
for kind in (sys.argv[1:]or ['R2','I2','R4','I4','R8']):
    geom='I2' if kind=='R2' else kind
    f=kind+'_fields.npz'
    assert sha(f)==json.loads(P(kind+'_verify.json').read_text())['array_sha256']
    assert sha(geom+'/map.npz')==json.loads(P(geom+'/case.json').read_text())['map_hash']
    o=np.load(f);m=np.load(geom+'/map.npz');x,e,parent=[m[k]for k in ['x','el','parent']]
    center,g=geo(x,e);vol=g.sum(1)
    assert np.allclose(np.bincount(parent,weights=vol),jac.sum(1),rtol=1e-9)
    assert len(np.unique(parent))==384
    n=8 if kind in ('I2','I4') else 1
    assert np.array_equal(o['S_id'][:,0],np.repeat(np.arange(1,len(e)+1),n))
    assert np.array_equal(o['S_id'][:,1],np.tile(np.arange(1,n+1),len(e)))
    assert np.array_equal(o['U_id'][:,0],np.arange(1,len(x)+1))
    if kind=='R2':assert np.array_equal(base['PT_BALANCE_CSEG_31'][:,0],o['S'])
    assert o['S_PT'].shape[0]==36
    force=o['S_PT'][:,0].astype(float)*.00112e-6
    v=o['S'][:,1].astype(float).reshape(-1,n)*1e-6
    # The two rearrangement inequalities bound Jacobian-weighted means
    # for every possible numbering of the eight integration points.
    z=np.sort(v,axis=1);a=np.sort(g,axis=1)
    lo=(a*z[:,::-1]).sum(1)/vol;hi=(a*z).sum(1)/vol
    s=v.mean(1)
    for y in layers:
        for name,cond in [('inner',inside),('outer',~inside)]:
            b=((Y==y)&cond)[parent];w=vol[b]
            def avg(arr):return float(np.average(arr[b],weights=w))
            low,mid,high=map(avg,[lo,s,hi])
            assert low<=mid+1e-8 and mid<=high+1e-8
            bands.append(dict(job=kind,lower_m=round(y-.35,2),upper_m=round(y+.35,2),side=name,
                elements=int(sum(b)),n_ip=int(sum(b)*n),volume_m3=sum(w),mean_ip_then_vol_MPa=mid,
                lower_bound_MPa=low,upper_bound_MPa=high,n_tension_ip=int((v[b]>0).sum()),
                min_ip_MPa=v[b].min(),max_ip_MPa=v[b].max()))
            if name=='inner' and y==layers[-1]:inner=mid
    if kind in ['R4','I4','R8','I2','R2']:
        for yy in np.unique(np.round(center[:,1],4)):
            a=np.where(np.isclose(center[:,1],yy,atol=1e-5))[0]
            b=a[np.argsort(np.linalg.norm(center[a][:,[0,2]],axis=1))].reshape(int(kind[-1]),48)
            for j,ids in enumerate(b):
                sub.append(dict(job=kind,y_m=round(yy+109.2,4),layer_in_to_out=j+1,mean_MPa=np.average(s[ids],weights=vol[ids]),
                    min_MPa=s[ids].min(),max_MPa=s[ids].max(),tension=int((s[ids]>0.).sum())))
    # Use precisely the same original nodal rings in all five models.
    u=o['U'][:720,1].astype(float)*1000
    profile=[]
    for y in sorted(set(np.round(x[:720,1],4))):
        ids=np.where(np.abs(x[:720,1]-y)<1e-5)[0]
        j=ids[np.argsort(np.linalg.norm(x[ids][:,[0,2]],axis=1))].reshape(3,48)
        r=np.linalg.norm(x[j][:,:,[0,2]],axis=2).mean(1)
        ux=u[j].mean(1)
        err=ux[1]-np.interp(r[1],r[[0,2]],ux[[0,2]])
        wall.append(dict(job=kind,y_m=round(109.2+y,3),u2_in_mm=ux[0],u2_mid_mm=ux[1],u2_out_mm=ux[2],departure_mm=err))
        profile.append(err)
    rec=dict(job=kind,pt_MN=force.sum(),top_inner_MPa=inner,top_outer_MPa=mid,
        outer_bound_low=low,outer_bound_high=high,top_outer_tension_IP=bands[-1]['n_tension_ip'],top_outer_all_IP=bands[-1]['n_ip'],
        U2_departure_rms_mm=np.sqrt(np.mean(np.square(profile))),U2_departure_max_mm=np.max(np.abs(profile)),
        outer_top_max_IP_MPa=bands[-1]['max_ip_MPa'],inner_top_min_IP_MPa=bands[-2]['min_ip_MPa'],
        ALLAE_over_ALLIE=o['ALLAE'][-1,1]/o['ALLIE'][-1,1])
    for k in ['ALLAE','ALLSE','ALLIE','ALLSD','ALLWK','ALLPD','ALLFD']:rec[k+'_J']=o[k][-1,1]
    print(kind,'tendon,inner,outer,lo,hi,n+,n,rms,absmax,peak',np.round(list(rec.values())[1:11],7).tolist(),flush=True)
    print('U2',np.round(profile,4))
    sumtable.append(rec)
save('recheck_summary',sumtable);save('recheck_bands',bands);save('recheck_U',wall)
if sub:save('recheck_layers',sub)
