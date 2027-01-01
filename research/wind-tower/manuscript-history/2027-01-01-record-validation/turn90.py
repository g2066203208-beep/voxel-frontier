"""Which part of the equilibrium state changes the flange response?
Exact secant projection by component in local r, tower y, tangential u basis.
Check whether the controlling point moved to its mirror at the reference time.
"""
from effect90 import *
def local(v,B):
 a,b,c,d,e,f=v
 x=B@np.array([[a,d,e],[d,b,f],[e,f,c]])@B.T
 return x[(0,1,2,0,0,1),(0,1,2,1,2,2)]
def contribution(g,h,d,e,basis):
 p,q,r,s=map(lambda w:local(w,basis),(g,h,d,e))
 a=g+d;b=h+e
 assert np.isclose(vm(p+r),vm(a)) and np.isclose(vm(q+s),vm(b))
 z=p+q+r+s;z[:3]-=z[:3].mean();z[3:]*=2
 v=1.5*z/(vm(a)+vm(b));dg=v*(q-p);dd=v*(s-r)
 assert abs((dg+dd).sum()-(vm(b)-vm(a)))<2.e-7
 rec=dict(change_G=dg.sum(),change_D=dd.sum())
 for name,x in zip(('base_G','mod_G','base_D','mod_D','eq','dyn'),[p,q,r,s,dg,dd]):
  for tag,y in zip(['rr','yy','tt','ry','rt','yt'],x):rec[name+'_'+tag]=y
 return rec
def run2(src):
 import pandas as pd
 tab=pd.read_csv(src+'_effects.csv')
 summary=[];curves=[];pairs=[];proj=[]
 with np.load(src+'_slices.npz',allow_pickle=False)as zp:
  codes,allkeys,metrics,Q=[zp[k]for k in ('codes','keys','metrics','Q')]
 assert list(codes)==['A90','B90']or list(codes)==design
 _,geo,z,S=fields('A90');pos,wt=stress_positions('A90',geo);X=pos['F']
 f=geo['F_x'][geo['F_e']].mean(1)
 ids=np.flatnonzero(np.repeat(np.hypot(f[:,0],f[:,2])>=2.35,8))
 normals=X[:,[0,2]];r=np.linalg.norm(normals,axis=1)
 ang=np.degrees(np.arctan2(X[:,2],X[:,0]))%360
 sec=np.floor(ang[ids]/10).astype(int)
 assert len(set(sec))==36
 keep={};field={}
 for c in codes:
  d,g,ns,M=fields(c);assert np.array_equal(g['F_x'],geo['F_x'])
  sl=sliceidx(ns,'F')
  keep[c]=(g['Gravity'][sl].astype(float)*1.e-6, M[:,sl,:])
 curveset={'E_8D07','E_8R04','E_8R03','E_8R02','W25_30_7D07'}
 selection=tab.query("metric=='Fo'").set_index(['key','case'])
 m=list(metrics).index('Fo')
 for j,k in enumerate(allkeys):
  for n,c in enumerate(codes[1:],1):
   v=selection.loc[k,c];i=int(v.ip0);b=int(v.ip_at_t0);p=int(v.peak_ip0)
   assert i in ids and b in ids and p in ids
   u,w=normals[i]/r[i];B=np.array([[u,0,w],[0,1,0],[-w,0,u]])
   assert np.max(abs(B@B.T-np.eye(3)))<1.e-10
   ind=[i,b,p]
   g0,m0=keep['A90'];g1,m1=keep[c]
   d0=np.einsum('i,ijk->jk',Q[j,0,m],m0[:,ind,:].astype(float))*1e-6
   d1=np.einsum('i,ijk->jk',Q[j,n,m],m1[:,ind,:].astype(float))*1e-6
   val0=vm(g0[ind]+d0);val1=vm(g1[ind]+d1)
   assert max(abs(val0[0]-v.value0),abs(val1[0]-v.at_fixed),abs(val1[1]-v.at_time0))<4e-6
   base=dict(case=c,key=k,metric='Fo',ref_s=v.ta,peak_s=v.peak_s,peak_delta=v.delta_peak)
   proj.append(dict(**base,**contribution(g0[i],g1[i],d0[0],d1[0],B)))
   a1=abs((ang[b]-ang[i]+180)%360-180)
   a2=abs((ang[p]-ang[i]+180)%360-180)
   for h,ix in enumerate(ind):
    pairs.append(dict(**base,point=['reference','variant_at_ref_time','variant_at_own_time'][h],
     evaluated_s=v.ta,element=ix//8+1,ip=ix%8+1,radius_m=r[ix],height_m=X[ix,1],azimuth_deg=ang[ix],
     ref_total=val0[h],mod_total=val1[h],delta=val1[h]-val0[h],ref_G=vm(g0[ix]),mod_G=vm(g1[ix]),ref_D=vm(d0[h]),mod_D=vm(d1[h]),
     cross_ref=dot(g0[ix],d0[h]),cross_mod=dot(g1[ix],d1[h])))
   gap=val0[0]-val0[1]
   same=val1[0]-val0[0];alt=val1[1]-val0[1]
   # max of current modified field at original time over all candidate points
   assert abs(v.space_first-(alt-same-gap))<4.e-6
   summary.append(dict(**base,fixed_delta=same,rival_delta=alt,initial_gap=gap,
    margin_at_ref_time=alt-same-gap,delta_space=v.space_first,delta_time=v.time_after_space,
    azimuth_shift_at_ref=a1,azimuth_shift_at_peak=a2,peak_point_changed=int(p!=i),mirror=int(abs(a2-180)<1.e-5 and abs(r[p]-r[i])<1.e-5 and abs(X[p,1]-X[i,1])<1.e-5)))
   if k in curveset:
    for lbl,mat,gg,hh in [('A90',m0,g0,Q[j,0,m]),(c,m1,g1,Q[j,n,m])]:
     if n>1 and lbl=='A90':continue
     y=np.einsum('i,ijk->jk',hh,mat[:,ids,:].astype(float))*1.e-6
     x=vm(gg[ids]+y);pre=vm(gg[ids]);dy=vm(y)
     assert abs(x.max()-(v.value0 if lbl=='A90'else v.at_time0))<4.e-6
     for h in range(36):
      mask=np.flatnonzero(sec==h);ix=mask[x[mask].argmax()];point=ids[ix]
      curves.append(dict(case=lbl,key=k,reference_s=v.ta,sector_deg=h*10+5,angle_deg=ang[point],
       y_m=X[point,1],radius_m=r[point],element=point//8+1,ip=point%8+1,equilibrium=pre[ix],dynamic=dy[ix],total=x[ix],mean=np.average(x[mask],weights=wt[ids[mask]])))
 for name,data in [('rivals',summary),('rival_points',pairs),('projected',proj),('azimuth',curves)]:csvout(src+'_'+name+'.csv',data)
 print(len(summary),'cases,',len(curves),'sections,',sum(q['mirror']for q in summary),'mirror shifts')
if __name__=='__main__':run2(sys.argv[1])
