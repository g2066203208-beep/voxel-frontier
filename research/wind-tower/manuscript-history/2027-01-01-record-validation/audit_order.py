from response import *
def audit(code):
 d,geom,ns,S=fields(code);hdr=js(d/'receipt.json')
 if code!='A90':assert js(code+'_run.json')['passed']
 zero=geom['Gravity'].astype(float)
 def judge(label,x,y,unit):
  err=np.asarray(x,dtype=float)-y
  assert x.shape==y.shape and np.isfinite(err).all()
  vals=dict(code=code,step=step,quantity=label,unit=unit,n=x.size,absmax=float(abs(err).max()),refmax=float(abs(y).max()),relLinf=float(abs(err).max()/max(abs(y).max(),1.e-30)),relL2=float(np.sqrt(np.sum(err*err)/max(np.sum(np.asarray(y,dtype=float)**2),1e-30))))
  res.append(vals);print(step,label,'L2 %.4g'%vals['relL2'],'max err %.6g'%vals['absmax'],unit,flush=True)
 res=[];checks=[]
 for step,details in hdr['steps'].items():
  qa=dict(np.load(d/(step+'_qa.npz'),allow_pickle=False))
  u=history(d,step,'GU');g=history(d,step,'GA')
  assert u.shape==g.shape==(90,details['increments']+1)
  judge('RNA U',geom['U'][:,0,[0,2]].T@u,qa['RNA'][:2],'m')
  judge('RNA A relative',geom['U'][:,0,[0,2]].T@g,qa['RNA'][2:],'m/s2')
  if step in ['PX','PZ']:continue
  if step=='ED07':
   tags=qa['tags'];pts=qa['at']
   u_recon=u.astype(float)
   assert len(tags)==76 and 12599 in qa['fieldticks']
   amp=S[:,tags,:].astype(float).reshape(90,-1)
   def mon(q):return (q[:,pts].T@amp).reshape(-1,len(tags),6).transpose(1,0,2)
   hist=qa['history']

   test=mon(u_recon)
   judge('monitor S via GU',test*1.e-6,hist*1.e-6,'MPa')
   vals=zero[tags,None,:];af=vm(vals+test);bf=vm(vals+hist)
   judge('monitor total Mises',af*1.e-6,bf*1.e-6,'MPa')
   for key in ('F','C31','S01'):
    sub=(tags>=ns[key]['start'])&(tags<ns[key]['stop'])
    nonlin=first if key=='C31'else vm
    v1=nonlin(vals[sub]+test[sub])*1.e-6;v2=nonlin(vals[sub]+hist[sub])*1.e-6
    checks.append(dict(code=code,step=step,group=key,quantity='S1'if key=='C31'else'VM',ip=int(sum(sub)),frames=len(pts),max_native=float(v2.max()),max_rebuilt=float(v1.max()),max_abs_error=float(abs(v1-v2).max()),t_native=float(pts[v2.max(axis=0).argmax()]*.005),t_rebuilt=float(pts[v1.max(axis=0).argmax()]*.005)))
  else:raise ValueError(step)
  idx=qa['fieldticks'];A=np.load(d/(step+'_field.npy'),mmap_mode='r')
  # Stream along spatial blocks, not time, to keep peak memory bounded.
  errmax=0.;norm=0.;ref=0.;peak=0.;absq=0.;npts=0
  for start in range(0,len(zero),4096):
   a=slice(start,start+4096)
   b=S[:,a,:].astype(float).reshape(90,-1)
   mat=(u_recon[:,idx].T@b).reshape(len(idx),-1,6)
   orig=A[:,a].astype(float)
   diff=mat-orig
   assert np.isfinite(diff).all()
   errmax=max(errmax,float(abs(diff).max()));peak=max(peak,float(abs(orig).max()))
   norm+=float(np.sum(diff*diff));ref+=float(np.sum(orig*orig));npts+=int(orig.size)
   e=vm(mat+zero[a]);q=vm(orig+zero[a])
   absq=max(absq,float(abs(e-q).max()))
  res.append(dict(code=code,step=step,quantity='S all saved fields via GU' if step in ['ER02','W25D07'] else 'S all saved fields via GU',unit='MPa',n=npts,absmax=1.e-6*errmax,refmax=1.e-6*peak,relLinf=errmax/peak,relL2=float(np.sqrt(norm/ref))))
  print(step,'full field L2',np.sqrt(norm/ref),'peak Mises error',absq*1.e-6,flush=True)
  hdr['steps'][step]['max_Mises_error_MPa']=absq*1.e-6
 csvout(code+'_qa.csv',res);csvout(code+'_monitors.csv',checks)
 ok=max(r['relL2']for r in res)<1.e-3
 dump(code+'_quality.json',dict(steps=hdr['steps'],max_relative_error_L2=max(r['relL2']for r in res),ok=ok))
 assert ok

if __name__=='__main__':
 for c in sys.argv[1:]:audit(c)
