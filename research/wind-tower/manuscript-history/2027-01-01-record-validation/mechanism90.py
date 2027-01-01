"""Why do displacement and the four stress peaks separate?
Decompose one retained 90-mode solution, with identical history and time grid.
U, M are signed horizontal vectors. Sides use a supporting linear functional of
the stress at the controlling point. No additional assumption of independence.
"""
from synchronous90 import *
from functools import lru_cache
blocks={'bending':slice(0,2),'intermediate':slice(2,30),'higher':slice(30,90)}
zones=dict(S='S01',Ct='C31',Fi='F',Fo='F')
def project(x,k):
 # A member of the subdifferential in the six-component 11 22 33 12 13 23 order.
 if k=='Ct':
  a,b,c,d,e,f=x
  lam,V=np.linalg.eigh([[a,d,e],[d,b,f],[e,f,c]])
  l,m,n=V[:,-1]
  p=np.array([l*l,m*m,n*n,2*l*m,2*l*n,2*m*n])
  gap=lam[-1]-lam[-2]
 else:
  p=x.copy();p[:3]-=p[:3].mean();p[3:]*=2
  p*=1.5/vm(x);gap=float('nan')
 assert abs(p@x-measure(x,int(k=='Ct')))<2e-7
 return p,gap
def process(code,gps):
 ops=dict(np.load(code+'_operators.npz'))
 d,g,ns,S=fields(code)
 pool=Inputs([code],False)
 @lru_cache(maxsize=10000)
 def operator(segment,ip):
  idx=ns[segment]['start']+ip
  assert idx<ns[segment]['stop']
  return g['Gravity'][idx].astype(float)*1e-6,S[:,idx].astype(float)*1e-6
 st=time.perf_counter()
 V={'topU':ops['U'][:,-1],'MF':ops['M'][:,146,1:],'MC':ops['M'][:,123,1:],'MS':ops['M'][:,130,1:],'Mlow':ops['M'][:,0,1:]}
 C=np.concatenate(list(V.values()),axis=1)
 # Static ratios only characterise the modal shapes, not response contributions.
 shape=[]
 for i in range(90):
  w=dict(mode=i+1,f_Hz=g['EIGFREQ'][i],EMx_kg=g['EM1'][i],EMz_kg=g['EM3'][i])
  for n,v in V.items():
   w[n+'_x']=v[i,0];w[n+'_z']=v[i,1];w[n+'_norm']=np.linalg.norm(v[i])
  shape.append(w)
 csvout(code+'_modal_transfer.csv',shape)
 for gp in gps:
  pref=code+'_'+gp
  by={(r['key'],r['trigger']):r for r in readcsv(pref+'_triggers.csv')}
  stress=[];vectors=[];modes=[];traces=[]
  for seq,key in enumerate(keys(gp)):
   meta=definition(key);args,_=pool.get(meta);Q=args[code][0]
   with np.load(P(code+'_history')/(key+'.npz'))as data:
    exact=dict(topU=data['U'][-1],MF=data['M'][146],MC=data['M'][123],MS=data['M'][130],Mlow=data['M'][0])
    pk=data['local'][[kmain.index(k)for k in targets],2,:]
   R=np.stack([(C[s].T@Q[s]).reshape(-1,2,Q.shape[1])for s in blocks.values()])
   total=R.sum(0);norm=np.linalg.norm(total,axis=1)
   indices={n:int(r[1])for n,r in exact.items()}
   rid=dict(model=code,key=key,category=meta['category'],event=meta['event'],record=meta['record'],deg=meta['deg'],wind=meta['wind'],shift_s=meta['shift_s'])
   for j,n in enumerate(V):
    tk=indices[n];den=norm[j,tk];n2=np.square(total[j]).sum()
    assert abs(den-exact[n][0])<1.e-7 and abs(den-norm[j].max())<1.e-7
    gain=total[j,:,tk]/den
    a=np.einsum('ar,r->a',R[:,j,:,tk],gain)
    b=np.einsum('art,rt->a',R[:,j],total[j])/n2
    assert abs(a.sum()-den)<1e-7 and abs(b.sum()-1)<1e-7
    main=np.linalg.norm(R[0,j],axis=0)
    past=np.linalg.norm(R[0,j]+R[1,j],axis=0)
    row=dict(**rid,metric=n,t_s=meta['start_s']+.005*tk,value=den,at_top=norm[j,indices['topU']],at_MF=norm[j,indices['MF']],peak_pair=main.max(),peak_30=past.max(),rms_rel_pair=np.sqrt(np.square(R[0,j]-total[j]).sum()/n2),rms_rel_30=np.sqrt(np.square(R[2,j]).sum()/n2))
    for l,z in enumerate(blocks):
     row['at_peak_'+z]=a[l];row['fraction_'+z]=a[l]/den
     row['projection_'+z]=b[l]
    vectors.append(row)
    # Signed single-mode values retained for tracing a group contribution.
    if n in ['topU','MF']:
     modes.append(dict(**rid,metric=n,**{'m%d'%(ii+1):v for ii,v in enumerate((V[n]@gain)*Q[:,tk]/den)}))
   for j,k in enumerate(targets):
    y,t,ip=pk[j];t=int(t);ip=int(ip)
    G,L=operator(zones[k],ip)
    sig=G+Q[:,t]@L
    p,eig=project(sig,k);mode=L@p
    assert abs(y-sig@p)<3.e-6
    for n in ('topU','MF'):
     src=by[key,n];t0=indices[n];assert t0==int(src['tick'])
     base=G+Q[:,t0]@L;at=measure(base,int(k=='Ct'))
     group=float(src[k+'_MPa'])
     orient=at-p@base;move=group-at
     assert min(orient,move)>-3.e-6
     dz=Q[:,t]-Q[:,t0];diff=mode*dz
     loss=y-group
     assert abs(diff.sum()-orient-move-loss)<3.e-6
     r=dict(**rid,metric=k,trigger=n,peak=y,ip0=ip,eigengap=eig,t_s=meta['start_s']+.005*t,t0_s=meta['start_s']+.005*t0,lag_s=.005*(t-t0),
       same_ip=at,regional=group,peak_deficit=loss,fraction_deficit=loss/y,direction_correction=orient,space_correction=move,
       fixed_projection_loss=diff.sum(),initial_projection=G@p)
     for label,sl in blocks.items():
      r['gain_'+label]=diff[sl].sum()
      r['peak_'+label]=mode[sl]@Q[sl,t]
     assert abs(r['initial_projection']+sum(r['peak_'+label] for label in blocks)-y)<3e-6
     stress.append(r)
   if key in ('E_8R02','E_8R06','W25_30_7D07'):
    lo=min(int(min(pk[:,1])),indices['topU'],indices['MF']);hi=max(int(max(pk[:,1])),indices['topU'],indices['MF'])
    for p in range(max(0,lo-200),min(hi+201,Q.shape[1])):
     rec=dict(key=key,t_s=meta['start_s']+p*.005)
     for j,n in enumerate(['topU','MF']):
      tk=indices[n];unit=total[j,:,tk]/norm[j,tk]
      rec[n]=norm[j,p];rec[n+'_bending_norm']=np.linalg.norm(R[0,j,:,p])
      for b,k in enumerate(blocks):rec[n+'_'+k]=R[b,j,:,p]@unit
     traces.append(rec)
   if seq%20==0:print(pref,seq,key,round(time.perf_counter()-st,2),flush=True)
  for lab,L in [('vector_split',vectors),('stress_split',stress),('mode_split',modes),('modal_curves',traces)]:
   if len(L):csvout(pref+'_'+lab+'.csv',L)
  print(pref,len(vectors),len(stress),'completed',flush=True)
if __name__=='__main__':process(sys.argv[1],sys.argv[2:])
