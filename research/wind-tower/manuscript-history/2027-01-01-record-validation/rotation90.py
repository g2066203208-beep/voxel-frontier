"""Two first bending modes identify a 2-by-2 linear map. No response coefficients
are trained on the evaluation histories. Keep all response signs (global X, Z).
The time of peak moment is not a replacement for direct pointwise stress search.
"""
from synchronous90 import *
norm=np.linalg.norm
def mapping(c):
 z=np.load(c+'_operators.npz');g=np.load(c+'_extract/geom.npz')
 assert list(g['ring_tags'][60:62])==['R46_31_L','R46_31_U']
 assert np.allclose(g['ring_h'][60:62],[109.2,112.0])
 theta=g['R'][:,61].astype(float)-g['R'][:,60].astype(float)
 u=z['U'][:,-1];m=z['M'][:,146,1:]
 assert u.shape==theta.shape==m.shape==(90,2)
 coef=lambda x:np.linalg.solve(x[:2],m[:2])
 maps={n:coef(a) for n,a in [('C',theta),('U',u)]}
 out=[]
 for n,a in [('C',theta),('U',u)]:
  K=maps[n];assert norm(a[:2]@K-m[:2])<1.e-13
  out.append(dict(input=n,cond=np.linalg.cond(a[:2]),k11=K[0,0],k12=K[0,1],k21=K[1,0],k22=K[1,1],mode1_Hz=g['EIGFREQ'][0],mode2_Hz=g['EIGFREQ'][1]))
 csvout(c+'_coefficients.csv',out)
 return maps,theta,u,m
def check(c,gps):
 model=Target(c);pool=Inputs([c],False);K0=mapping('A90')[0] if c!='A90' else None
 K,theta,u,m=mapping(c)
 if K0 is None:K0=K
 mats=[theta@K0['C'],u@K0['U'],theta@K['C'],u@K['U'],theta,u,m]
 op=np.hstack(mats).T
 names=['ring_fixed','top_fixed','ring_own','top_own','ring_time','top_time','M_time']
 bases=[max(sp.base[idx]) for sp,idx in [model.sets[n] for n in targets]]
 seeds=[idx[np.argsort(-sp.base[idx])[:24]]for sp,idx in [model.sets[n]for n in targets]]
 for gp in gps:
  st=time.perf_counter();rows=[]
  previous={(r['key'],r['trigger']):r for r in readcsv(c+'_'+gp+'_triggers.csv')}
  for key in keys(gp):
   inp=definition(key)
   if inp['category'] not in ('E','W','WE')or(inp['category']=='E'and inp['deg']!=8):continue
   d,ground=pool.get(inp);q=d[c][0];tt,peak=selection(c,key)
   a=(op@q).reshape(len(names),2,-1);M=a[-1]
   curve=norm(a,axis=1);ticks=curve.argmax(1);act=ticks[-1];topM=curve[-1,act]
   assert act==tt[labels.index('MF')]and ticks[-2]==tt[0]
   t,order=np.unique(ticks,return_inverse=True);xs=np.ascontiguousarray(q[:,t].T)
   strength=[]
   for i,n in enumerate(targets):
    sp,idx=model.sets[n]
    lo=values(sp,np.unique(np.r_[int(peak[i,2]),seeds[i]]),xs)
    hi=sp.base[idx]+sp.c[idx]@np.max(abs(xs),axis=0)
    sel=idx[hi+GUARD>=lo.min()]
    val=values(sp,sel,xs)
    assert np.all(val<=peak[i,0]+3.e-6)
    strength.append(val[order])
   Z=np.stack(strength,axis=1)
   assert all(abs(Z[j,i]-float(previous[key,lab][n+'_MPa']))<3e-6 for j,lab in [(-1,'MF'),(-2,'topU')]for i,n in enumerate(targets))
   for w,(name,ti)in enumerate(zip(names,ticks)):
    row=dict(model=c,key=key,category=inp['category'],wind=inp['wind'],eq=inp['eq'],record=inp['record'],deg=inp['deg'],event=inp['event'],shift=inp['shift_s'],indicator=name,
       M_MNm=topM,t_M_s=act*.005+inp['start_s'],t_s=ti*.005+inp['start_s'],lag_s=(ti-act)*.005,M_seen_MNm=curve[-1,ti],loss_pct=100*(1-curve[-1,ti]/topM))
    if w<4:
     row.update(M_est_MNm=curve[w,ti],amplitude_error_pct=100*(curve[w,ti]/topM-1),vector_l2_pct=100*norm(a[w]-M)/norm(M),
       normed_max_diff_pct=100*norm(a[w]-M,axis=0).max()/topM)
    else:row.update(M_est_MNm='',amplitude_error_pct='',vector_l2_pct='',normed_max_diff_pct='')
    for i,n in enumerate(targets):
     le=peak[i,0]-Z[w,i]
     row[n+'_read_MPa']=Z[w,i];row[n+'_loss_MPa']=le;row[n+'_loss_pct']=100*le/peak[i,0]
     row[n+'_loss_rise_pct']=100*le/(peak[i,0]-bases[i])if peak[i,0]-bases[i]>1e-4 else ''
    row['four_within_1pct']=int(np.min(Z[w]/peak[:,0])>=.99)
    row['four_rise_within_1pct']=int(np.all(Z[w]-bases>=.99*(peak[:,0]-bases)))if np.min(peak[:,0]-bases)>1e-4 else ''
    rows.append(row)
  assert len(rows)==len(names)*(21 if gp=='E' else 127)
  csvout(c+'_'+gp+'_rotation.csv',rows)
  print(c,gp,len(rows)//len(names),round(time.perf_counter()-st,1),flush=True)
if __name__=='__main__':check(sys.argv[1],sys.argv[2:])
