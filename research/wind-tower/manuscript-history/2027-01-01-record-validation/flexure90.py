"""Tower head translation vs curvature at the last concrete segment.
Pure postprocessing of a common 90-mode expansion, no fitting to responses.
Modal values from the gross-section comparison do not change FE stiffness.
"""
from batch90 import Inputs,definition,keys,np,P,readcsv,csvout,dump,js,sys
norm=np.linalg.norm
def arm(pts):
 return np.stack([-pts[...,2],pts[...,0]],axis=-1)
def cosine(x,y):
 return np.dot(x.ravel(),y.ravel())/(norm(x)*norm(y))
def gross(el):
 # Exact area and second moments about (0,0) of the actual polygonal mid-cut.
 B=0.5*(el[:,[0,3,7,4]]+el[:,[1,2,6,5]])
 h=B[...,1].mean(1);assert np.max(np.ptp(B[...,1],axis=1))<1.e-5
 x,z=arm(B).transpose(2,0,1)
 v=np.roll(x,-1,1);w=np.roll(z,-1,1)
 d=x*w-v*z;d*=np.sign(d.sum(1))[:,None]
 A=d.sum(1)/2
 a=(d*(x*x+x*v+v*v)).sum(1)/12
 b=(d*(z*z+z*w+w*w)).sum(1)/12
 c=(d*(2*x*z+x*w+v*z+2*v*w)).sum(1)/24
 L=np.stack((a,c,c,b),axis=1).reshape(-1,2,2)
 assert np.min(A)>0
 return h,A,L
def getop(code):
 g=np.load(code+'_extract/geom.npz');m=np.load(code+'_operators.npz')
 src=(P(code)/'run.inp').read_bytes().replace(b'\r\n',b'\n')
 subs=src.split(b'*Part, name=CSEG_31\n')[1].split(b'*End Part',1)[0]
 assert b'*Solid Section, elset=SET_ALL, material=C65\n' in subs
 E=float(src.split(b'*Material, name=C65\n')[1].split(b'*Elastic\n')[1].split(b',')[0])*1e-6
 assert abs(E-36500)<1.e-6 and b'*Element, type=C3D8R\n' in subs
 assert list(g['ring_tags'][[60,61,64,65]])==['R46_31_L','R46_31_U','R46_33_L','R46_33_U']
 h0,h1=g['ring_h'][[60,61]];l=h1-h0
 assert abs(l-2.8)<1e-5
 r=g['R'].astype(float);rot=r[:,61]-r[:,60]
 U=m['U'][:,-1];MF=m['M'][:,146,1:]
 # Tendons cross the concrete. Subtract their separate forces before applying E_c I_c.
 tr=g['P_x'][g['P_e']][:,0]
 Mp=m['pt'].T@(.00112*arm(tr))
 M=m['M'][:,120:124,1:]-Mp[:,None,:]
 el=g['C31_x'][g['C31_e']].astype(float);y,A,L=gross(el)
 lines=readcsv(code+'_sections.csv');shape=[];angle=np.zeros_like(rot)
 for j in range(4):
  sec=lines[120+j];ok=abs(y-float(sec['y_m']))<1.e-4;assert ok.sum()==96
  assert abs(A[ok].sum()-float(sec['area_m2']))<1.e-6
  M2=L[ok].sum(0);assert abs(M2[0,1])<1e-5 and abs(M2[0,0]-M2[1,1])<1e-4
  dy=np.ptp(el[ok,:,1],axis=1).mean()
  assert abs(dy-l/4)<1.e-5
  angle+=M[:,j]@np.linalg.inv(E*M2)*dy
  shape.append(dict(section=sec['section'],height_m=float(sec['y_m']),dy_m=dy,A_m2=A[ok].sum(),Ixx_m4=M2[0,0],Izz_m4=M2[1,1],Ixz_m4=M2[0,1],E_MPa=E))
 csvout(code+'_bend_sections.csv',shape)
 freq=g['EIGFREQ'];a=[]
 for i in range(90):
  z=norm(U[i])
  a.append(dict(mode=i+1,freq_Hz=freq[i],U_m=z,turn_C_rad=norm(rot[i]),turn_beam_rad=norm(angle[i]),
     turn_per_unit_U_m_inv=norm(rot[i])/z,MF_MNm=norm(MF[i]),MF_over_U_MN=norm(MF[i])/z,
     turn_MF_direction=cosine(rot[i],MF[i]),turn_beam_direction=cosine(rot[i],angle[i]),angle_ratio=norm(angle[i])/norm(rot[i])))
 csvout(code+'_bend_modes.csv',a)
 return U,MF,rot,angle,M.mean(axis=1),Mp
def tab(code,groups):
 U,M,C,H,MC,Pmom=getop(code)
 pool=Inputs([code],False)
 for gp in groups:
  out=[];modes=[];witness=[]
  vec={(r['key'],r['metric']):r for r in readcsv(code+'_'+gp+'_vector_split.csv')}
  for key in keys(gp):
   d=definition(key)
   if d['category']not in ('E','W','WE')or(d['category']=='E'and d['deg']!=8):continue
   # The 6 and 7 degree pure earthquakes are amplitude multiples and
   # cannot provide new modal fractions in this perturbation model.
   X,_=pool.get(d);Q=X[code][0]
   A=np.vstack([U.T,M.T,C.T,H.T,MC.T,Pmom.T])@Q
   u,m,c,h,mc,pt=np.split(A,6,axis=0)
   k=int(norm(m,axis=0).argmax());j=int(norm(u,axis=0).argmax());i=int(norm(c,axis=0).argmax())
   for the,idx,field in [('MF',k,m),('topU',j,u)]:
    ref=vec[key,the]
    assert abs(norm(field[:,idx])-float(ref['value']))<1e-7
    assert abs(idx*.005+d['start_s']-float(ref['t_s']))<1e-6
   def dt(t):return .005*t+d['start_s']
   v=dict(key=key,category=d['category'],deg=d['deg'],event=d['event'],record=d['record'],wind=d['wind'],onset=d['shift_s'])
   out.append(dict(**v,t_U_s=dt(j),t_M_s=dt(k),t_turn_s=dt(i),turn_peak_urad=norm(c[:,i])*1e6,turn_at_M_urad=norm(c[:,k])*1e6,turn_at_U_urad=norm(c[:,j])*1e6,
    turn_M_ratio=norm(c[:,k])/norm(c[:,i]),turn_U_ratio=norm(c[:,j])/norm(c[:,i]),U_at_M_ratio=norm(u[:,k])/norm(u[:,j]),M_at_U_ratio=norm(m[:,j])/norm(m[:,k]),
    beam_relative_L2=norm(h-c)/norm(c),beam_direction=cosine(h,c),beam_at_M_ratio=norm(h[:,k])/norm(c[:,k]),beam_at_M_cos=cosine(h[:,k],c[:,k]),
    C31_MF_cos=cosine(c,m),C31_MF_at_M_cos=cosine(c[:,k],m[:,k]),MP_at_M_MNm=norm(pt[:,k]),Cwall_at_M_MNm=norm(mc[:,k]),M_at_M_MNm=norm(m[:,k]),
    pair_at_U=float(vec[key,'topU']['fraction_bending']),pair_at_M=float(vec[key,'MF']['fraction_bending']),
    pair_path_U=float(vec[key,'topU']['projection_bending']),pair_path_M=float(vec[key,'MF']['projection_bending'])))
   for tick,name in [(k,'MF'),(j,'topU')]:
    direction=m[:,tick]/norm(m[:,tick]);u0=u[:,tick]/norm(u[:,tick]);c0=c[:,tick]/norm(c[:,tick])
    q=Q[:,tick];cm=1e6*(C@c0)*q;mt=(M@direction)*q;ut=(U@u0)*q
    assert abs(cm.sum()*1e-6-norm(c[:,tick]))<1e-10 and abs(mt.sum()-norm(m[:,tick]))<1e-7 and abs(ut.sum()-norm(u[:,tick]))<1e-7
    if key in ['E_8R02','E_8R06','E_8D07','E_8R03','W25_30_7D07','W50','W25','W11']:
     for pos in range(90):witness.append(dict(key=key,at=name,second=dt(tick),mode=pos+1,U_m=ut[pos],M_MNm=mt[pos],turn_urad=cm[pos]))
    modes.append(dict(key=key,at=name,second=dt(tick),U_m=ut.sum(),U_pair_m=sum(ut[:2]),U_rest_m=sum(ut[2:]),M_MNm=mt.sum(),M_pair_MNm=sum(mt[:2]),M_rest_MNm=sum(mt[2:]),
      turn_urad=cm.sum(),turn_pair_urad=sum(cm[:2]),turn_rest_urad=sum(cm[2:]),largest_mode_absM=1+np.argmax(abs(mt)),largest_signed_M_MNm=mt[np.argmax(abs(mt))]))
  for f,L in [('flexure',out),('paired_modes',modes),('single_modes',witness)]:csvout(code+'_'+gp+'_'+f+'.csv',L)
  print(code,gp,len(out),'shape L2 min median max',np.percentile([x['beam_relative_L2']for x in out],[0,50,100]),flush=True)
if __name__=='__main__':tab(sys.argv[1],sys.argv[2:])
