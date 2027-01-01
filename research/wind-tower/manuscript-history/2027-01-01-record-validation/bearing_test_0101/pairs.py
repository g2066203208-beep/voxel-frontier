"""Compare the same integration points and contact resultants for two isolated interventions.
Reads archived field files through hoop.py. No rerun, no smoothing or extrapolation.
"""
import csv,math,json,sys
from pathlib import Path as P
import numpy as np
import hoop as h
from build import unit
def stress(m,a):
 x=m['C_x'];e=m['C_el']-1;c=x[e].mean(1);ur=(unit(c)*a['C_U'][e].astype(float).mean(1)).sum(1)
 s=a['C_S'].astype(float)[:,[[0,3,4],[3,1,5],[4,5,2]]]/1.e6
 er=unit(c);et=np.stack([-er[:,2],np.zeros(len(c)),er[:,0]],axis=1)
 return c,h.elemproj(s,et),ur*1e3
def terms(m,a):
 # Forces on steel (the sign of radial push on concrete is the opposite).
 ids=a['contact_ids']-1;pos=m['F_x'][ids]+a['F_U'][ids].astype(float)
 res={}
 for key,F,X in [('normal',a['CNORMF'].astype(float),pos),('tangential',a['CSHEARF'].astype(float),pos),
                  ('tendon',a['T_RF'][::2].astype(float),m['T_x'][1::2]+a['T_U'][1::2].astype(float))]:
  fr=np.sum(F*unit(X),axis=1)
  res[key+'_Fr_on_steel_MN']=fr.sum()/1e6
  res[key+'_radial_term_kNm']=-np.dot(fr,X[:,1]-112.)/36.e3
  if key=='tangential':
   fn=np.linalg.norm(a['CNORMF'].astype(float),axis=1);ft=np.linalg.norm(F,axis=1)
   res['sum_fn_MN']=fn.sum()/1e6;res['sum_ft_MN']=ft.sum()/1.e6
   res['ratio_ft_fn']=ft.sum()/fn.sum()
   res['slip_demand_MN_if_mu057']=.57*fn.sum()/1e6
 return res
if __name__=='__main__':
 h.dest=P('data_tangent');pts=[];total=[];forces=[]
 end={r['case']:r for r in csv.DictReader((h.dest/'end.csv').open())}
 for par,lim in [('GR','ZR'),('GB','ZB')]:
  m,a,_=h.aszip(par);n,z,_=h.aszip(lim)
  assert set(m)==set(n) and all(np.array_equal(m[i],n[i])for i in m)
  c,s,u=stress(m,a);d,q,w=stress(n,z)
  top=np.where(c[:,1]>111.8)[0];assert len(top)==192
  for t,M,Z in [(par,m,a),(lim,n,z)]:
   result=terms(M,Z)
   fr=sum(result[k+'_radial_term_kNm']for k in ('normal','tangential','tendon'))
   err=fr-float(end[t]['radial_per_bundle_kNm'])
   assert abs(err)<1e-4
   forces.append(dict(case=t,**result,radial_sum_kNm=fr,difference_from_constraint_kinematics_kNm=err))
   print(t,*[round(x,6)for x in (result['ratio_ft_fn'],result['normal_radial_term_kNm'],result['tangential_radial_term_kNm'],result['tendon_radial_term_kNm'],fr)])
  summary=dict(mother=par,diagnostic=lim,n=len(top),min_with=s[top].min(),max_with=s[top].max(),min_without=q[top].min(),max_without=q[top].max(),
   stress_reversal=np.sum((s[top]>0)&(q[top]<0)),disp_reversal=np.sum((u[top]>0)&(w[top]<0)))
  print(summary);total.append(summary)
  for i in top:pts.append(dict(mother=par,diagnostic=lim,label=i+1,x=c[i,0],y=c[i,1],z=c[i,2],
    hoop_mother_MPa=s[i],hoop_zero_MPa=q[i],d_hoop_MPa=q[i]-s[i],ur_mother_mm=u[i],ur_zero_mm=w[i]))
 h.save('paired_top',pts);h.save('paired_summary',total);h.save('radial_actions',forces)