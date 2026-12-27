"""Evaluate global cross-section and local through-plate demands before choosing design variables.
All increments are signed Abaqus S components, global X,Y,Z, +Y up. The nominal section is an
analytical comparison, not a substitute for local FE stresses. SI inputs, MPa-MN-m in tables.
"""
from pathlib import Path as P
import numpy as np,pandas as pd,math,io,json,hashlib,re,csv
D=P('load_path');D.mkdir(exist_ok=True)
def sha(path):
 h=hashlib.sha256()
 with P(path).open('rb') as of:
  for x in iter(lambda:of.read(2**20),b''):h.update(x)
 return h.hexdigest()
def save(name,rows):
 df=pd.DataFrame(rows);assert len(df)>0 and np.all(np.isfinite(df.select_dtypes('number').values)),name
 df.to_csv(D/(name+'.csv'),encoding='utf8',index=False,float_format='%.12g')
def vm(S):
 a,b,c,d,e,f=S.swapaxes(0,-1) if S.ndim==2 else np.moveaxis(S,-1,0)
 return np.sqrt(.5*((a-b)**2+(b-c)**2+(a-c)**2)+3*(d*d+e*e+f*f))
def A(D,t):return np.pi*t*(D-t)
def I(D,t):return np.pi*(D**4-(D-2*t)**4)/64
def W(D,t):return I(D,t)*2/D
op=P('../operating_20261226');hi=P('../stage1_synthesis_20261226');p48=hi/'C48'
fp=[op/'whole_frames.npz',op/'run.inp',hi/'run.inp',p48/'initial.npz',p48/'FLANGE_SOLID_dS.npy',P('joint_cuts.csv'),P('joint_states.csv'),P('projection_window.csv')]
assert sha(fp[0])=='dbe0863497d19e8d2c703baf09321c555a7da4a4bc948ed094372af1dc20fc3b'
x=np.load(fp[0])
df=pd.read_csv('joint_cuts.csv')
def annulus(part,ht):
 v=x[part+'_xyz_m'].astype(float);rr=np.hypot(v[:,0],v[:,2])
 y=np.unique(v[:,1]);assert y[0]-.00001<=ht<=y[-1]+.00001
 R=np.interp(ht,y,[max(rr[v[:,1]==yy]) for yy in y]);ri=np.interp(ht,y,[min(rr[v[:,1]==yy]) for yy in y])
 return 2*R,R-ri
geoms=[];terms=[]
for key,part,mod,face in [('CUT123','CSEG_31',36500.,112.),('CUT127','SSEG_01',206000.,112.1)]:
 sub=df[df['cut']==key].copy();assert len(sub)==12
 hh=sub.height_m.unique().item()
 for lab,hh0 in [(key,hh),('edge',face)]:
  diam,t=annulus(part,hh0);inner=diam-2*t
  for value,fn,analytic in [('area',A,inner/(diam-t)),('I',I,8*t*inner**3/(diam**4-inner**4)),('W',W,8*t*inner**3/(diam**4-inner**4))]:
   estimate=(fn(diam,t*1.00001)-fn(diam,t*.99999))/(2.e-5*fn(diam,t))
   assert abs(estimate-analytic)<1.e-8
  geoms.append(dict(part=part,section=lab,height_m=hh0,outer_D_m=diam,inner_d_m=inner,t_mm=t*1000,area_m2=A(diam,t),I_m4=I(diam,t),W_m3=W(diam,t),E_GPa=mod/1e3,EI_GNm2=mod*I(diam,t)/1000,dlogA_dlogt_fixedD=inner/(diam-t),dlogI_dlogt_fixedD=analytic,dlogW_dlogt_fixedD=analytic,dlogW_dlogt_fixed_mean=1+2*t**2/((diam-t)**2+t*t)-t/diam,check_center=estimate))
 diam,t=annulus(part,hh)
 for _,r in sub.iterrows():
  # Use only the load in the solid, not the independent tendons.
  dm=r.dM_solid_MNm;dn=r.avg_MPa*r.area_m2
  axial=dn/A(diam,t);bend=dm/W(diam,t)
  pred=abs(axial)+bend
  fe=max(abs(r.peak_axial_MPa),abs(r.min_axial_MPa))
  terms.append(dict(section=key,part=part,time_s=r.global_s,load=r.load,m_all_MNm=r.dM_MNm,m_solid_MNm=dm,m_PT_MNm=r.dM_PT_MNm,n_solid_MN=dn,N_A_MPa=axial,M_W_MPa=bend,increment_tens_MPa=axial+bend,increment_comp_MPa=axial-bend,increment_abs_MPa=pred,FE_axial_increment_maxabs_elemmean_MPa=fe,FE_over_nominal=fe/pred,fit_residual_pct=r.resid_pct,elastic_curvature_equiv_per_m=dm/(mod*I(diam,t)),dlog_abs_dlogt_fixed_N_M_D=-(abs(axial)*(diam-2*t)/(diam-t)+bend*8*t*(diam-2*t)**3/(diam**4-(diam-2*t)**4))/pred))
save('section_geometry',geoms);save('section_nominals',terms)
print(pd.DataFrame(geoms)[['section','part','t_mm','W_m3','EI_GNm2','dlogW_dlogt_fixedD']].to_string(index=False))
print(pd.DataFrame(terms).query("load=='WE' and time_s==59.25")[['part','m_solid_MNm','N_A_MPa','M_W_MPa','FE_axial_increment_maxabs_elemmean_MPa','FE_over_nominal']].to_string(index=False))

# 2,304 in-plane solids per layer, eight 3D integration points, four in-plane lines per cell.
# Rebuild each vertical column from its physical projected coordinates. A100 is an extrusion.
corn=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
gp=corn[[0,1,3,2,4,5,7,6]]/np.sqrt(3.)
N=np.prod(1+gp[:,None,:]*corn[None,:,:],axis=2)/8
J=np.stack([corn[None,:,k]*np.prod(np.delete(1+gp[:,None,:]*corn[None,:,:],k,axis=2),axis=2)/8 for k in range(3)],axis=2)
def through(path,initial):
 raw=P(path).read_bytes()
 fragment=raw.split(b'*Part, name=FLANGE_SOLID\n*Node\n')[1].split(b'*End Part')[0]
 nodes=np.loadtxt(io.BytesIO(fragment.split(b'*Element, type=')[0]),delimiter=',')
 connect=np.loadtxt(io.BytesIO(fragment.split(b'*Element, type=C3D8I\n')[1].split(b'*')[0]),delimiter=',',dtype='int64')
 assert np.array_equal(nodes[:,0],np.arange(1,len(nodes)+1))
 assert np.array_equal(connect[:,0],np.arange(1,len(connect)+1))
 rc=nodes[connect[:,1:]-1,1:]
 assert np.max(abs(nodes[:,1:]+[0,112,0]-initial[0]))<1.e-5
 assert np.array_equal(initial[1],connect[:,1:])
 assert np.max(abs(rc[:,:4,::2]-rc[:,4:,::2]))<1.e-8
 xyz=np.einsum('ia,eac->eic',N,rc)
 w=np.linalg.det(np.einsum('iak,eac->eikc',J,rc))
 assert w.min()>0 and abs(w.sum()-1.127175707)<1.e-7
 flats=xyz.reshape(-1,3)
 # Each in-plane quadrature point has 2 Gauss points per layer.
 cols,inv=np.unique(np.round(flats[:,::2],7),axis=0,return_inverse=True);inv=inv.ravel()
 ncol=len(cols);nz=len(flats)//ncol
 assert ncol==9216 and np.all(np.bincount(inv)==nz),(ncol,nz)
 ix=np.lexsort((flats[:,1],inv)).reshape(ncol,nz)
 y=flats[ix,1]-.05;weights=w.ravel()[ix];wy=weights/weights.sum(1)[:,None]
 assert np.max(abs((wy*y).sum(1)))<1.e-8
 assert np.max(abs((wy*y*y).sum(1)-.1**2/12))<1.e-8
 r=np.linalg.norm(cols,axis=1);c=cols[:,0]/r;s=cols[:,1]/r
 return ix,y,wy,r,c,s,weights.sum(1)
def pack_profile(S,K):
 ix,y,wy,r,c,s,ar=K
 F=S.reshape(-1,6)[ix]
 mean=np.einsum('ij,ijk->ik',wy,F)
 m=np.einsum('ij,ijk->ik',wy*y*.1,F)
 bend=6*m/.1**2
 def local(mat):
  a,_,b,_,e,_=mat.T
  return np.c_[a*c*c+b*s*s+2*c*s*e,a*s*s+b*c*c-2*c*s*e,(b-a)*c*s+(c*c-s*s)*e]
 stress=vm(F);mrt=local(m);sm=local(mean);sb=local(bend)
 return mean,m,bend,stress,mrt,sm,sb
summ=[];coords=[];component=[]
def stats(scheme,stage,K,sig,targets=None):
 ix,y,wy,r,c,s,ar=K;mean,m,bend,stress,MR,SM,SB=pack_profile(sig,K)
 def at(col,label,zone):
  rr=MR[col];a=SM[col];v=SB[col];j=int(stress[col].argmax());pos=ix[col,j]
  return dict(scheme=scheme,state=stage,zone=zone,selection=label,column=col,r_m=r[col],azimuth_deg=np.degrees(np.arctan2(s[col],c[col]))%360,ip_hot_el=pos//8+1,ip_hot=pos%8+1,y_local_mm=1000*(y[col,j]+.05),VM_ip_MPa=stress[col,j],VM_membrane_MPa=vm(mean[col]),VM_bending_at_surface_MPa=vm(bend[col]),m_rr_kNm_per_m=1000*rr[0],m_tt_kNm_per_m=1000*rr[1],m_rt_kNm_per_m=1000*rr[2],mem_rr_MPa=a[0],mem_tt_MPa=a[1],bend_rr_surface_MPa=v[0],bend_tt_surface_MPa=v[1],bend_rt_surface_MPa=v[2])
 for zn,mask in [('inner',r<2.35),('outer',r>=2.35)]:
  k=lambda z:int(np.argmax(np.where(mask,z,-np.inf)))
  zcur=stress.max(1)
  peak=k(zcur);pm=k(vm(mean));pb=k(vm(bend));pr=k(abs(MR[:,0]));pt=k(abs(MR[:,1]))
  # These are spatial envelopes, never a co-located superposition.
  summ.append(dict(scheme=scheme,state=stage,zone=zn,ip_max_MPa=zcur[peak],membrane_VM_max_MPa=vm(mean)[pm],bend_VM_max_MPa=vm(bend)[pb],mrr_absmax_kNm_m=1000*abs(MR[pr,0]),mtt_absmax_kNm_m=1000*abs(MR[pt,1]),peak_r_m=r[peak],max_mrr_r_m=r[pr],max_mtt_r_m=r[pt],max_bend_r_m=r[pb]))
  for label,col in [('ip_peak',peak),('vm_bend_peak',pb),('abs_mrr_peak',pr),('abs_mtt_peak',pt)]:
   coords.append(at(col,label,zn))
  if targets is not None:
   col=targets[zn];component.append(at(col,'same_column_WE_59.25s_ip_peak',zn))
def array(k):return x['FLANGE_SOLID_'+k+'_S_Pa'].astype(float)/1e6
def peak_cols(K,st):
 ix,y,wy,r,c,s,ar=K
 vv=vm(st).ravel()[ix].max(1)
 return {zn:int(np.where(mask,vv,-np.inf).argmax()) for zn,mask in [('inner',r<2.35),('outer',r>=2.35)]}
G=array('G')
k3=through(op/'run.inp',(x['FLANGE_SOLID_xyz_m'],x['FLANGE_SOLID_connectivity']))
targ=peak_cols(k3,G+array('WE_237'))
stats('L3S24','G',k3,G,targ)
for nt in [237,240,242,374]:
 vw=array('W_'+str(nt));ve=array('E_'+str(nt));vwe=array('WE_'+str(nt))
 for lab,ten in [('W',vw),('E',ve),('WE',vwe)]:
  stats('L3S24',lab+'_'+str(nt),k3,G+ten,targ)
h=np.load(fp[3]);ds=np.load(fp[4],mmap_mode='r')
k6=through(fp[2],(h['plate_xyz'],h['plate_conn']))
assert np.max(abs(k3[3]-k6[3]))<1e-6
g6=h['Gravity_FLANGE_SOLID'].astype(float)/1e6
st6=g6+ds[237].astype(float)/1e6
c6=peak_cols(k6,st6)
for st,ten in [('PT',h['PT_BALANCE_FLANGE_SOLID'].astype(float)/1.e6),('G',g6)]+[('WE_'+str(t0),g6+ds[t0].astype(float)/1e6) for t0 in [237,240,242,374]]:
 stats('L6S48',st,k6,ten,c6)
save('plate_envelopes',summ);save('plate_locations',coords);save('plate_fixed_columns',component)
print(pd.DataFrame(summ).query("state in ['PT','G','WE_237']").loc[:,['scheme','state','zone','ip_max_MPa','membrane_VM_max_MPa','bend_VM_max_MPa','mrr_absmax_kNm_m','mtt_absmax_kNm_m','max_mrr_r_m']].to_string(index=False))
matches=pd.DataFrame(summ).query("state=='WE_237'")[['ip_max_MPa','membrane_VM_max_MPa','bend_VM_max_MPa']].values
expect=np.array([[354.020,168.238,414.111],[154.520,97.664,87.102],[359.913,168.880,416.165],[152.922,91.905,85.860]])
assert np.max(abs(matches-expect))<.001,(matches,expect)
(D/'sources.json').write_text(json.dumps({j.as_posix():sha(j) for j in fp},indent=2),'utf8')
