"""Stress invariants at the original design's controlling integration point.
Run after summarize_all.py. Stores compact full-precision tensors for independent replication.
"""
import numpy as np,pandas as pd,sys
from pathlib import Path as P
from mechanics import get_pair,plate,zones,sigma,vm,principal
from series import csvout
def dot(x,y):
 # 3/2 dev(x):dev(y), Abaqus order 11 22 33 12 13 23
 a=x.copy();b=y.copy()
 for t in (a,b):t[...,:3]-=t[...,:3].mean(-1,keepdims=True)
 return 1.5*np.sum(a*b*np.array([1,1,1,2,2,2]),axis=-1)
def decomp(g,h,d,e):
 # g/h = gravity equilibrium for A/B, d/e = signed modal increment
 G,H,D,E,A,B=[vm(u) for u in (g,h,d,e,g+d,h+e)]
 assert A+B>1.e-8
 if min(G*D,H*E)<=1.e-8:assert max(D,E)<1.e-8
 p0=dot(g,d);p1=dot(h,e)
 assert abs(A**2-G**2-D**2-2*p0)<1e-8 and abs(B**2-H**2-E**2-2*p1)<1e-8
 m=A+B
 gterm=(H*H-G*G)/m;dterm=(E*E-D*D)/m;cross=2*(p1-p0)/m
 assert abs(gterm+dterm+cross-(B-A))<1e-9
 c0=p0/G/D if G*D>1.e-8 else np.nan;c1=p1/H/E if H*E>1.e-8 else np.nan
 # midpoint identity for the interaction = cos change plus product change
 orient=(H*E+G*D)*(c1-c0)/m
 product=(c1+c0)*(H*E-G*D)/m
 if np.isfinite(orient):
  assert abs(cross-orient-product)<1e-10
  assert abs(c0)<=1.0000001 and abs(c1)<=1.0000001
 else:assert abs(cross)<1.e-8
 return dict(G_A=G,G_B=H,D_A=D,D_B=E,total_A=A,total_B_fixed=B,delta_G=H-G,delta_D=E-D,
    cos_A=c0,cos_B=c1,grav_term=gterm,dyn_term=dterm,cross_term=cross,
    orient_term=orient,product_term=product,delta_total_fixed=B-A)
def inputs(t,r,a,b,rank,peaki):
 i,j=int(r.frame),int(8*(r.outer_eA-1)+r.outer_ipA-1)
 g,h=[z.g['F'][j].astype(float)*1.e-6 for z in (a,b)]
 d,e=[z.delta['F'][i][j].astype(float)*1.e-6 for z in (a,b)]
 q=decomp(g,h,d,e)
 assert abs(q['total_A']-r.outer_A)<2.e-6 and abs(q['delta_total_fixed']-r.outer_fixed_d)<2.e-6
 assert r.outer_d-q['delta_total_fixed']>=-2e-6
 v=dict(case=t,frame=i,time=float(r.t_s),element=j//8+1,ip=j%8+1,
  original_outer_peak=int(i==peaki),within_top22=int(i in rank),peak_moved=int(r.outer_eB!=r.outer_eA or r.outer_ipA!=r.outer_ipB))
 raw={k+c:a[z] for k,a in [('GA',g),('GB',h),('DA',d),('DB',e)] for z,c in enumerate(['11','22','33','12','13','23'])}
 return dict(**v,**q,delta_peak=r.outer_d,relocation=r.outer_d-q['delta_total_fixed']),dict(**v,**raw)
def run(root):
 peaks=[];allrows=[];ten=[];stat=[];metadata=[]
 for t in ['G324_W','G324_E','G324_WE','G624_WE','G648_WE','C96_WE']:
  a,b,inp=get_pair(root,t)
  if t=='G648_WE':
   z=pd.read_csv('mises_terms.csv').query("case=='G648_WE' and region=='outer'").sort_values("frame")
   z=z.assign(outer_A=z.Mises_A,outer_eA=z.element,outer_ipA=z.ip,outer_eB=z.element_B,outer_ipB=z.ip_B,outer_fixed_d=z.d_fixed,outer_d=z.d_peak)
   rank=set([237])
  else:
   z=pd.read_csv(t+'_clock.csv').merge(pd.read_csv(t+'_sites.csv'),on=['frame','t_s'])
   z=z[z.t_s>=(0 if t.endswith('_E') else 30.)]
   rank=set(z.nlargest(22,'C31_A').frame)
   assert len(z)==421
  peaki=int(z.loc[z.outer_A.idxmax()].frame)
  rows=[]
  for _,r in z.iterrows():
   q,raw=inputs(t,r,a,b,rank,peaki)
   if t=='G648_WE' and int(r.frame)!=237:
    q['within_top22']=raw['within_top22']=''
   rows.append(q);ten.append(raw)
   if r.frame==peaki:peaks.append(q)
  allrows+=rows
  if t!='G648_WE':
   df=pd.DataFrame(rows)
   for scope,w in [('top22',df[df.within_top22==1]),('all',df)]:
    reduced=(w.delta_G<-.0001)&(w.delta_D<-.0001)
    increased=w.delta_total_fixed>.0001
    stat.append(dict(case=t,scope=scope,n=len(w),same_site=int((w.peak_moved==0).sum()),down_G_and_D=int(reduced.sum()),up_fixed=int(increased.sum()),
       down_both_up_total_fixed=int((reduced & increased).sum()),larger_cosine=int((w.cos_B>w.cos_A).sum()),up_region=int((w.delta_peak>.0001).sum())))
  if t in ['C96_WE','G324_E','G324_WE','G324_W']:
   mat={}
   if t.startswith("G324"):
    import io
    inp0=root/'I8R/NEW21_pilot_20261226/operating_20261226/run.inp'
    for model,p in [(a,inp0),(b,inp)]:
     chunk=p.read_bytes().split(b'*Part, name=SSEG_01\n')[1].split(b'*Element,')[1].split(b'\n',1)[1].split(b'*')[0]
     zz=np.loadtxt(io.BytesIO(chunk),delimiter=',',dtype=int)
     assert np.array_equal(zz[:,0],np.arange(1,len(zz)+1))
     if hasattr(model,'S_cn'):assert np.array_equal(model.S_cn,zz[:,1:])
     model.S_cn=zz[:,1:]
   else:
    assert t=='C96_WE'
    for model,name in [(a,'C96A'),(b,'C96B')]:model.S_cn=np.load(name+'_data/base.npz')['S_cn']
   for part in ['C','F','S']:
    c,f=(sigma(o,part,peaki)for o in (a,b))
    delta=(principal(f)[:,2]-principal(c)[:,2]) if part=='C' else (vm(f)-vm(c))
    mat[part]=delta
    assert np.array_equal(getattr(a,part+'_cn'),getattr(b,part+'_cn'))
    mat[part+'_conn']=getattr(a,part+'_cn')
    if part=='F':
     el=zones(a)['outer']
     assert abs(delta[el[vm(c[el]).argmax()]]-peaks[-1]['delta_total_fixed'])<1e-8
    metadata.append(dict(case=t,frame=peaki,part=part,n=len(delta),min_MPa=float(delta.min()),max_MPa=float(delta.max())))
   np.savez_compressed(t+'_delta.npz',frame=peaki,time=peaks[-1]['time'],**mat)
  print(t,peaki,[round(float(peaks[-1][k]),5) for k in ['delta_G','delta_D','delta_total_fixed','cos_A','cos_B','cross_term','orient_term','product_term']])
 csvout('interaction_peaks',peaks);csvout('interaction_all',allrows);csvout('interaction_tensors',ten)
 csvout('interaction_counts',stat);csvout('delta_fields',metadata)
if __name__=='__main__':run(P('..').resolve())
