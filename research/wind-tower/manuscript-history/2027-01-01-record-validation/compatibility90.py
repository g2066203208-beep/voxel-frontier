"""Independent compatibility calculation on the mixed tower.
Decompose an area-fit change into the axial derivative of the interpolated
vertical displacement and the moving section boundary. Use the actual
polygonal wall contours. No assumption of plane sections is required.
This is a kinematic check of the nodal interpolant, not a recovery of the
incompatible internal modes of C3D8I. The displacement is incremental.
"""
from mesh90 import mesh_modal
from sections90 import *
from flexure90 import arm,gross
from collections import Counter

def faces(ends):
 pairs=[]
 for a,b in zip([0,1,2,3],[1,2,3,0]):pairs+=list(map(tuple,np.sort(ends[:,[a,b]],axis=1)))
 counts=Counter(pairs)
 assert set(counts.values())=={1,2}
 edge=[]
 for j,quad in enumerate(ends):
  for k in range(4):
   if counts[tuple(sorted(quad[[k,(k+1)%4]]))]==1:edge.append([j,k,(k+1)%4])
 assert len(edge)==96
 a,b,c=np.array(edge).T
 return a,b,c
def rule(n):
 xi,wt=np.polynomial.legendre.leggauss(n)
 P=np.array(list(__import__('itertools').product(xi,xi)))
 W=np.outer(wt,wt).ravel()
 QQ=np.array([[-1,-1],[1,-1],[1,1],[-1,1]],float)
 N=np.prod(1+P[:,None,:]*QQ[None,:,:],axis=2)*.25
 dN=np.stack([QQ[None,:,a]*(1+P[:,None,1-a]*QQ[None,:,1-a])*.25 for a in range(2)],axis=2)
 return N,dN,W
def integrate(el,u,ends,n,t_order=5):
 # Coordinates within the section use (-z,x) in this order.
 w0=arm(el[:,[0,3,7,4]]);wd=arm(el[:,[1,2,6,5]])-w0
 u0=u[:,[0,3,7,4],:];ud=u[:,[1,2,6,5],:]-u0
 ii,a,b=faces(ends)
 Qh,Wh=np.polynomial.legendre.leggauss(t_order)
 L=np.array([[1-1/np.sqrt(3),1+1/np.sqrt(3)],[1+1/np.sqrt(3),1-1/np.sqrt(3)]])/2
 N,dN,W=rule(n)
 yr=np.einsum('pa,eai->epi',N,wd)
 Udot=(N@ud).reshape(-1,90)
 flux=0.;area=0.
 for lam,weight in zip((Qh+1)/2,Wh/2):
  r=w0+wd*lam;v=u0+ud*lam
  J=np.einsum('paj,eai->epij',dN,r)
  det=np.linalg.det(J); assert np.abs(det).min()>0
  weights=(np.abs(det)*W).ravel()
  y=(N@r).reshape(-1,2)
  B=np.c_[np.ones(len(y)),y]
  D=B.T*weights
  H=np.linalg.inv(D@B)
  coef=H@(D@(N@v).reshape(-1,90))
  xi=np.einsum('epji,epi->epj',np.linalg.inv(J),yr)
  dNdt=np.einsum('paj,epj->epa',dN,xi)
  vt=Udot-(dNdt@v).reshape(-1,90)
  area=area+weight*(H@(D@vt))
  # Boundary motion in actual section coordinates. ds folded into the
  # area swept by a segment of unit parametric length in the t direction.
  A1=r[ii,a];A2=r[ii,b];e=A2-A1
  normals=np.c_[e[:,1],-e[:,0]]
  normals*=np.sign(np.sum(normals*((A1+A2)/2-r[ii].mean(1)),axis=-1))[:,None]
  def boundary(X):return L@np.stack([X[ii,a],X[ii,b]],axis=1)
  yb=boundary(r).reshape(-1,2)
  Vb=boundary(v).reshape(-1,90)
  Db=np.c_[np.ones(len(yb)),yb]
  wn=.5*np.einsum('epi,ei->ep',boundary(wd),normals).ravel()
  flux=flux+weight*(H@((Db.T*wn)@(Vb-Db@coef)))
 return area[1:].T,flux[1:].T

def run(c):
 K,x,ix,det=mesh_modal(c)
 d,g,ns,S=fields(c)
 dims=js(c+'_modes/proof.json')['blocks']
 offset=0
 for k,n in dims:
  if k=='CSEG_31-1':break
  offset+=n
 assert k=='CSEG_31-1' and n==len(x)
 u=np.load(c+'_modes/nodes.npy','r')[:,offset:offset+n,1].T.astype(float)
 ids=sliceidx(ns,'C31')
 sig=S[:,ids,:3].astype(float).reshape(90,len(ix),-1,3).mean(2)*1.e-6
 E=36500.;nu=.2
 y=x[ix].mean(1)[:,1]
 layers=np.unique(np.round(y,3));assert len(layers)==len(K)
 operators=[];errors=[]
 for j,mid in enumerate(layers):
  keep=np.where(abs(y-mid)<1e-4)[0]
  cells=ix[keep];el=x[cells]
  hn=np.ptp(el[...,1],axis=1)
  assert hn.min()>0 and np.ptp(hn)<1.e-5
  area,flux=integrate(el,u[cells],cells[:,[0,3,7,4]],2)
  area2,flux2=integrate(el,u[cells],cells[:,[0,3,7,4]],3,7)
  face=K[j,3];beam=K[j,4]
  norm=np.linalg.norm
  errors.append(dict(mid_m=mid,
       geometric_relative=norm(area+flux-face)/norm(face),
       independent_relative=norm(area-area2+flux-flux2)/norm(face),
       strain_relative=norm(area-area2)/norm(face),
       boundary_relative=norm(flux-flux2)/norm(face)))
  assert max(list(errors[-1].values())[1:])<2e-6,errors[-1]
  _,A,L=gross(el)
  H=(A[:,None]*arm(el.mean(1)))@np.linalg.inv(L.sum(0))*hn[0]
  assert norm(sig[:,keep,1]@H/E-beam)/norm(beam)<1e-5
  side=-nu*(sig[:,keep,0]+sig[:,keep,2])@H/E
  operators.append([K[j,0],K[j,1],K[j,2],face,beam,side,area-beam-side,flux,area+flux-face])
 result=[]
 direct=readcsv(c+'_mesh_check.csv')
 for p in direct:
  rc=p['record'];q=conv(d,record('8'+rc))[:,int(round(float(p['at_M_s'])/.005))]
  from mesh90 import flange_mid
  if p is direct[0]:mv=flange_mid(c,g,ns,S)
  vec=q@mv
  assert abs(np.linalg.norm(vec)-float(p['MF_magnitude']))<1e-5
  vec/=np.linalg.norm(vec)
  values=np.einsum('jkmv,m,v->jk',np.array(operators),q,vec)*1.e6
  names=['outside','middle','inside','area_fit','beam','transverse','interpolation','taper','residual']
  total=values.sum(0)
  assert max(abs(total[j]-float(p[z+'_urad']))for j,z in enumerate(['outer','middle','inner','area','beam']))<1.e-5
  assert abs(total[-1])<.00001
  for j,val in enumerate(list(values)+[total]):
   result.append(dict(model=c,record=rc,t_s=p['at_M_s'],layer=j+1 if j<len(K)else 'all',
    mid_m=layers[j] if j<len(K)else '',**dict(zip(names,val))))
 csvout(c+'_compatibility.csv',result)
 dump(c+'_compatibility.json',dict(method='nodal interpolant',element=ns['C31']['element'],errors=errors))
 print(c,len(result),'largest absolute residual urad',max(abs(r['residual'])for r in result))
if __name__=='__main__':
 for c in sys.argv[1:]:run(c)