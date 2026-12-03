from pathlib import Path
import numpy as np,pandas as pd
from scipy.linalg import eigh
w=Path(__file__).resolve().parent
v=np.load(w/'native_translation.npz')
u=v['u'].astype(float);ring=v['ring'];mass=v['mass'];freq=v['freq'];nodes=v['node']
parts=[]
for name,mask in [('hub',nodes==900001),('nacelle',nodes==900002),('blades',(nodes!=900001)&(nodes!=900002))]:
    exact=(np.sum(u[0,mask]**2,axis=1)*mass[mask]).sum()/ring[0,0]**2
    moved=mass[mask].sum()*np.sum(ring[0]**2)/ring[0,0]**2
    parts.append([name,mass[mask].sum(),exact,moved,exact-moved])
p=pd.DataFrame(parts,columns='group actual_kg native_generalized_kg at_ring_generalized_kg difference_kg'.split())
print(p);p.to_csv(w/'rna_mass.csv',index=False)
native=w.parent/'r57-native'
if not native.exists():native=Path('work/he_modal')
import json
compliance=json.loads((native/'native_compliance_mm_per_kN.json').read_text())['RingX']['SET_TOWER_TOP']
static=w.parent/'static-dynamic'
if not static.exists():static=Path('work/he_stiff')
c=pd.read_csv(static/'curve.csv').query('0<u<=.5')
alpha=(c.u@c.F_kN)/(c.u@c.u)*compliance/1000
res=[]
for n in [5,10,20,30]:
    uu=u[:n]; r=ring[:n]
    old=np.einsum('ina,n,jna->ij',uu,mass,uu)
    for label,m in [('native',np.eye(n)),('translated_to_ring',np.eye(n)-old+r@r.T*mass.sum())]:
        mineig=np.linalg.eigvalsh(m)[0]
        assert mineig>0
        for branch,scale in [('original',1),('static_only',alpha)]:
            vals,q=eigh(np.diag((2*np.pi*freq[:n])**2)*scale,m)
            proj=r.T@q
            # Select the FA-dominant of the lowest pair (X and Z horizontal).
            j=int(np.argmax(np.abs(proj[0,:2])))
            res.append([n,label,branch,scale,mineig,np.sqrt(vals[j])/(2*np.pi),np.sqrt(vals[1-j])/(2*np.pi),1/proj[0,j]**2])
d=pd.DataFrame(res,columns='modes mass_model stiffness_model K_multiplier min_mass_eigenvalue fore_aft_Hz other_Hz generalized_kg'.split())
print(d.tail(4));d.to_csv(w/'native_projection.csv',index=False)
from scipy.signal import cont2discrete,ss2tf,lfilter
gamma=pd.read_csv(native/'modal_inputs.csv').sort_values('mode').participation_x.to_numpy()
rhs=gamma-u[:,:,0]@mass+ring[:,0]*sum(mass)
gam=q.T@rhs; obs=ring[:,0]@q
motions=[]
for rid in [157,158,202,203]:
    raw=(static/f'rec{rid}').read_text().splitlines();count=int(raw[15].split()[0])
    g=np.fromstring(' '.join(raw[45:45+(count+9)//10]),sep=' ')
    assert len(g)==count
    ag=np.r_[g[:951]*3.1/max(abs(g)),np.zeros(4050)]
    disp=np.zeros_like(ag)
    for om,pf,fac in zip(np.sqrt(vals),gam,obs):
        sys=(np.array([[0.,1.],[-om**2,-2*.01438470*om]]),np.array([[0.],[-pf]]),np.array([[1.,0.]]),np.zeros((1,1)))
        aa,bb,cc,dd,_=cont2discrete(sys,.02,method='foh')
        num,den=ss2tf(aa,bb,cc,dd)
        disp+=fac*lfilter(num[0],den,ag)
    motions.append([rid,np.min(disp),np.max(disp),np.ptp(disp)])
pd.DataFrame(motions,columns='record min_m max_m swing_m'.split()).to_csv(w/'projection_earthquake.csv',index=False)
print(motions)
