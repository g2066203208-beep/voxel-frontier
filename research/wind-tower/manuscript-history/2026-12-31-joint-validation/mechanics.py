"""Fixed integration point calculations. The difference of two von Mises values
is factored exactly by the sum of the two deviators; both models have the same
steel flange and IP order. Principal stress is split into S22 and lambda1-S22.
"""
from pathlib import Path as P
import sys,numpy as np,pandas as pd,io,json
from series import csvout,older,native,sigma,vm,principal,zones,xyz,NS
signs=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
gp=signs[[0,1,3,2,4,5,7,6]]/np.sqrt(3)
fun=np.prod(1+gp[:,None,:]*signs[None,:,:],axis=2)/8
der=np.stack([signs[None,:,k]*np.prod(np.delete(1+gp[:,None,:]*signs[None,:,:],k,axis=2),axis=2)/8 for k in range(3)],axis=2)
def plate(r,p):
 nodes=p.read_bytes().split(b'*Part, name=FLANGE_SOLID\n*Node\n')[1].split(b'*Element,')[0]
 a=np.loadtxt(io.BytesIO(nodes),delimiter=',')
 assert np.array_equal(a[:,0],np.arange(1,len(a)+1))
 pts=a[:,1:]+[0,112,0];assert np.max(abs(pts-r.F_xyz))<1.e-5
 geom=pts[r.F_cn-1];J=np.einsum('iak,eaj->eikj',der,geom)
 w=np.linalg.det(J);assert w.min()>0 and abs(w.sum()-1.127175707)<1.e-7
 pos=np.einsum('ia,eaj->eij',fun,geom)
 return w.reshape(-1),pos.reshape(-1,3)
def q99(s,w):
 j=np.argsort(s);return float(s[j[np.searchsorted(np.cumsum(w[j]),.99*np.sum(w))]])
def vol_stats(s,w):
 u=vm(s);return np.max(u),np.average(u,weights=w),q99(u,w)
def M_contribution(x,y,a):
 v=x+y;v=v.copy();v[...,:3]-=np.mean(v[...,:3],axis=-1,keepdims=True)
 return 1.5*np.sum(v*a*np.array([1,1,1,2,2,2]),axis=-1)/(vm(x)+vm(y))
def sec(r,i,j):
 # Reduced integration bricks. At the mid-height of one layer use the chordal plane, not a circular substitute.
 g=r.C_xyz[r.C_cn-1]
 assert len(g)==len(r.g['C'])
 c=g.mean(axis=1)
 use=np.flatnonzero(np.isclose(c[:,1],c[j,1],atol=1.e-5,rtol=0.))
 assert j in use
 low=[0,3,7,4];high=[1,2,6,5]
 assert np.max(np.ptp(g[:,low,1],axis=1))<.00001 and np.min(g[:,high,1]-g[:,low,1])>.001
 b=.5*(g[use][:,low,:]+g[use][:,high,:])
 x=b[:,:,0];z=b[:,:,2];area=.5*abs(np.sum(x*np.roll(z,1,axis=1)-z*np.roll(x,1,axis=1),axis=1))
 assert np.min(area)>0.
 loc=c[use];mat=np.column_stack((np.ones(len(use)),loc[:,0],loc[:,2]))
 m=mat.T@(area[:,None]*mat)
 s=sigma(r,'C',i)[use];stress=s[:,1]
 force=mat.T@(area*stress);beta=np.linalg.solve(m,force)
 res=stress-mat@beta
 assert np.max(abs(mat.T@(area*res)))<1.e-8
 jj=np.where(use==j)[0][0];X=mat[jj]
 plane=X*beta;angle=np.degrees(np.arctan2(X[2],X[1]))%360
 return dict(y_m=c[j,1],theta_deg=angle,radius_m=np.hypot(X[1],X[2]),points=len(use),area_m2=area.sum(),
   N_MN=force[0],Mx_MNm=-force[2],Mz_MNm=force[1],M_MNm=np.hypot(*force[1:]),mean_MPa=plane[0],bend_MPa=plane[1:].sum(),
   residual_MPa=res[jj],S22_MPa=stress[jj],P1_MPa=principal(s[jj])[-1],nonaxial_MPa=principal(s[jj])[-1]-stress[jj])
def archive_alt():
 a=np.load('G648_available.npz')
 b=NS(g={},pt={},delta={},C_xyz=a['C_xyz'],C_cn=a['C_cn'],F_xyz=a['F_xyz'],F_cn=a['F_cn'])
 for k in ['F','C','S']:
  b.g[k]=a['Gravity_'+k].astype(float);b.pt[k]=a['PT_BALANCE_'+k].astype(float)
  if k!='F':b.delta[k]=a[k+'_delta']
  else:b.delta[k]={i:a['F_'+str(i)] for i in [237,242,374]}
 return b
def get_pair(root,tag):
 mesh,action=tag.split('_')
 if mesh in ['G648','G624','G324']:
  a=older(root,mesh,action)
  b=archive_alt() if mesh=='G648' else native(mesh+'_data',action)
  inp=(root/'WE50_R05_7308_20261229/CONC10/run.inp') if mesh=='G648' else P(mesh)/'run.inp'
 else:
  a=native(mesh+'A_data',action);b=native(mesh+'B_data',action);inp=P(mesh+'B/run.inp')
 assert np.array_equal(a.C_cn,b.C_cn) and np.array_equal(a.F_cn,b.F_cn)
 return a,b,inp
def calculate(root,tags):
 sect=[];point=[];zone=[];signed=[];patch=[]
 for tag in tags:
  a,b,inp=get_pair(root,tag)
  ii=zones(a);w,pos=plate(a,inp)
  if tag=='G648_WE':
   fset=[237,242,374]
  else:
   tab=pd.read_csv(tag+'_clock.csv');post=tab[tab.t_s>=(0 if tag.endswith('_E') else 30)]
   fset=sorted(set([int(post[v+'_A'].idxmax())for v in ['C31','outer','inner']]+[237 if not tag.endswith('_E') else 117]))
  for i in fset:
   aa=sigma(a,'F',i);bb=sigma(b,'F',i)
   meta=dict(case=tag,frame=i,t_s=round(float(a.t[i]),3))
   c=principal(sigma(a,'C',i))[:,2];j=int(c.argmax());jj=int(principal(sigma(b,'C',i))[:,2].argmax())
   for lab,model in [('A',a),('B',b)]:
    for stage,fi in [('PT',-2),('G',-1),('total',i)]:
     sect.append(dict(**meta,model=lab,stage=stage,element=j+1,B_peak_element=jj+1,**sec(model,fi,j)))
   for reg,ix in ii.items():
    u=aa[ix];v=bb[ix];wt=w[ix]
    A,ma,qa=vol_stats(u,wt);B,mb,qb=vol_stats(v,wt);dv=vm(v)-vm(u)
    zone.append(dict(**meta,region=reg,volume_m3=wt.sum(),max_A=A,max_B=B,d_max=B-A,mean_A=ma,mean_B=mb,d_mean=mb-ma,q99_A=qa,q99_B=qb,d_q99=qb-qa,increasing_pct=100*np.sum(wt[dv>.0001])/wt.sum()))
    j=int(ix[vm(u).argmax()]);l=int(ix[vm(v).argmax()])
    x=aa[j];y=bb[j]
    G=(b.g['F'][j]-a.g['F'][j])*1.e-6;D=(b.delta['F'][i][j].astype(float)-a.delta['F'][i][j])*1.e-6
    pg=M_contribution(x,y,G);pdyn=M_contribution(x,y,D)
    assert abs(vm(y)-vm(x)-pg-pdyn)<1.e-8
    assert np.max(abs(y-x-G-D))<1.e-8
    change_G_only=vm(b.g['F'][j]*1.e-6)-vm(a.g['F'][j]*1.e-6)
    detail=dict(**meta,region=reg,element=j//8+1,ip=j%8+1,element_B=l//8+1,ip_B=l%8+1)
    point.append(dict(**detail,r_m=np.hypot(pos[j,0],pos[j,2]),y_m=pos[j,1],angle_deg=np.degrees(np.arctan2(pos[j,2],pos[j,0]))%360,Mises_A=vm(x),Mises_B_at_A=vm(y),Mises_B_max=B,d_fixed=vm(y)-vm(x),G_projection=pg,dynamic_projection=pdyn,peak_switch=B-vm(y),d_peak=B-A,d_Gravity_only=change_G_only))
    for name,tensor in [('totalA',x),('totalB_at_A',y),('deltaG',G),('deltaD',D)]:
     signed.append(dict(**detail,source=name,**dict(zip(['S11','S22','S33','S12','S13','S23'],tensor))))
    # 100 mm bins are not substituted for point stresses. Report several identical physical neighborhoods.
    for radius in [.05,.10,.20]:
     rr=np.linalg.norm(pos[ix][:,[0,2]]-pos[j,[0,2]],axis=1)
     sel=rr<=radius
     patch.append(dict(**detail,radius_m=radius,n=int(sel.sum()),volume_m3=wt[sel].sum(),
      mean_A=np.average(vm(u)[sel],weights=wt[sel]),mean_change=np.average(dv[sel],weights=wt[sel]),fraction_up=np.average(dv[sel]>.0001,weights=wt[sel])))
 for name,items in [('section_terms',sect),('mises_terms',point),('volume_terms',zone),('tensor_terms',signed),('neighbors',patch)]:csvout(name,items)
if __name__=='__main__':calculate(P(sys.argv[1]).resolve(),sys.argv[2:])
