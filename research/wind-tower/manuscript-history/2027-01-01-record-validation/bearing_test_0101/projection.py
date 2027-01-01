# Bilinear projection method taken unchanged from upstream independent/check_interface.py
# SHA256 EAA1316FFBB6AC17E9E0345045CF0354363FD1E95BE3E219ECA20DD7C7F8D101
import numpy as np
def dot(a,b):return np.sum(a*b,axis=-1)
def length(x):return np.linalg.norm(x,axis=-1)
def bilinear(X,Q,orth=False,margin=1.e-10):
 # Find admissible projections onto bilinear C31 S4 patches. Acceptance is within the face,
 # selecting minimum geometric distance across candidates. Never extend a physical edge.
 # Broad-phase bounds: every vertical hit, or normal hit closer than 0.25 m in all coordinates.
 pad=.25 if orth else max(margin,1.e-9)
 dims=[0,1,2]if orth else[0,2]
 ok=(X[:,None,dims]>=Q[None,:,:,dims].min(2)-pad).all(2)&(X[:,None,dims]<=Q[None,:,:,dims].max(2)+pad).all(2)
 i,j=np.nonzero(ok)
 a=Q[j,0];b=Q[j,1]-a;c=Q[j,3]-a;d=Q[j,2]+a-Q[j,1]-Q[j,3]
 u=.5*np.ones(len(i));v=u.copy()
 def delta():
  return X[i]-a-b*u[:,None]-c*v[:,None]-d*(u*v)[:,None], b+d*v[:,None],c+d*u[:,None]
 for _ in range(12):
  R,du,dv=delta()
  if orth:
   # R·du = R·dv = 0 yields the stationarity equations of squared distance.
   aa=dot(du,du);dd=dot(dv,dv);bb=cc=dot(du,dv)-dot(R,d)
   p=dot(R,du);q=dot(R,dv)
  else:
   aa,bb,cc,dd=du[:,0],dv[:,0],du[:,2],dv[:,2]
   p,q=R[:,0],R[:,2]
  det=aa*dd-bb*cc
  assert np.all(np.abs(det)>1e-8)
  U=(dd*p-bb*q)/det;V=(aa*q-cc*p)/det
  u+=U;v+=V
  if max(abs(U).max(),abs(V).max())<1.e-13:break
 R,du,dv=delta();normal=np.cross(du,dv);normal/=length(normal)[:,None]
 assert (normal[:,1]>0).all()
 g=dot(R,normal)if orth else R[:,1]
 if orth:
  assert np.max(length(R-g[:,None]*normal))<1.e-10
  assert np.all(det>0.)
 else:assert abs(R[:,[0,2]]).max()<1.e-10
 diffs=np.maximum.reduce([-u,u-1,-v,v-1,np.zeros(len(u))])
 valid=(diffs<=margin)
 if orth:valid&=abs(g)<pad
 # Prefer a strictly interior projection. Multiple admissible normal roots on neighbouring
 # facets are explicitly counted and the shorter geometric distance retained.
 dist=np.where(valid,abs(g),np.inf);count=np.bincount(i[valid],minlength=len(X))
 order=np.lexsort((j,dist,i));ix=order[np.r_[True,np.diff(i[order])!=0]]
 ix=ix[valid[ix]];idx=i[ix]
 def scatter(q,fill=np.nan):
  ret=np.full(len(X),fill,dtype=float);ret[idx]=q[ix]
  return ret
 return dict(gap_mm=scatter(g)*1000,face=scatter(j,-1).astype(int),u=scatter(u),v=scatter(v),
             n_candidates=count,tilt_deg=scatter(np.degrees(np.arccos(np.clip(normal[:,1],-1.,1.)))))
def interp(Y,hit):
 assert (hit['face']>=0).all()
 u=np.clip(hit['u'],0,1);v=np.clip(hit['v'],0,1)
 N=np.column_stack([(1-u)*(1-v),u*(1-v),u*v,(1-u)*v])
 return np.sum(Y[hit['face']]*N[:,:,None],axis=1)

