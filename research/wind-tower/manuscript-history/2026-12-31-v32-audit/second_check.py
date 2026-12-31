"""Independent of independent_time.py. Rebuilds required sets, checks minimum via mask DP,
verifies continuum upper bounds by adaptive sufficient tests on whole subintervals.
Reads the same archived quadratic frontiers, no extrapolation outside them.
"""
import csv,sys,json
import numpy as np
from pathlib import Path
from collections import defaultdict,Counter
P=Path(sys.argv[1] if len(sys.argv)>1 else 'source_v32')
def rows(name):return list(csv.DictReader(open(name,encoding='utf-8-sig')))
def ids(x):return set(map(int,x.split()))
def dp_minimum(masks):
 # Forward reachability on satisfied constraints, not a hitting-set recursion.
 inc=defaultdict(int)
 for j,ms in enumerate(masks):
  assert ms
  for b in ms:inc[b]|=1<<j
 allbits=(1<<len(masks))-1
 visited={0}
 for k in range(len(masks)+1):
  if allbits in visited:return k
  visited|={v|m for v in visited for m in set(inc.values())}
 raise RuntimeError
def qval(q,x):return q[:,0]+q[:,1]*x+q[:,2]*x*x
def proof(quad,ids0,choice):
 # For any fixed selected curve h and competing full candidate f it suffices
 # that max(0.9801*f-h) <= 0. The maximum of a quadratic is at an endpoint
 # or at an interior vertex. If h changes on the interval, subdivide as needed.
 small=quad[np.isin(ids0,list(choice))]
 assert len(small)
 stack=[(0.,1.,0)];n=0;top=-1e300
 while stack:
  l,r,level=stack.pop()
  h=small[qval(small,(l+r)*.5).argmax()]
  y=.9801*quad-h
  cap=max(qval(y,l).max(),qval(y,r).max())
  v=y[(y[:,2]<0)&(y[:,1]+2*y[:,2]*l>0)&(y[:,1]+2*y[:,2]*r<0)]
  if len(v):
   cap=max(cap,(v[:,0]-.25*v[:,1]**2/v[:,2]).max())
  if cap<=0:n+=1;top=max(top,float(cap))
  else:
   assert level<45
   mid=(l+r)/2;stack.extend([(l,mid,level+1),(mid,r,level+1)])
 return n,top
def main():
 cert=defaultdict(list)
 for v in rows('requirements.csv'):cert[v['case'],v['strategy']].append((v['channel'],float(v['normalized_coordinate']),ids(v['eligible_ids'])))
 for v in rows(P/'results/mixed_witness.csv'):
  if int(v['disjoint']):cert[v['case'],'joint'].append((v['channel'],(16*float(v['r'])-5)/11,ids(v['eligible'])))
 with np.load(P/'inputs/moments.npz') as m:mom={k:m[k] for k in m.files}
 fine=np.load(P/'inputs/stress_frontier.npz');coarse=np.load(P/'inputs/stress_coarse.npz')
 cases=rows('intervals.csv');assert len({x['case'] for x in cases})==len(cases)==630
 stats=[]
 for row in cases:
  key=row['case'];wind,quake,ang,t0=key.split('_');start=(int(t0)-30)*4
  x=mom[quake]*(1 if int(ang)==0 else -1);u=mom[wind][start:start+len(x)]+5*x/16;v=11*x/16
  coeff=np.stack(((u*u).sum(2),2*(u*v).sum(2),(v*v).sum(2)),axis=2)
  chan={}
  for i,k in enumerate(['C31','FL','S01']):
   q=coeff[:,i,:];chan[k]=(q/np.max(np.abs(q)),np.arange(len(q)))
  for nf,z in (('',fine),('c_',coarse)):
   for region in ('inner','outer'):
    a=z[key+'_'+region]
    chan[nf+region]=(a[:,2:],a[:,0].astype(int))
  for run,sel in [('joint','joint_ids'),('keep','extra_ids'),('both','both_ids')]:
   held=ids(row['old_ids']) if run=='keep' else set()
   extra=ids(row[sel])
   assert not held&extra
   tested=[]
   for k,s,mask in cert[key,run]:
    assert 0<=s<=1
    q,b=chan[k];f=qval(q,s)
    new=set(b[f>=f.max()*.9801-2e-13])
    assert new==mask and not held&new and extra&new
    tested.append(new)
   n=dp_minimum(tested)
   assert n==len(extra)
   items=[proof(*args,extra|held) for name,args in chan.items() if run=='both' or not name.startswith('c_')]
   stats.append([key,run,len(held),len(tested),n,len(held|extra),sum(t[0] for t in items),max(t[1] for t in items)])
 with open('second_check.csv','w',newline='',encoding='utf-8') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow('case mode locked constraints dp_lower total verified_cells max_normalized_gap'.split());w.writerows(stats)
 print(len(stats),'audits',sum(s[-2] for s in stats),'cells, largest gap',max(s[-1] for s in stats))
 for m in ('joint','keep','both'):print(m,sum(t[5] for t in stats if t[1]==m))
if __name__=='__main__':main()
