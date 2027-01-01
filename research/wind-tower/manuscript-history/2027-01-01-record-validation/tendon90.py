"""Read-only tendon diagnostics. Use native generalized coordinates for W25D07.
The all-window reading is at the ORIGINAL INNER FLANGE peak time in every design.
This is not the envelope of individual tendon stress. The latter is checked separately.
"""
from response import *
import math,statistics as stat
A=.00112
def ops(code):
 d,g,ns,S=fields(code)
 x=g['P_x'][g['P_e']];s=sliceidx(ns,'P')
 assert x.shape==(36,2,3) and np.max(abs(x[:,0,[0,2]]-x[:,1,[0,2]]))<1.e-6
 a=np.mod(np.round(np.rad2deg(np.arctan2(x[:,0,2],x[:,0,0])),5),360)
 np.testing.assert_allclose(np.sort(a),np.arange(0,360,10),atol=.0001)
 a=np.round(a);phi=np.deg2rad(a)
 h=np.column_stack([np.cos(phi),np.sin(phi)])
 base=g['Gravity'][s,0].astype(float)*1.e-6
 pt=g['PT_BALANCE'][s,0].astype(float)*1.e-6
 op=S[:,s,0].astype(float).T*1.e-6
 if code!='AW90':
  chk=np.load(code+'_operators.npz')
  np.testing.assert_allclose(op,chk['pt'],atol=1.e-12,rtol=1e-8)
  np.testing.assert_allclose(base,chk['pt_base'],atol=1.e-10)
 np.testing.assert_allclose(x[:,0][:,[0,2]],1.75*h,atol=2.e-6)
 return d,a,h,base,pt,op
def split(p,h):
 v=p.mean(1);d=p-v[:,None]
 k=d@h/18.;amp=np.hypot(*k.T);e=d-k@h.T
 assert abs(e.sum(1)).max()<1e-8 and abs(e@h).max()<1e-8
 mm=np.linalg.norm(1.75*A*p@h,axis=1)
 np.testing.assert_allclose(mm,18*1.75*A*amp,atol=1e-9,rtol=0)
 return np.c_[v,amp,k,mm,np.max(abs(e),axis=1),np.linalg.norm(e,axis=1)/np.maximum(np.linalg.norm(d,axis=1),1.e-14),A*p.sum(1),np.max(p,1),np.min(p,1)]
fields_k='mean_MPa harmonic_MPa cosine_MPa sine_MPa tendon_moment_MNm max_residual_MPa rel_residual total_MN max_MPa min_MPa'.split()
def summarize(row):return {k:float(v) for k,v in zip(fields_k,row)}
def lookup(c):return {r['key']:r for r in readcsv(c+'_all_cases.csv')}
def native(c):
 d,a,h,g,p,op=ops(c)
 q=history(d,'W25D07','GU')[:,6000:].T.astype(float)
 stress=q@op.T+g
 u=split(stress,h)
 m=js('maps_'+c+'_W25D07.json')
 r=next(v for v in m if v['field']=='peak' and v['quantity']=='Fi')
 o=lookup('A90'if c=='AW90'else c)['W25_30_7D07']
 assert max(abs(float(o[z])-v) for z,v in [('Pmax_MPa',u[:,8].max()),('Pmin_MPa',u[:,9].min()),('PT_MN',u[:,7].max()),('PTmin_MN',u[:,7].min())])<.0001
 sig=np.load(d/'W25D07_field.npy',mmap_mode='r');pts=np.load(d/'W25D07_qa.npz')['fieldticks']
 sl=sliceidx(js(d/'receipt.json')['regions'],'P')
 norm=0.;tests=0
 for j,v in enumerate(pts):
  if v<6000:continue
  direct=sig[j,sl,0].astype(float)*1.e-6+g
  norm=max(norm,float(abs(direct-stress[v-6000]).max()));tests+=36
 assert tests>0 and norm<.002
 y={'Fi':r['tick']-6000,'Pmax':u[:,8].argmax(),'Pmin':u[:,9].argmin(),'PTmax':u[:,7].argmax(),'M':round(float(o['M_F_s'])*200)-6000}
 out=[];pts=[]
 b=split(g[None,:],h)[0]
 for item,t in y.items():
  vec=stress[t]
  phase=math.degrees(math.atan2(u[t,3],u[t,2]))%360
  r0=dict(code=c,at=item,time_s=t*.005+30,base_total_MN=b[7],total_change_kN=(u[t,7]-b[7])*1000,peak_direction_deg=phase,
   highest_deg=a[vec.argmax()],lowest_deg=a[vec.argmin()],saved_compared=tests,saved_max_abs_MPa=norm,**summarize(u[t]))
  out.append(r0)
  for i in np.argsort(a):
   pts.append(dict(code=c,at=item,time_s=r0['time_s'],one_based_index=i+1,azimuth_deg=a[i],tension_MPa=p[i],equilibrium_MPa=g[i],stress_MPa=vec[i],individual_force_MN=vec[i]*A,
     dynamic_increment_MPa=vec[i]-g[i],mean_harmonic_MPa=u[t,0]+h[i]@u[t,2:4]))
 csvout('tendon_'+c+'_native.csv',out);csvout('tendon_'+c+'_points.csv',pts)
 print(c,'Fi',*[round(float(out[0][k]),5)for k in ('time_s','base_total_MN','total_change_kN','min_MPa','max_MPa','harmonic_MPa','tendon_moment_MNm','max_residual_MPa','saved_max_abs_MPa')])
def run(ident):
 mat=np.load(ident+'_slices.npz')
 k=list(mat['metrics']).index('Fi')
 keys=list(mat['keys']);q=mat['Q'][:,:,k];ticks=mat['pks'][:,0,k,1]
 old=lookup('A90')
 rows=[];stats=[]
 for j,c in enumerate(mat['codes']):
  d,a,h,g,p,op=ops(c);reference=lookup(c)
  load=q[:,j,:]@op.T+g
  b=split(g[None,:],h)[0];y=split(load,h)
  for i,t in enumerate(keys):
   r=old[t];z=reference[t]
   if r['category']not in ('WE','W','E'):continue
   assert abs(ticks[i]*.005+float(r['start_s'])-float(r['Fi_s']))<1e-6
   assert y[i,8]<=float(z['Pmax_MPa'])+1.e-5 and y[i,9]>=float(z['Pmin_MPa'])-1.e-5
   assert float(z['PTmin_MN'])-1e-8<=y[i,7]<=float(z['PT_MN'])+1.e-8
   rows.append(dict(design=c,key=t,category=r['category'],at_s=float(r['Fi_s']),base_MN=b[7],delta_total_kN=(y[i,7]-b[7])*1000,
    diff_MPa=y[i,8]-y[i,9],max_absolute_dynamic_MPa=np.max(abs(load[i]-g)),**summarize(y[i])))
  for cat,N in [('W',3),('E',63),('WE',378)]:
   pts=[r for r in rows if r['design']==c and r['category']==cat]
   assert len(pts)==N
   vals={}
   for n in fields_k+['diff_MPa','delta_total_kN','max_absolute_dynamic_MPa']:
    arr=[r[n] for r in pts]
    vals.update({n+'_'+name:fn(arr)for name,fn in [('minimum',min),('median',stat.median),('maximum',max)]})
   stats.append(dict(design=c,category=cat,n=N,**vals))
 csvout(ident+'_tendon.csv',rows);csvout(ident+'_tendon_groups.csv',stats)
 base=[r for r in rows if r['design']=='A90']
 csvout('original_tendon_ring.csv',base)
 csvout('original_tendon_groups.csv',[r for r in stats if r['design']=='A90'])
 ctrl=next(r for r in base if r['key']=='W25_30_7D07')
 data=readcsv('tendon_AW90_native.csv')
 direct=next(r for r in data if r['at']=='Fi')
 assert abs(ctrl['at_s']-float(direct['time_s']))<1.e-7
 check={k:abs(float(ctrl[k])-float(direct[k])) for k in ('mean_MPa','harmonic_MPa','min_MPa','max_MPa','total_MN','tendon_moment_MNm')}
 assert max(check.values())<.0001
 checks=readcsv('tendon_AW90_points.csv')
 for r in data:
  v=[z for z in checks if z['at']==r['at']]
  assert len(v)==36
  assert abs(sum(float(z['individual_force_MN'])for z in v)-float(r['total_MN']))<1.e-9
  m=np.zeros(2)
  for z in v:
   phi=math.radians(float(z['azimuth_deg']));m+=float(z['individual_force_MN'])*1.75*np.array([-math.sin(phi),math.cos(phi)])
  assert abs(np.linalg.norm(m)-float(r['tendon_moment_MNm']))<1.e-9
 dump('tendon_ring_checks.json',dict(cases=len(base),reference_n=36,point_checks=len(checks),direct_field_samples=int(direct['saved_compared']),max_saved_MPa=float(direct['saved_max_abs_MPa']),sample_differences=check))
 print(ctrl['key'],len(base),check)
if __name__=='__main__':
 if sys.argv[1]=='native':
  for c in sys.argv[2:]:native(c)
 else:run(sys.argv[1])
