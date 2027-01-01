"""Read precomputed sweep. Works offline with only numpy, standard library and CSV/NPZ.
Run here: python check.py. No Abaqus, network or ground-motion files needed.
"""
import csv,sys,math,json
from pathlib import Path as P
import numpy as np
root=P(__file__).resolve().parent
def load(name):
 with (root/name).open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def save(name,rows):
 with (root/name).open('w',newline='',encoding='utf8')as f:
  w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def num(a,k):return np.array([float(v[k])for v in a])
def lab(a,k):return np.array([v[k]for v in a])
def d(x,k):return float(x[k])
def stat(mod,rule,group,ix,z,nm,q):
 i=np.flatnonzero(ix);v=z[i,0];a=np.abs(v);r=z[i,1];l=z[i,2]
 im=i[a.argmax()];u=num([q[j]for j in i],'U_signed_pct')
 return dict(model=mod,rule=rule,group=group,n=len(a),mean_abs=np.mean(a),median_abs=np.median(a),p95_abs=np.percentile(a,95),max_abs=np.max(a),worst=nm[im],signed_worst=z[im,0],under_1=int((v>1).sum()),over_1=int((v< -1).sum()),outside_1=int((a>1).sum()),outside_5=int((a>5).sum()),median_L2_pct=np.median(r),p95_L2_pct=np.percentile(r,95),max_L2_pct=r.max(),median_loss_pct=np.median(l),max_loss_pct=l.max(),loss_gt_1=int((l>1).sum()),max_U_abs_pct=np.abs(u).max())
def run(mod):
 sch=load(mod+'_ranking.csv');modes=load(mod+'_modes.csv');cases=load(mod+'_windows.csv');fixed=load(mod+'_fixed.csv')
 data=np.load(root/(mod+'_sweep.npz'))
 z=data['stats'];keys=data['keys'];rules=data['rules'].tolist()
 assert rules==['frequency','mass','section'] and len(cases)==402 and z.shape==(402,3,61,4)
 assert np.array_equal(keys,lab(cases,'key')) and len(set(keys))==402
 norm=(num(cases,'ref_abs_error').max(),num(cases,'ref_abs_error30').max(),num(cases,'U_abs_error').max())
 assert max(norm)<2.e-6
 cat=lab(cases,'kind');wind=lab(cases,'wind');event=lab(cases,'event');w=cat=='W';e=cat=='E';c=cat=='WE'
 assert (sum(w),sum(e),sum(c))==(3,21,378)and len(set(event[c]))==14
 groups={'W':w,'E':e,'WE':c,**{v:c&(wind==v)for v in ('W11','W25','W50')}}
 f=num(modes,'f_Hz');m=np.stack([num(modes,y)for y in ('M1','M2')],axis=1);a=np.stack([num(modes,y)for y in ('PF1','PF3')],axis=1)
 g=num(modes,'omega_squared');mass=num(modes,'effective_mass_xz')
 blocks=[]
 for i in range(30,90):
  if i>30 and f[i]-f[i-1]<=f[i-1]*1.e-5:blocks[-1].append(i)
  else:blocks.append([i])
 held=[]
 for jr,rule in enumerate(rules):
  rank=[r for r in sch if r['rule']==rule]
  order=[]
  for b in blocks:
   G=sum(np.outer(m[i],a[i])/g[i]for i in b);score={'frequency':-f[b[0]],'mass':mass[b].sum(),'section':np.sqrt(np.sum(G*G))}[rule];order.append((-score,b))
  ordered=[b for _,b in sorted(order)]
  assert ordered==[[int(i)-1 for i in r['modes'].split()]for r in rank]
  masks=np.zeros(61,bool);masks[0]=True
  for k in rank:masks[int(k['count'])-30]=1
  assert masks[2]and np.isfinite(z[:,jr,masks]).all() and np.isnan(z[:,jr,~masks]).all()
  assert abs(z[:,jr,-1,:3]).max()<1.e-8
  good=np.where(masks)[0];aa=z[:,jr]
  for gr,ix in groups.items():
   r=aa[ix];vh=np.abs(r[:,good,0])
   for idx,j in enumerate(good):
    vs=vh[:,idx]
    curves.append(dict(model=mod,rule=rule,group=gr,k=30+j,n=len(vs),median_abs=np.median(vs),p95_abs=np.percentile(vs,95),max_abs=vs.max(),outside_1=(vs>1).sum(),outside_5=(vs>5).sum(),median_L2=np.median(r[:,j,1]),max_L2=r[:,j,1].max(),max_loss=r[:,j,2].max()))
  for tol in (1,5):
   tr=np.max(np.abs(aa[~c,:,0][:,good]),axis=0)
   te=np.max(np.abs(aa[c,:,0][:,good]),axis=0)
   for approach in ['first','sustained']:
    # A later prefix can cross the line again.
    def pick(v):
     cand=v if approach=='first'else np.maximum.accumulate(v[::-1])[::-1]
     return np.flatnonzero(cand<=tol)[0]
    b0=pick(tr);j=good[b0];ev=np.abs(aa[c,j,0]);im=np.argmax(ev)
    target.append(dict(model=mod,rule=rule,tolerance_pct=tol,choice=approach,training_k=30+j,training_max_pct=tr[b0],training_above_later=(tr[b0+1:]>tol).sum(),combined_above=(ev>tol).sum(),combined_max_pct=ev.max(),worst_key=keys[c][im],combined_median_L2=np.median(aa[c,j,1]),combined_max_L2=aa[c,j,1].max(),combined_max_loss=aa[c,j,2].max(),combined_descriptive_k=30+good[pick(te)],all_descriptive_k=30+good[pick(np.maximum(tr,te))]))
 ref={}
 for rule in ['first30']+rules:
  q=[f for f in fixed if f['rule']==rule];assert np.array_equal(lab(q,'key'),keys)
  ir=rules.index(rule)if rule!='first30'else 0
  s=z[:,ir,0 if rule=='first30'else 2]
  pk=num(q,'p90');amp=num(q,'pred_peak');proj=num(q,'at_true_peak_pred_projection')
  assert max(abs(s[:,0]-100*(pk-amp)/pk))<1.e-8
  assert max(abs(s[:,1]-num(q,'L2_pct')))<1.e-8
  assert max(abs(s[:,2]-100*(1-num(q,'at_reduced_peak90')/pk)))<1.e-8
  assert max(abs(s[:,3]*.005+num(q,'shift_s')-num(q,'pred_t_s')))<1.e-7
  assert min(amp-proj)>-1.e-7 and max(abs(num(q,'remaining_projection')-num(q,'timing_direction_gap')-(pk-amp)))<1e-8
  assert max(abs(pk-np.hypot(num(q,'Mx90'),num(q,'Mz90'))))<1.e-7
  assert max(abs(proj-(num(q,'Mx90')*num(q,'Mx_pred_at90')+num(q,'Mz90')*num(q,'Mz_pred_at90'))/pk))<1.e-7
  for gr,ix in groups.items():stats.append(stat(mod,rule,gr,ix,s,keys,q))
  for evt in sorted(set(event[c])):events.append(stat(mod,rule,evt,c&(event==evt),s,keys,q))
  ref[rule]=s
 for alt in ['frequency','mass','first30']:
  for gr,ix in groups.items():
   for k,field in enumerate(['peak_abs','L2','missed']):
    x=abs(ref[alt][:,k]);y=abs(ref['section'][:,k]);delta=y-x
    subset=delta[ix];j=np.flatnonzero(ix)
    pair.append(dict(model=mod,vs=alt,group=gr,metric=field,n=len(j),improved=int((subset< -1e-8).sum()),worse=int((subset>1e-8).sum()),same=int((abs(subset)<=1e-8).sum()),median_change_pp=np.median(subset),max_improvement_pp=-subset.min(),improvement_case=keys[j[subset.argmin()]],max_regression_pp=subset.max(),regression_case=keys[j[subset.argmax()]]))
 print(mod,'verified',z.shape,'max differences',norm,flush=True)
stats=[];events=[];pair=[];target=[];curves=[]
if __name__=='__main__':
 chosen=sys.argv[1:]or ['A90','B90','S90','T90']
 for code in chosen:run(code)
 for n,r in [('performance',stats),('events',events),('pair',pair),('transfer',target),('curves',curves)]:save(n+'.csv',r)
 for r in stats:
  if r['model']=='A90'and r['group']=='WE':print(r['rule'],*[round(r[k],4)for k in ('median_abs','p95_abs','max_abs','outside_1','outside_5','median_L2_pct','max_loss_pct')],r['worst'])
