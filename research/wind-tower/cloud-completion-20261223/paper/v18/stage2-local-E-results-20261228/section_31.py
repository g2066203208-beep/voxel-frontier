"""C31 C3D8R axial stress at original integration-point locations, no nodal averaging."""
from pathlib import Path
import csv, io, numpy as np, hashlib
here=Path(__file__).resolve().parent
assert here.drive.upper()=='D:' and __debug__
r=here.parents[1]
ref=r/'stage1_synthesis_20261226/C48'
other=r/'stage2_identification_20261226'
text=(ref.parent/'run.inp').read_bytes().replace(b'\r\n',b'\n')
assert b'CSEG_31-1.SURF_TOP, FLANGE_SOLID-1.SURF_BEARING' in text
block=text.split(b'*Part, name=CSEG_31\n*Node\n')[1].split(b'*End Part')[0]
assert b'material=C65' in block and b'orientation=' not in block.lower()
a,b=block.split(b'*Element, type=C3D8R\n')
n=np.loadtxt(io.BytesIO(a),delimiter=',');e=np.loadtxt(io.BytesIO(b.split(b'*')[0]),delimiter=',',dtype=int)
assert np.array_equal(e[:,0],np.arange(1,385)) and np.array_equal(n[:,0],np.arange(1,len(n)+1))
xyz=n[e[:,1:]-1,1:].mean(1)+[0.,109.2,0.]
with np.load(other/'C96/critical.npz')as z:
    fine=z['C31_nodes'].astype(float)[z['C31_conn']-1].mean(1)
assert fine.shape==(768,3) and np.max(abs(xyz-(fine[:384]+fine[384:])*.5))<1.e-5
def save(name,rr):
    with (here/name).open('x',newline='',encoding='utf-8-sig')as o:
        w=csv.DictWriter(o,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
groups=[];circle=[];axes=[]
models=dict(P100=ref,C96=other/'C96',P99=other/'P99',P101=other/'P101')
for v in ['ES01_99','ES01_101','EC31_99','EC31_101']:models[v]=here/v/'out'
def tensor(a):
    x,y,z,u,v,w=a
    return np.array([[x,u,v],[u,y,w],[v,w,z]])
for name,p in models.items():
    count=96 if name=='C96' else 48
    ids=np.arange(count*8);pts=fine if count==96 else xyz
    radius=np.hypot(pts[:,0],pts[:,2])
    theta=np.degrees(np.arctan2(pts[:,2],pts[:,0]))%360
    with np.load(p/'initial.npz')as h:
        init=h['PT_BALANCE_CSEG_31'][:,0,:].astype(float)/1.e6
        grav=h['Gravity_CSEG_31'][:,0,:].astype(float)/1.e6
    if (p/'local.npz').is_file():
        with np.load(p/'local.npz')as q:delta=q['CSEG_31_dS']
    else:delta=np.load(p/'CSEG_31_dS.npy',mmap_mode='r')
    assert delta.shape==(541,count*8,1,6)
    steps={'PT_BALANCE':init,'Gravity':grav,'59.25 s':grav+delta[237,:,0,:].astype(float)/1.e6,
           '93.25 s':grav+delta[373,:,0,:].astype(float)/1.e6}
    for hgt in (109.55,110.25,110.95,111.65):
        layer=ids[abs(pts[:,1]-hgt)<1.e-5];assert len(layer)==count*2
        ix=layer[np.argsort(radius[layer])]
        for zone,z in [('inner',ix[:count]),('outer',ix[count:])]:
            assert np.ptp(radius[z])<.00002
            z=z[np.argsort(theta[z])]
            if hgt==111.65 and name in ('P100','C96'):
                for i in z:
                    circle.append(dict(job=name,zone=zone,element=i+1,Y_m=pts[i,1],radius_m=radius[i],theta_deg=theta[i],
                        pre_MPa=init[i,1],grav_MPa=grav[i,1],at_59_25_MPa=steps['59.25 s'][i,1],at_93_25_MPa=steps['93.25 s'][i,1]))
            for label,s in steps.items():
                v=s[z,1];row=dict(job=name,Y_m=hgt,zone=zone,step=label,n=count,positive=int((v>0).sum()),
                      min_MPa=v.min(),mean_MPa=v.mean(),max_MPa=v.max(),eid_max=z[v.argmax()]+1,eid_min=z[v.argmin()]+1)
                groups.append(row)
                if name in ('P100','C96') and hgt==111.65:
                    print(name,zone,label,row['positive'],*(round(a,3)for a in [v.min(),v.mean(),v.max()]))
    if name!='C96':
        m=steps['59.25 s'][161]
        w,Q=np.linalg.eigh(tensor(m))
        axes.append(dict(job=name,element=162,ip=1,t_s=59.25,pre_S22_MPa=init[161,1],gravity_S22_MPa=grav[161,1],
          delta_S22_MPa=m[1]-grav[161,1],total_S22_MPa=m[1],principal_max_MPa=w[-1],abs_nY=abs(Q[1,-1])))
        if name=='P100':assert abs(w[-1]-26.3692357873)<1.e-8
assert len(circle)==288 and len(groups)==256
save('C31_rings.csv',groups);save('C31_azimuth.csv',circle);save('C31_axis.csv',axes)
