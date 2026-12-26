"""Independent validation against 7 solved histories. No response fitting."""
from paired_inputs import *
import scipy.fft as fft
def outputs(hx,hz,g,indices,unit):
 # kernel sample j+1 responds to input sample j=1; sample 0 of all records is zero.
 n=len(g); assert not np.any(g[0]) and len(hx.shape)==len(hz.shape)==2 and hx.shape[1]>=n
 nf=fft.next_fast_len(n*2)
 x,z=fft.rfft(g.T,nf)
 hx=fft.rfft(np.asarray(hx[:,1:n+1],float),nf)
 hz=fft.rfft(np.asarray(hz[:,1:n+1],float),nf)
 a=fft.irfft(hx*x+hz*z,nf)[:,indices]
 b=fft.irfft(-hx*z+hz*x,nf)[:,indices]
 return a/unit,b/unit
def residual(y,ref):
 assert ref.shape==y.shape and np.isfinite(y).all() and np.isfinite(ref).all()
 return float(np.max(abs(y-ref))),float(np.max(abs(y-ref))/np.max(abs(ref))),float(np.sqrt(np.sum((y-ref)**2)/np.sum(ref**2)))
def rna_calc():
 out=[];hx,hz=[np.load('rna_'+k+'.npy') for k in 'XZ']
 for d in E:
  r=d.name[10:13]
  g=pd.read_csv(d/'base_motion.csv').to_numpy()[:,1:]
  q=read(d)
  a,b=outputs(hx,hz,g,slice(len(g)),1)
  a[2:]+=g.T;b[2:]+=np.stack([-g[:,1],g[:,0]])
  for what,sl in [('U_m',slice(2)),('A_abs_mps2',slice(2,4))]:
   mx,ratio,l2=residual(a[sl],q[sl])
   out.append(dict(eq=r,metric=what,points=len(g),abs_max_error=mx,Linf_normalized=ratio,L2_relative=l2))
  np.savez('check_'+r+'.npz',calc0=a,original=q,calc90=b)
 save(out,'check_rna.csv')
 print('RNA',pd.DataFrame(out).groupby('metric').max().to_string(),flush=True)
 assert max(max(t['Linf_normalized'],t['L2_relative']) for t in out)<1e-3
def subread():
 l=js(P('pulse_history.json'))['ids']
 assert len(l)==len(set(map(tuple,l)))==119
 h0,h1=[np.load('stress_'+k+'.npy',mmap_mode='r') for k in 'XZ']
 out=[];layout=[];base0=None
 for d in E:
  r=d.name[10:13]
  g=pd.read_csv(d/'base_motion.csv').to_numpy()[:,1:];n=len(g)
  ex=np.load(d/'verified/extra.npz')
  raw=ex['history_raw_Pa']/1.e6
  assert list(ex['components'])==['S11','S22','S33','S12','S13','S23']
  ts=ex['stress_time_s'];idx=np.rint(ts/dt).astype(int)
  assert np.max(abs(ts-idx*dt))<2e-5
  sel=[l.index(['FLANGE_SOLID',*map(int,re.search(r'FLANGE_SOLID-1\.(\d+).*?Point (\d+)',str(name)).groups())]) for name in ex['history_region']]
  assert len(set(sel))==48
  j=np.load(d/'joint_v1/joint.npz')
  ci=np.rint(j['time_s']/dt).astype(int)
  select=np.concatenate([idx,ci])
  a=np.empty((len(l),len(select),6));b=np.empty_like(a)
  for i in range(0,len(l),7):
   sl=slice(i,i+7)
   x,z=outputs(h0[sl].reshape(-1,48001),h1[sl].reshape(-1,48001),g,select,1)
   a[sl]=x.reshape(-1,6,len(select)).transpose(0,2,1)
   b[sl]=z.reshape(-1,6,len(select)).transpose(0,2,1)
  def check(label,pred,ref):
   mx,rat,l2=residual(pred,ref)
   out.append(dict(eq=r,region=label,scalar_entries=ref.size,max_abs_error_MPa=mx,Linf_normalized=rat,L2_relative=l2))
  check('48IP_history',a[sel,:len(idx)],raw)
  base=np.empty((len(l),6))
  for part in ['FLANGE_SOLID','CSEG_31','SSEG_01']:
   subset=[i for i,key in enumerate(l) if key[0]==part];els=list(j[part+'_element'])
   ii=np.array([els.index(l[i][1]) for i in subset]);jj=np.array([l[i][2]-1 for i in subset])
   base[subset]=j[part+'_gravity_S_MPa'][ii,jj]
   ref=j[part+'_delta_S_MPa'][:,ii,jj].transpose(1,0,2)
   check(part+'_critical_frames',a[subset,len(idx):],ref)
   if base0 is None:
    xyz=j[part+'_ip_xyz_m'][ii,jj]
    for k,(x,y,z) in zip(subset,xyz):
     layout.append(dict(index=k,region=part,element=l[k][1],ip=l[k][2],r_m=np.hypot(x,z),y_m=y,theta_deg=np.degrees(np.arctan2(z,x))%360,wind_shared=k in sel))
  if base0 is None:base0=base;save(sorted(layout,key=lambda t:t['index']),'monitors.csv')
  else:assert np.max(abs(base0-base))<1e-4
  np.savez('stress_'+r+'.npz',base=base,zero=a[:,:len(idx)],ninety=b[:,:len(idx)],plate=sel,ts=ts)
  print(r,'max err ratio',max(q['Linf_normalized'] for q in out),flush=True)
 save(out,'check_stress.csv')
 assert max(max(t['Linf_normalized'],t['L2_relative']) for t in out)<1e-3
if __name__=='__main__':
 assert __debug__
 rna_calc();subread()
 print('VALIDATED')