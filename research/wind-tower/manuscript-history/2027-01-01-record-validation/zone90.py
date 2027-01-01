"""Common volume, axial tension positive. One 7.5 degree parent sector at a time.
Extract both half-wall fields in the top 0.70 m. Compare the full time maximum
of OUTER axial stress and the matched time/sector chosen from the reference.
All stresses MPa. Positive Y upward. No reanalysis or extrapolation to a face.
"""
from mesh90 import *
from sections90 import fun
def model(c):
 d,g,ns,S=fields(c);_,x,ix,det=mesh_modal(c)
 nip=ns['C31']['nip'];n=len(ix);ni=n*nip
 xyz=x[ix];sl=sliceidx(ns,'C31')
 D=S[:,sl,1].T.astype(float)*1e-6
 P0=g['PT_BALANCE'][sl,1].astype(float)*1e-6
 B=g['Gravity'][sl,1].astype(float)*1e-6
 stress=np.c_[P0,B-P0,D];assert stress.shape==(ni,92)
 if nip==1:
  w,pos=midpoints(xyz);volume=det.sum(1)
 else:
  J=np.einsum('qaj,eak->eqjk',der,xyz)
  assert J[:,:,0,1].min()>0 and abs(J[:,:,1:,1]).max()<1.e-9
  w=(det/J[:,:,0,1]).ravel();pos=(fun@xyz).reshape(ni,3);volume=det.ravel()
 assert w.min()>0 and volume.min()>0
 assert np.ptp(xyz[:,:,1],axis=1).min()>.34
 fit=np.empty_like(stress);check=0.;area_err=0.
 y=np.round(pos[:,1],6)
 assert len(np.unique(y))==n//(48*(2 if n==384 else 4))*(1 if nip==1 else 2)
 for h in np.unique(y):
  j=np.flatnonzero(y==h)
  r=np.column_stack([np.ones(len(j)),-pos[j,2],pos[j,0]])
  W=r.T*w[j]
  M=W@r
  f=W@stress[j]
  fit[j]=r@np.linalg.solve(M,f)
  check=max(check,abs(W@(stress[j]-fit[j])).max())
  area_err=max(area_err,abs(M[1,1]-M[2,2]))
 assert check<1.e-7 and area_err<1.e-5
 # Identify physical outer half of each original top parent. Sorted labels
 # may depend on radius in roundoff, so always pair by the parent label and angle.
 rcode='A90' if c in ('RA9','IA9')else 'B90' if c in ('RB9','IB9')else c
 ref=np.load(rcode+'_extract/geom.npz');old=ref['C31_e'];p=ref['C31_x'][old].mean(1)
 parent=np.arange(ni).reshape(384,-1)
 radii=np.hypot(p[:,0],p[:,2]);theta=np.mod(np.arctan2(p[:,2],p[:,0]),2*np.pi)
 jj=np.flatnonzero(abs(p[:,1]-111.65)<1.e-4);jj=jj[np.argsort(radii[jj])]
 def arrange(k):return k[np.argsort(theta[k])]
 go,gi=arrange(jj[48:]),arrange(jj[:48])
 assert len(go)==len(gi)==48 and abs(theta[go]-theta[gi]).max()<1.e-6
 assert np.all(pos[parent[go],1]>=111.30-1e-5)
 def project(lab,a):
  h=parent[lab]
  wt=volume[h];wt/=wt.sum(1,keepdims=True)
  return np.einsum('ip,ipm->im',wt,a[h])
 data={}
 for lab,zone in [(go,'outer'),(gi,'inner')]:
  data[zone+'_raw']=project(lab,stress)
  data[zone+'_fit']=project(lab,fit)
  data[zone+'_loc']=project(lab,stress-fit)
 # Existing independent implementation gives the same volume means.
 ca,cb=from_modal(S,g,ns,'C31')
 op,base,groups=averaged(c,nip,n,x,ix,det,ca,cb)
 order=np.argsort(groups);to=np.argsort(go)
 assert np.array_equal(groups[order],go[to]+1)
 np.testing.assert_allclose(op[order],data['outer_raw'][to,2:],atol=1.e-7,rtol=1.e-11)
 np.testing.assert_allclose(base[order],data['outer_raw'][to,:2].sum(1),atol=1.e-9,rtol=1.e-11)
 hist={r['record']:r for r in readcsv(c+'_mesh_check.csv')}
 return dict(code=c,d=d,go=go+1,gi=gi+1,theta=np.rad2deg(theta[go]),op=data,check=check,lookup=hist)
def evaluate(m,q,k,validate=True):
 a=m['op']['outer_raw']
 z=a[:,2:]@q+a[:,:2].sum(1,keepdims=True)
 h,t=np.unravel_index(z.argmax(),z.shape);peak=z[h,t]
 if validate:
  s=m['lookup'][k]
  assert abs(peak-float(s['C22avg']))<3e-6 and abs(t*.005-float(s['C22_s']))<2.e-6 and m['go'][h]==int(s['C22_parent'])
 return z,h,t,peak
def split(m,ix,t,Q):
 out={}
 for key,b in m['op'].items():
  v=b[ix];a=v[0];g=v[1];d=v[2:]@Q[:,t];tot=a+g+d
  for k,x in [('PT',a),('G',g),('dyn',d),('total',tot)]:out[key+'_'+k]=x
 return out
def compare(a,b,name):
 A=model(a);B=model(b);out=[]
 assert np.array_equal(A['go'],B['go']) and np.array_equal(A['gi'],B['gi'])
 for k in records:
  for native in ([False,True] if k=='R02' else [False]):
   data=record('8'+k)
   u,v=[history_native(m['d']) if native else conv(m['d'],data)for m in [A,B]]
   z,i,t,pa=evaluate(A,u,k,not native);zz,h,r,pb=evaluate(B,v,k,not native)
   start=split(A,i,t,u);end=split(B,i,t,v)
   ds={key:end[key]-start[key]for key in start}
   assert abs(start['outer_raw_total']-pa)<1.e-8
   s=zz[:,t].max()-zz[i,t];mt=pb-zz[:,t].max()
   assert s>=-1e-8 and mt>=-1e-8
   row=dict(pair=a+'-'+b,record=k,source='direct' if native else 'reconstructed',peak0=pa,peak1=pb,change=pb-pa,
     t0=t*.005,t1=r*.005,parent0=A['go'][i],parent1=B['go'][h],angle0=A['theta'][i],angle1=B['theta'][h],
     inside0=A['gi'][i],point=zz[i,t]-pa,space=s,time=mt,nominal0=start['outer_fit_total'],nominal1=end['outer_fit_total'],
     inside_stress0=start['inner_raw_total'],inside_stress1=end['inner_raw_total'],**ds)
   row['outside_minus_inside']=row['outer_loc_total']-row['inner_loc_total']
   row['error']=pb-pa-s-mt-ds['outer_fit_total']-sum(ds['outer_loc_'+j]for j in ('PT','G','dyn'))
   assert abs(row['error'])<5e-8
   out.append(row)
 summary={};keep=[r for r in out if r['source']=='reconstructed']
 assert len(keep)==21
 for k in ('change','point','outer_fit_total','outer_loc_total','outer_loc_PT','outer_loc_G','outer_loc_dyn','inner_loc_total','outside_minus_inside','space','time','error'):
  js=np.asarray([r[k]for r in keep]);summary[k]=dict(mean=float(js.mean()),median=float(np.median(js)),lo=float(js.min()),hi=float(js.max()),up=int(sum(js>.0001)),down=int(sum(js<-.0001)))
 pr0,pr1=[r for r in out if r['record']=='R02']
 direct={k:float(abs(pr1[k]-pr0[k]))for k in ('peak0','peak1','t0','t1','change','outer_fit_total','outer_loc_total')}
 csvout(name+'_zone.csv',out)
 dump(name+'_zone.json',dict(pair=[a,b],max_force_moment_errors=[float(A['check']),float(B['check'])],direct_time_history_check=direct,stats=summary))
 for k in ['change','outer_fit_total','outer_loc_total','outer_loc_PT','outer_loc_dyn','outer_loc_G','outside_minus_inside']:
  if k in summary:print(k,round(summary[k]['mean'],5),summary[k]['down'],summary[k]['up'])
 print('max abs direct discrepancy',max(direct.values()))
if __name__=='__main__': compare(*sys.argv[1:])
