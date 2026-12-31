"""Independent continuous check of V32 time-block comparisons. Python 3.12 and NumPy.
Only the registered archive is read. The 1% claim is conditional on its frontier truncation.
Outputs refer to the stored points, time bases and initial state only, not unobserved fields.
"""
from pathlib import Path
import numpy as np, csv, math, json, sys
from collections import Counter,defaultdict
from functools import lru_cache
ROOT=Path(sys.argv[1] if len(sys.argv)>1 else 'source_v32')
F=ROOT/'inputs'
def read(filename):
 with (ROOT/'results'/(filename+'.csv')).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def fields(x):return set(map(int,x.split()))
R0=5/16; SPAN=1-R0; TARGET=0.99**2; SLACK=1.e-10
def roots(a,b,c):
 # Both real roots, including the linear case. Retain only the open unit interval.
 a,b,c=np.broadcast_arrays(a,b,c);delta=b*b-4*a*c
 t=-0.5*(b+np.copysign(np.sqrt(np.maximum(delta,0)),b))
 with np.errstate(invalid='ignore',divide='ignore'):
  v=np.array([t/a,c/t])
 valid=(v>0)&(v<1)&(delta>=0)
 return v,valid
def horner(q,s):
 return q[...,0]+s*(q[...,1]+s*q[...,2])
def cuts(q):
 # Subdivide by all intersections of retained candidates. Merge adjacent cells
 # whenever the polynomial attaining the upper envelope is identical.
 if len(q)==1:return [(0.,1.,q[0])]
 i,j=np.triu_indices(len(q),1)
 t,ok=roots(*(q[i]-q[j]).T[::-1])
 edges=np.unique(np.r_[0.,t[ok],1.])
 if len(edges)==2:return [(0.,1.,q[horner(q,0.5).argmax()])]
 mid=(edges[:-1]+edges[1:])/2
 win=horner(q,mid[:,None]).argmax(1)
 changes=np.flatnonzero(np.diff(win))+1
 pts=np.r_[0,changes,len(win)]
 return [(edges[i],edges[j],q[win[i]]) for i,j in zip(pts[:-1],pts[1:])]
def worst(q,blocks,chosen):
 # max(full_sq/chosen_sq), found at a boundary or a stationary point of
 # one of the fractional quadratics. Works without a full-archive envelope.
 kept=q[np.isin(blocks,list(chosen))]
 if not len(kept):return (1.,0.)
 best,point=1.,0.
 c,b,a=q.T
 for lo,hi,d in cuts(kept):
  dc,db,da=d
  vals,valid=roots(a*db-b*da,2*(a*dc-c*da),b*dc-c*db)
  for x in (lo,hi):
   ratio=horner(q,x).max()/horner(d,x)
   if ratio>best:best,point=ratio,x
  for z,v in zip(vals,valid):
   use=v&(z>lo)&(z<hi)
   if not use.any():continue
   x=z[use];rate=horner(q[use],x)/horner(d,x);j=rate.argmax()
   if rate[j]>best:best,point=rate[j],x[j]
 return (1.-1./math.sqrt(best),float(point))
def eligible(q,blocks,x):
 value=horner(q,x)
 return frozenset(int(i) for i in blocks[value >= TARGET*value.max()-2.e-13])
def moment(w,e):
 # Recover three coefficients from independent endpoint and centre evaluations.
 def y(x):return np.sum(np.square(w+(R0+SPAN*x)*e),axis=1)
 l,m,h=y(0.),y(.5),y(1.)
 a=2*(l+h-2*m)
 return np.column_stack((l,h-l-a,a))/max(l.max(),h.max())
def minimum(hits):
 # Exact hitting set for finite counterexamples using recursion on smallest
 # requirement. Subsumed requirements are removed, identical coverage merged.
 masks=[]
 for x in sorted(set(hits),key=lambda z:(len(z),sorted(z))):
  if not any(y<=x for y in masks):masks.append(x)
 @lru_cache(None)
 def smallest(active):
  if not active:return ()
  options={}
  for v in sorted(masks[active[0]]):
   remainder=tuple(i for i in active if v not in masks[i])
   options.setdefault(remainder,v)
  sets=[tuple(sorted((v,)+smallest(rem))) for rem,v in options.items()]
  return min(sets,key=lambda x:(len(x),x))
 return set(smallest(tuple(range(len(masks)))))
def feasible(channels,chosen):
 return {k:worst(*pair,chosen) for k,pair in channels.items()}
def add_min(channels,locked,initial):
 # Solve finite subproblems, then separate on the entire interval using worst().
 # Equality of the finite lower bound and continuously feasible count proves
 # minimality to the reported floating-point tolerance.
 h=[(k,x,mask) for k,x,mask in initial if not (mask&locked)]
 for step in range(200):
  more=minimum([v[2] for v in h])
  select=locked|more
  errors=feasible(channels,select)
  added=[]
  for k,(err,x) in errors.items():
   if err>0.01+SLACK:
    mask=eligible(*channels[k],x)
    assert mask and not mask&select,(k,x,err)
    added.append((k,x,mask))
  if not added:return more,max(e[0] for e in errors.values()),h,step+1
  h.extend(added)
 raise ValueError('counterexample loop did not finish')
def textset(a):return ' '.join(map(str,sorted(a)))
def main():
 cases=read('mixed_blocks');base={r['case']:r for r in read('joint')}
 assert len(cases)==len({r['case'] for r in cases})==len(base)==630
 witnesses=defaultdict(list)
 for w in read('mixed_witness'):
  if int(w['disjoint']):witnesses[w['case']].append(w)
 with np.load(F/'moments.npz') as m:mom={k:m[k] for k in m.files}
 fine=np.load(F/'stress_frontier.npz');coarse=np.load(F/'stress_coarse.npz')
 out=[];constraints=[]
 for no,row in enumerate(cases):
  key=row['case'];name,eq,deg,start=key.split('_')
  v=mom[eq]*(1 if deg=='000' else -1)
  j=(int(start)-30)*4;u=mom[name][j:j+len(v)];assert len(u)==len(v)==int(row['n_coarse'])
  channels={k:(moment(u[:,i],v[:,i]),np.arange(len(v))) for i,k in enumerate(['C31','FL','S01'])}
  extra={}
  for data,bank,prefix in [(fine,channels,''),(coarse,extra,'c_')]:
   for zone in ('inner','outer'):
    z=data[key+'_'+zone];meta=data[key+'_'+zone+'_info']
    assert meta[1]<-1.e-10 and meta[0]>0
    assert np.all(z[:,0]==z[:,1]//(48 if prefix else 240))
    bank[prefix+zone]=(z[:,2:],z[:,0].astype(int))
  joint=fields(row['picked']);old=fields(base[key]['frames_joint'])
  assert len(joint)==int(row['n_opt']) and len(old)==int(row['n_coarse_joint'])
  # A separate, reproducible lower bound in the given sample universe.
  used=set();requirements=[]
  for w in witnesses[key]:
   k=w['channel'];x=(float(w['r'])-R0)/SPAN
   assert -1e-10<=x<=1.+1e-10
   mask=eligible(*channels[k],x)
   assert mask==fields(w['eligible']),(key,k,x,mask,fields(w['eligible']))
   assert not mask&used and len(mask&joint)==1
   used.update(mask);requirements.append((k,x,mask))
  assert len(joint)==len(requirements)
  err=feasible(channels,joint);prior=feasible(channels,old)
  assert max(e[0] for e in err.values())<=.01+SLACK
  jmax=max(e[0] for e in err.values())*100
  omax=max(e[0] for e in prior.values())*100
  pub=max(float(row['joint_moment_loss']),float(row['joint_local_loss']))
  assert abs(jmax-pub)<1e-6,(key,jmax,pub)
  assert abs(omax-max(float(row['point_as_blocks_loss']),float(base[key]['joint_M_pct'])))<1e-6,(key,omax,row['point_as_blocks_loss'])
  assert abs(max(prior[k][0] for k in ('inner','outer'))*100-float(row['point_as_blocks_loss']))<1e-6
  oldextra=feasible(extra,old);assert max(e[0] for e in oldextra.values())<=.01+SLACK
  # Lock every previously chosen block, then allow the best possible additions.
  plus,loss,cutsA,_=add_min(channels,old,requirements)
  # New, deliberately stricter comparison: keep the stand-alone sampled
  # stress peaks AND the within-block fine peaks. This is not a design rule.
  extended={**channels,**extra}
  if max(e[0] for e in feasible(extra,joint).values())<=.01+SLACK:
   both,errboth,cutsB=joint,jmax/100,requirements
  else:both,errboth,cutsB,_=add_min(extended,set(),requirements)
  for test,c in [('keep',cutsA),('both',cutsB)]:
   for k,x,m in c:constraints.append((key,test,k,format(x,'.17g'),textset(m)))
  assert len(joint)<=len(both)<=len(old)+len(plus)
  info=max(prior,key=lambda k:prior[k][0]);s=prior[info][1]
  out.append([key,int(row['speed']),len(v),len(old),len(joint),len(plus),len(both),omax,jmax,loss*100,errboth*100,info,R0+SPAN*s,textset(old),textset(joint),textset(plus),textset(both)])
  if no%60==0:print(no,key,flush=True)
 with open('intervals.csv','w',encoding='utf-8',newline='') as f:
  w=csv.writer(f,lineterminator='\n')
  w.writerow('case speed n old joint add_locked both old_pct joint_pct locked_pct both_pct worst_channel r_old old_ids joint_ids extra_ids both_ids'.split());w.writerows(out)
 with open('requirements.csv','w',encoding='utf-8',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow('case strategy channel normalized_coordinate eligible_ids'.split());w.writerows(constraints)
 print('all checked',len(out),len(constraints))
if __name__=='__main__':main()
