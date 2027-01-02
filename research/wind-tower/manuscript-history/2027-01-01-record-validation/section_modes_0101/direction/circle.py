"""Bound two directional truncation errors for a fixed discrete trace over a full circle.
Inputs are actual bending moment histories W, E(0), E(+90), in shape (4, 2, nt).
Row 0 = reference; rows 1... are the alternatives. Angles in radians internally.
All stored results in percent or degrees. Bounds concern angular discretisation only.
"""
import numpy as np
import math
pi=np.pi
def basis(theta):
    return np.stack([np.ones_like(theta),np.cos(theta),np.sin(theta),np.cos(2*theta),np.sin(2*theta)],axis=-1)
def dot(x,y):
    return np.einsum('...it,...it->...t',x,y)
def coef(w,a,b):
    aa=dot(a,a);bb=dot(b,b)
    return np.stack([dot(w,w)+(aa+bb)*.5,2*dot(w,a),2*dot(w,b),(aa-bb)*.5,dot(a,b)],axis=-1)
def curv(C):
    return float((np.hypot(C[:,1],C[:,2])+4.*np.hypot(C[:,3],C[:,4])).max())
def margins(C,h):
    scale=float(np.max(np.abs(C)))
    return (h*h/8)*curv(C)+scale*4e-13
def grid(C,l,r,h,thin=False):
    # Every row is a trigonometric polynomial of degree <= 2 in the angle.
    # The upper envelope never exceeds the chord of endpoint maxima by more than E.
    # For the lower bound keep the two *different* endpoint winners. Their
    # chord deficits are d1*u and d0*(1-u) for u in [0,1].  Take the smaller.
    E=margins(C,h)
    if thin:
        yl=l@C.T; il=np.argmax(yl,1)
        rows=np.arange(len(il)); L=yl[rows,il];ir=np.roll(il,-1);R=np.roll(L,-1)
        d0=np.maximum(0.,L-yl[rows,ir])
        d1=np.maximum(0.,R-np.roll(yl[rows,np.roll(il,1)],-1))
    else:
        x=np.vstack((l,r))@C.T; ix=np.argmax(x,1)
        il,ir=np.split(ix,2)
        L,R=np.split(x[np.arange(len(ix)),ix],2)
        d0=np.maximum(0.,L-np.einsum('ij,ij->i',l,C[ir]))
        d1=np.maximum(0.,R-np.einsum('ij,ij->i',r,C[il]))
    D=d0*d1/np.maximum(1.e-250,d0+d1)
    if thin:
        # Drop only rows whose endpoint gaps on BOTH ends of EVERY arc exceed
        # D+2E, hence they cannot contribute even across a change of winner.
        tol=D+2*E
        keep=(yl >= (L-np.maximum(tol,np.roll(tol,1)))[:,None]).any(0)
        return C[keep]
    return np.stack([L,R]),E,D
def reduce_exact(C):
    for n in (32,128):
        l=basis(2*pi/n*np.arange(n))
        C=grid(C,l,None,2*pi/n,True)
        if len(C)<=32:break
    return C
def scan(C,H,tol=.00004):
    """C is a list of full squared traces, H their squared error energies.
    Return lower/upper bounds on maximal % error, witness angles, endpoint comparisons.
    A branch is split if its bound can affect the reported precision or the 1% count.
    """
    k=len(C)-1
    assert H.shape==(k+1,5)
    C=[reduce_exact(e) for e in C]
    low=np.zeros((2,k))-1.
    arg=np.zeros((2,k))
    retired=low.copy()
    n=32; h=2*pi/n; a=h*np.arange(n); visited=0
    for depth in range(31):
        visited+=len(a)
        angles=np.stack([a,a+h])
        left,right=basis(angles)
        triples=[grid(z,left,right,h) for z in C]
        F,E,D=map(np.stack,zip(*triples))
        D=D[:,None,:];E=E[:,None,None]
        V=(basis(angles)@H.T).transpose(2,0,1)
        vE=(np.hypot(H[:,1],H[:,2])+4*np.hypot(H[:,3],H[:,4]))[:,None,None]*h*h/8+np.max(abs(H),axis=1)[:,None,None]*4e-13
        assert np.min(F)>0 and np.min(V[0])>0
        A=(1.-np.sqrt(F[1:]/F[0]))*100.
        B=np.sqrt(np.maximum(V[1:],0)/V[0])*100.
        if depth==0:
            x0=np.stack((A[:,0,0],B[:,0,0]))
            principal=np.stack((abs(A[:,0,::8]).max(1),B[:,0,::8].max(1)))
        obs=np.stack((abs(A),B)).reshape(2,k,-1)
        idx=np.argmax(obs,axis=2);val=np.take_along_axis(obs,idx[...,None],axis=2)[...,0]
        arg=np.where(val>low,angles.ravel()[idx],arg);low=np.maximum(low,val)
        # Endpoint ratios bound a positive ratio of affine functions on an interval.
        over=np.sqrt((F[1:]+E[1:])/np.maximum(F[0]-D[0]-E[0],1.e-90))-1.
        under=1.-np.sqrt(np.maximum(0.,F[1:]-D[1:]-E[1:])/(F[0]+E[0]))
        time=np.sqrt(np.maximum(V[1:]+vE[1:],0.)/np.maximum(V[0]-vE[0],1.e-90))
        upper=100.*np.stack((np.maximum(over,under),time)).max(2)
        active=((upper>low[...,None]+tol)|((upper>1.)&(low[...,None]<=1.))).any((0,1))
        if not np.all(active):
            retired=np.maximum(retired,upper[:,:,~active].max(2))
        if not np.any(active):break
        h*=.5;a=np.concatenate((a[active],a[active]+h))
    else:raise RuntimeError('unresolved bounds')
    hi=np.maximum(retired,low)
    assert np.all(hi-low<=tol+1.e-11)
    assert np.all((low>1.)==(hi>1.))
    assert np.all(principal>=abs(x0)-1.e-9) and np.all(principal<=low+1.e-8)
    return low,hi,arg,x0,principal,depth,visited,[len(e) for e in C]
def evaluate(w,a,b,tol=.00004):
    F=coef(w,a,b)
    H=np.vstack((F[0].sum(0),coef(w[1:]-w[0],a[1:]-a[0],b[1:]-b[0]).sum(1)))
    return scan(list(F),H,tol)
def at(w,a,b,theta):
    y=w+math.cos(theta)*a+math.sin(theta)*b
    L=dot(y,y)
    I=L.argmax(1)
    P=np.sqrt(L[np.arange(len(I)),I])
    sign=(1.-P[1:]/P[0])*100.
    d=y[1:]-y[0];E=np.sqrt(dot(d,d).sum(1)/L[0].sum())*100.
    return sign,E,I,P
