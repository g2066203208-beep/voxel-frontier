"""Reproduce the preannounced linear prediction and compare with the withheld positive-friction case.
Input: published end-state archives. No solver calls. No fitted thresholds.
"""
from pathlib import Path as P
import csv,sys
import numpy as np
import hoop as h
from pairs import stress,terms
def read(p):
 with P(p).open()as f:return list(csv.DictReader(f))
def values(t):
 m,a,_=h.aszip(t)
 c,s,u=stress(m,a)
 i=np.flatnonzero(c[:,1]>111.8);assert len(i)==192
 return m,a,c,s,u,i
def evalcase(g):
 suffix=g[-1];z='Z'+suffix;t='I'+suffix
 m,a,c,s,u,i=values(g);q,b,d,v,w,j=values(z)
 assert np.array_equal(i,j)and all(np.array_equal(q[k],m[k])for k in q)
 fixed=547
 assert fixed in i and s[fixed]>0 and v[fixed]<0
 k=s[fixed]-v[fixed]
 mu=-.57*v[fixed]/k
 assert abs(mu-{'R':.24499303,'B':.26311287}[suffix])<1.e-6
 ratio=.25/.57
 p=(s-v)*ratio+v;up=(u-w)*ratio+w
 a1=h.analyse(g);a0=h.analyse(z,a1)
 assert a1['peak_element']==548
 y,L,X,act,du,hidx=values(t)
 assert all(np.array_equal(y[k],m[k])for k in m) and np.array_equal(i,hidx)
 mid=h.analyse(t,a1)
 for r in [a0,mid,a1]:allcases.append(r)
 F=terms(y,L)
 for z1 in ['tendon','normal','tangential']:
  assert np.isfinite(F[z1+'_radial_term_kNm'])
 functions.append(dict(case=t,**F))
 for v0 in i:
  pts.append(dict(geometry=g,element=v0+1,mu0_MPa=v[v0],mu057_MPa=s[v0],chord_zero=-.57*v[v0]/(s[v0]-v[v0]),
     predicted025_MPa=p[v0],native025_MPa=act[v0],error_MPa=act[v0]-p[v0],predicted025_ur_mm=up[v0],native025_ur_mm=du[v0]))
 # The preannounced comparison includes exactly four scalar targets.
 for metric,left,right,measured in [('hoop_at_548_MPa',v[fixed],s[fixed],act[fixed]),('dr_at_548_mm',w[fixed],u[fixed],du[fixed]),
     ('top_192_mean_hoop_MPa',v[i].mean(),s[i].mean(),act[i].mean()),('max_COPEN_mm',a0['max_COPEN_mm'],a1['max_COPEN_mm'],mid['max_COPEN_mm'])]:
  pred=left+(right-left)*ratio
  out.append(dict(geometry=g,solver_case=t,metric=metric,mu0=left,mu057=right,linear_prediction_025=pred,native025=measured,
   actual_minus_predicted=measured-pred,same_sign=bool(np.sign(measured)==np.sign(pred)),error_to_endpoint_range_pct=100*abs(measured-pred)/abs(right-left)))
 for case,st,disp in [(z,v,w),(t,act,du),(g,s,u)]:
  heads.append(dict(case=case,n=len(i),tension=int((st[i]>0).sum()),compression=int((st[i]<0).sum()),zero=int((st[i]==0).sum()),
   outward=int((disp[i]>0).sum()),mean_dr_mm=disp[i].mean(),min_hoop_MPa=st[i].min(),mean_hoop_MPa=st[i].mean(),max_hoop_MPa=st[i].max()))
 print('test',t,'n in tension',heads[-2]['tension'],'ft/fn',F['ratio_ft_fn'],'at 548',act[fixed],'mean',act[i].mean())
if __name__=='__main__':
 h.dest=P('data_interior');h.dest.mkdir(exist_ok=True)
 h.band=[];allcases=[];heads=[];out=[];pts=[];functions=[]
 for g in ('GR','GB'):evalcase(g)
 assert len(pts)==384 and len(out)==8 and abs(round(.5*(.24499303+.26311287),2)-.25)<1.e-10
 h.save('predictions',out);h.save('inventory',heads);h.save('points',pts);h.save('hoop',allcases);h.save('hoop_bands',h.band);h.save('radial_actions',functions)