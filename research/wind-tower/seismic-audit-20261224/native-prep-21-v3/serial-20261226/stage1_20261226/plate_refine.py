"""Refine R05 plate rotation on shared IPs via the quadratic form of squared Mises."""
from direction import *
r=np.load('stress_R05.npz');ip=r['plate'];t=r['ts'];idx=np.rint(t/.05).astype(int);keep=abs(t-idx*.05)<2e-5
j=idx[keep];m=pd.read_csv('monitors.csv').iloc[ip]
ref=np.load(E[4]/'verified/extra.npz')
a=ref['history_raw_Pa'][:,keep,:]/1.e6;b=r['ninety'][ip][:,keep,:]
mat=pd.read_csv('plate48_wind_R05.csv')
v1,v2=vm2(a),vm2(b);ab=vm2(a+b)-v1-v2
deg=np.arange(360);c,s=trig(deg)
tr=np.stack([np.ones(360),c,s,c*c,s*s,c*s])
out=[]
for d in wind:
 z=np.load(d/'verified/extra.npz')
 assert np.array_equal(z['history_region'],ref['history_region'])
 base=r['base'][ip,None,:]+z['history_raw_Pa'][:,j+600,:]/1e6
 v0=vm2(base);coeff=np.stack([v0,vm2(base+a)-v0-v1,vm2(base+b)-v0-v2,v1,v2,ab],axis=-1)
 for kind,sel in [('inner',np.flatnonzero(m.r_m<2.35)),('outer',np.flatnonzero(m.r_m>=2.35))]:
  Q=coeff[sel].reshape(-1,6);best=np.zeros(360);index=np.zeros(360,dtype=int)
  for i in range(0,len(Q),3072):
   A=Q[i:i+3072]@tr;loc=np.argmax(A,axis=0)
   val=A[loc,deg];hit=val>best;index[hit]=(loc+i)[hit];best=np.maximum(best,val)
  co=mat[mat.wind==d.name].sort_values('deg')[kind].values
  assert np.max(abs(np.sqrt(best[::15])-co))<1.e-5
  k=best.argmax();el=sel[index[k]//len(j)];it=index[k]%len(j)
  vm=np.sqrt(vm2(base[el,it]+a[el,it]*c[k]+b[el,it]*s[k]))
  assert abs(vm-np.sqrt(best[k]))<1.e-6
  out.append(dict(wind=d.name,zone=kind,deg=k,peak_MPa=vm,t_s=.05*j[it],element=m.element.iloc[el],ip=m.ip.iloc[el],az_deg=m.theta_deg.iloc[el],coarse_MPa=co.max(),gain_pct=100*(vm/co.max()-1)))
save(out,'plate_refine.csv')
q=pd.DataFrame(out);print(q.loc[q.groupby('zone').peak_MPa.idxmax()].round(4).to_string(index=False))