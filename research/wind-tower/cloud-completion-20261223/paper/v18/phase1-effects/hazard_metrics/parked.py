"""Read the 22 previously extracted A100 histories. Restore same-window W and E controls
for all 630 parked cases; independently recompute 17 prior WE peaks and 4 diagnostics.
"""
import sys
sys.dont_write_bytecode=True
from common import *
ids={r['case']:r for r in rows(S/'pairs22.csv')}
ref={r['case']:r for r in rows(T/'combo_sources.csv')}
records={r['record']:int(r['samples'])for r in rows(S/'peaks7.csv')}
old=[q for j in (30,40,50)for q in rows(T/('combo_%d.csv'%j))]
pre={(row['wind'],row['eq'],int(row['deg']),int(row['onset_s'])):row for row in old}
oldm=[r['metric']for r in rows(T/'combo_controls.csv')]
assert len(old)==len(pre)==630 and len(oldm)==17 and len(set(r['common']for r in ids.values()))==1
assert set(ids)==set(ref)and len(ids)==22
gpath=b/'NEW21_I8R_R05_A100/joint_v1/joint.npz'
with np.load(src(gpath),allow_pickle=False)as h:
 gravity=h['FLANGE_SOLID_gravity_S_MPa'];xyz=h['FLANGE_SOLID_ip_xyz_m'];els=h['FLANGE_SOLID_element']
rnames=['R46_%02d_%s'%(i,k)for i in range(1,37)for k in 'LU']
cuts=['CUT123','CUT125','CUT127']
def sections(f,n,hash0):
 h=hashlib.sha256();buf=io.BytesIO()
 with f.open('rb')as fp:
  line=fp.readline();h.update(line);buf.write(line)
  # Reject all but the three relevant cuts as the stream is hashed.
  for j in range(n*144):
   t=fp.readline();h.update(t)
   if not t:break
   if t.split(b',',3)[2]in (b'CUT123',b'CUT125',b'CUT127'):buf.write(t)
  for chunk in iter(lambda:fp.read(1048576),b''):h.update(chunk)
 src(f,hash0,h.hexdigest());buf.seek(0)
 z=pd.read_csv(buf);return z[z.frame<n]
def fields(name,nr):
 root=(b if name.startswith('NEW')else W)/name/'verified'
 hashes=ref[name];n=(nr-1)//50+1;ns=(nr-1)//10+1
 def extract(f,cols):
  x=pd.read_csv(src(root/(f+'.csv'),hashes[f]),usecols=cols);return x[x.frame<n]
 def field(x,c,num):
  assert len(x)==num*n and np.array_equal(x.frame.values,np.repeat(np.arange(n),num))
  near(x.t_s.values,x.frame.values*.25,1.e-6)
  y=x[c].to_numpy(float).reshape(n,num,len(c));assert np.isfinite(y).all()
  return y
 cols=['delta_Mx_Nm','delta_Mz_Nm']
 fld=sections(root/'section_resultants.csv',n,hashes['sections'])
 rf=extract('base_reactions',['frame','t_s','support_group']+cols)
 u=extract('ring_history',['frame','t_s','ring','U1_rel_m','U3_rel_m','A1_abs','A3_abs'])
 t=extract('joint_ring_differences',['frame','t_s','pair','dtheta_X_rad','dtheta_Z_rad'])
 assert (u.ring.values.reshape(-1,72)==rnames).all() and (t.pair.values.reshape(-1,2)==['C31U_to_FL_L','FL_U_to_S01L']).all()
 blocks=[rf[rf.support_group=='ALL']]+[fld[fld.cut==k]for k in cuts]
 data={k:field(x,cols,1)/1.e6 for k,x in zip(('base_dM','C31_dM','FL_dM','S01_dM'),blocks)}
 r=pd.read_csv(src(root/'RNA_reference.csv',ids[name]['rna_sha']),nrows=nr)
 assert len(r)==nr
 near(r.t_s.values,np.arange(nr)*.005,4.e-5)
 near(r[['A1_abs','A3_abs']].values,r[['A1_rel','A3_rel']].values+r[['ground_AX','ground_AZ']].values,1.e-5)
 data['U160']=r[['U1_rel_m','U3_rel_m']].to_numpy()[:,None,:]
 data['A160']=r[['A1_abs','A3_abs']].to_numpy()[:,None,:]
 data['U158']=field(u,['U1_rel_m','U3_rel_m'],72)[:,-1:]
 data['A72']=field(u,['A1_abs','A3_abs'],72)
 data['A158']=data['A72'][:,-1:]
 theta=field(t,['dtheta_X_rad','dtheta_Z_rad'],2)*1.e6
 data['rot_lower']=theta[:,:1];data['rot_upper']=theta[:,1:]
 with np.load(src(root/'extra.npz',hashes['extra']),allow_pickle=False)as z:
  assert list(z['components'])==['S11','S22','S33','S12','S13','S23']
  near(z['time_s'][:n],np.arange(n)*.25,1.e-6);near(z['stress_time_s'][:ns],np.arange(ns)*.05,2.e-5)
  data['tendon']=z['increment_MPa'][:n];data['initial']=z['base_MPa'];data['el']=z['element']
  near((data['initial']+data['tendon'])*1.12,z['total_kN'][:n],1.e-7)
  points=np.array([list(map(int,re.search(r'\.(\d+) Int Point (\d+)',v).groups())) for v in z['history_region']])
  assert len(np.unique(points,axis=0))==48
  i=np.searchsorted(els,points[:,0]);j=points[:,1]-1;assert np.array_equal(els[i],points[:,0])
  xy=xyz[i,j];data['inner']=np.hypot(xy[:,0],xy[:,2])<2.35
  assert data['inner'].sum()==32
  data['base']=gravity[i,j]
  data['sites']=['%d/IP%d'%tuple(i)for i in points]
  data['plate']=z['history_raw_Pa'][:,:ns,:].transpose(1,0,2)/1.e6
  assert data['plate'].shape==(ns,48,6)
 return data
metric_set=['U160','A160','U158','A158','A72','base_dM','C31_dM','FL_dM','S01_dM','rot_lower','rot_upper']
def unit(k):
 if k.startswith('U'):return 'm'
 if k.startswith('A'):return 'm/s2'
 if k.startswith('rot_'):return 'urad'
 if k.endswith('dM'):return 'MN.m'
 if k.endswith('MN'):return'MN'
 return 'MPa'
def peak(v,low):
 i=np.argmin(v)if low else np.argmax(v)
 j=np.unravel_index(i,v.shape)
 return float(v[j]),j
def compare(out,name,rec,deg,t0,E,A):
 key=name,rec,deg,t0
 prev=pre[key];sg=1. if deg==0 else -1.
 assert E['sites']==A['sites']and np.array_equal(E['el'],A['el'])
 near(E['initial'],A['initial'],1.e-6)
 def record(metric,w,e,c,dt=.25,where=None,a=None,h=None,g=None):
  low=metric in ('PTmin','PT_low_MN')
  s,iw=peak(w,low);u,ie=peak(e,low);v,ic=peak(c,low)
  assert min(s,u,v)>0.
  if metric in oldm:
   assert abs(float(prev[metric])-v)<max(abs(v)*1.e-8,1.e-8),(key,metric,v,prev[metric])
   assert abs(float(prev[metric+'_t'])-ic[0]*dt)<1.e-5,(key,metric,prev[metric+'_t'],ic)
   if where is not None and metric+'_site'in prev:
    assert str(where[ic[1]])==str(prev[metric+'_site']).replace('.0',''),(metric,ic,prev[metric+'_site'])
  baseline=min(s,u)if low else max(s,u)
  r=dict(wind=name,speed=int(name[1:3]),seed=int(name.split('_S')[1][:2]),record=rec,deg=deg,onset_s=t0,
    metric=metric,unit=unit(metric),prior_metric=int(metric in oldm),dt_s=dt,n_time=len(c),end_s=(len(c)-1)*dt,
    W=s,E=u,WE=v,W_t_s=iw[0]*dt,E_t_s=ie[0]*dt,WE_t_s=ic[0]*dt,W_at_WE=w[ic],E_at_WE=e[ic],
    adverse='lower'if low else'higher',single=baseline,excess=(baseline-v if low else v-baseline),gain_pct=100*((1.-v/baseline)if low else v/baseline-1.),
    prior_abs_error=abs(float(prev[metric])-v)if metric in oldm else np.nan)
  if where is not None:r.update(W_site=where[iw[1]],E_site=where[ie[1]],WE_site=where[ic[1]])
  if a is not None:
   aa=a[ic];ee=h[ic]
   g0=g[ic[1]]if g is not None else np.zeros_like(aa)
   base=math.sqrt(max(0.,inner_product(g0,g0)))
   cross=2*inner_product(aa,ee)
   r.update(gravity_at_WE=base,twice_product=cross)
   r.update(split_peak(s,u,v,w[ic],e[ic],base,cross))
   if len(aa)==2:r.update(wind_X=aa[0],wind_Z=aa[1],earth_X=ee[0],earth_Z=ee[1])
  out.append(r)
 for k in metric_set:
  dt=.005 if k in('U160','A160')else .25
  e=E[k]*sg;j=round(t0/dt);x=A[k][j:j+len(e)]
  record(k,norm(x),norm(e),norm(x+e),dt,rnames if k=='A72'else None,x,e)
 n=len(E['tendon']);j=t0*4;assert n==int(prev['field_n'])
 w=A['tendon'][j:j+n];e=E['tendon']*sg;g=E['initial']
 vals=[v+g for v in (w,e,w+e)]
 for k in ('PTmax','PTmin'):record(k,*vals,where=E['el'])
 for k in ('PT_high_MN','PT_low_MN'):record(k,*[q.sum(1,keepdims=True)*.00112 for q in vals])
 for k,ww,ee,sites in [('PT_absolute_dS',w,e,E['el']),('PT_absolute_dN_MN',w.sum(1,keepdims=True)*.00112,e.sum(1,keepdims=True)*.00112,None)]:
  record(k,abs(ww),abs(ee),abs(ww+ee),where=sites,a=ww[:,:,None],h=ee[:,:,None])
 n=len(E['plate']);j=t0*20;assert n==int(prev['plate_n'])
 for area,mask in [('inner',E['inner']),('outer',~E['inner'])]:
  w=A['plate'][j:j+n,mask];e=E['plate'][:,mask]*sg;g=E['base'][mask];sites=np.array(E['sites'])[mask]
  record(area,vm(w+g),vm(e+g),vm(g+w+e),.05,sites,w,e,g)
  record(area+'_increment',vm(w),vm(e),vm(w+e),.05,sites,w,e)
def main():
 dest=dpath()
 E={}
 for r,n in records.items():
  E[r]=fields('NEW21_I8R_'+r+'_A100',n)
 print('7 records ready',flush=True)
 out=[]
 for name in sorted(k for k in ids if k.startswith('U')):
  A=fields(name,max(records.values())+10000)
  for r,deg,t in itertools.product(records,(0,180),(30,40,50)):
   compare(out,name,r,deg,t,E[r],A)
  print('Reconstructed',name,len(out),flush=True)
  del A
 df=pd.DataFrame(out)
 assert len(df)==13230 and len(df[df.prior_metric==1])==10710
 assert all(len(a)==630 for _,a in df.groupby('metric'))
 group=[]
 for (speed,k),a in df.groupby(['speed','metric']):
  sub=dict(speed=speed,metric=k,unit=unit(k),**summary(a.gain_pct))
  for col in ('smaller_sq_pct','base_sq_pct','lost_coincidence_sq_pct','cross_sq_pct','excess_sq_pct'):
   if a[col].notnull().all():sub['mean_'+col]=a[col].mean()
  group.append(sub)
 dest.mkdir()
 write(dest/'aligned.csv',df);write(dest/'by_speed.csv',group)
 manifest(dest)
 print('CHECKED',len(df),df.prior_abs_error.abs().max(),df.identity_residual.abs().max())
if __name__=='__main__':main()
