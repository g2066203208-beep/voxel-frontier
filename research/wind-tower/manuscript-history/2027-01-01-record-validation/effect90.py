"""Separate change at the reference integration point and time, a change of
controlling integration point, and time migration. Use the same geometry only
for the common flange. All times and natural-coordinate indices come from
the original design. Every extrema query is checked against the stored maxima.
"""
from batch90 import *
from sections90 import stress_positions,midpoints
import pandas as pd
def dot(x,y):
 # 3/2 dev(x):dev(y), Abaqus order 11 22 33 12 13 23
 a=x.copy();b=y.copy()
 for t in (a,b):t[...,:3]-=t[...,:3].mean(-1,keepdims=True)
 return 1.5*np.sum(a*b*np.array([1,1,1,2,2,2]),axis=-1)
def decomp(g,h,d,e):
 # g/h = gravity equilibrium for A/B, d/e = signed modal increment
 G,H,D,E,A,B=[vm(u) for u in (g,h,d,e,g+d,h+e)]
 assert A+B>1.e-8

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
 else:orient=np.nan;product=np.nan
 return dict(G_A=G,G_B=H,D_A=D,D_B=E,total_A=A,total_B_fixed=B,delta_G=H-G,delta_D=E-D,
    cos_A=c0,cos_B=c1,grav_term=gterm,dyn_term=dterm,cross_term=cross,
    orient_term=orient,product_term=product,delta_total_fixed=B-A)

design=['A90','S90','B90','T90']
local=['S','Ct','Fi','Fo']
loc={'S':'S01','Ct':'C31','Fi':'F','Fo':'F'}
def calc_s1(x):return first(x)
def peak_at_point(q,i,G,H,kind):
 s=q.T@H[i].T+G[i]
 z=measure(s,kind)
 return z.max(),int(z.argmax())
def plane(xyz,el,idx):
 a,m=midpoints(xyz[el])
 sel=np.flatnonzero(abs(m[:,1]-m[idx,1])<1.e-5)
 assert len(sel)>=96 and idx in sel
 A=np.column_stack([np.ones(len(sel)),m[sel][:,[0,2]]])
 B=A.T*a[sel]
 p=np.linalg.solve(B@A,B)
 return sel,p,m[idx],float(a[sel].sum())
def concrete(sigma,params,i):
 sel,p,x,area=params
 stress=sigma[sel,1];b=p@stress
 p1=first(sigma[i]);ax=sigma[i,1]
 n=b[0];m=x[0]*b[1]+x[2]*b[2];ex=ax-n-m
 return dict(axial=ax,membrane=n,bending=m,residual=ex,nonaxial=p1-ax,s1=p1,area=area)
def field_data(code):
 # Only the four requested regions are retained here for the time slice calculations.
 d,geo,z,S=fields(code)
 pos,wt=stress_positions(code,geo)
 center=geo['F_x'][geo['F_e']].mean(1)
 inner=np.repeat(np.hypot(center[:,0],center[:,2])<2.35,8)
 use=dict(S=np.arange(1536),Ct=np.arange(384),Fi=np.flatnonzero(inner),Fo=np.flatnonzero(~inner))
 R={}
 for k,ind in use.items():
  kk=loc[k];sl=sliceidx(z,kk)
  base=geo['Gravity'][sl][ind].astype(float)*1.e-6
  a=np.ascontiguousarray(S[:,sl,:][:,ind,:].transpose(1,2,0),dtype=np.float32)
  # Keep original single precision pascals. Multiply after conversion to double.
  r={'sg':base,'a':a,'pos':pos[kk][ind],'labels':ind}
  if kk=='F':r['weights']=wt[ind];r['weights']/=r['weights'].sum()
  if kk=='C31':r.update(xyz=geo['C31_x'],el=geo['C31_e'])
  R[k]=r
 return R
def load_peak(c,key):
 with np.load(P(c+'_history')/(key+'.npz'))as z:
  assert z['case'].item()==key
  return z['local'][[kmain.index(k) for k in local],2,:]
def gather(gps,codes,store):
 out={};pos=[];time0=time.perf_counter()
 pool=Inputs(codes,False)
 for gp in gps:
  for i,key in enumerate(keys(gp)):
   meta=definition(key);pks=np.stack([load_peak(c,key)for c in codes])
   args,ground=pool.get(meta)
   slices=[];pointres=[]
   for ci,c in enumerate(codes):
    q=args[c][0];inds=pks[0,:,1].astype(int)
    slices.append(q[:,inds].T)
    y=[]
    for j,k in enumerate(local):
     r=store[c][k];idx=int(pks[0,j,2]);ip=np.searchsorted(r['labels'],idx)
     assert r['labels'][ip]==idx
     b=r['sg'][ip];f=r['a'][ip].astype(float)*1e-6
     sig=q.T@f.T+b
     vals=measure(sig,int(k=='Ct'));v=int(vals.argmax())
     assert vals[v]<=pks[ci,j,0]+3.e-6,(key,k,c,v,vals[v],pks[ci,j,0])
     y.append([vals[v],v])
    pointres.append(y)
   out[key]=[np.stack(slices),pks,np.stack(pointres)]
   if i%25==0:print('align',gp,key,round(time.perf_counter()-time0,1),flush=True)
 return out
def populate(x,code,store,keys,b,qsel,pk,fix):
 # Process all controlling instants in small dense products for speed.
 i=x;v=store[code][b];G=v['sg'];a=v['a'];N=len(a)
 lab=v['labels'];y=pk[:,0,i,2].astype(int)
 jA=np.searchsorted(lab,y);assert np.array_equal(lab[jA],y)
 sig0=G[jA]
 d=np.einsum('km,kcm->kc',qsel,a[jA].astype(float))*1e-6
 total=sig0+d
 kind=int(b=='Ct')
 ini=measure(total,kind)
 results=dict(at=ini,g=sig0,d=d,xyz=v['pos'][jA],J=lab)
 sums=[];high=[];idx=[];planes=[]
 bycase=48 if b=='Fi'else 96
 batch=qsel.shape[0]
 for i0 in range(0,batch,bycase):
  j0=min(batch,i0+bycase)
  m=qsel[i0:j0]
  peak=np.full(len(m),-1.e20);which=np.full(len(m),-1)
  avg=np.zeros(len(m))
  for n0 in range(0,N,3072):
   sl=slice(n0,n0+3072)
   mat=a[sl].reshape(-1,90).astype(float)
   sig=(m@mat.T).reshape(len(m),-1,6)
   sig*=1.e-6;sig+=G[sl]
   val=measure(sig,kind)
   ix=val.argmax(1);z=val[np.arange(len(m)),ix];use=z>peak
   which[use]=ix[use]+n0;peak[use]=z[use]
   if b.startswith('F'):avg+=val@v['weights'][sl]
   if b=='Ct':
    assert n0==0
    for n,p in enumerate(jA[i0:j0]):planes.append(concrete(sig[n],plane(v['xyz'],v['el'],p),p))
  assert min(peak-ini[i0:j0])>=-4.e-6
  sums.extend(avg);high.extend(peak);idx.extend(lab[which])
 results.update(mean=sums,planes=planes,peak=high,peak_idx=idx)
 return results
def run(gps,codes):
 assert codes[0]=='A90' and len(codes)>=2
 ident=''.join(codes[1:])+'_'+('all'if len(gps)==4 else ''.join(gps))
 m={c:field_data(c)for c in codes}
 for c in codes:
  for b in ('Fo','Fi'):
   assert np.array_equal(m[c][b]['pos'],m['A90'][b]['pos'])
 raw=gather(gps,codes,m)
 kk=list(raw);V,pk,fix=[np.stack([v[i]for v in raw.values()])for i in range(3)]
 signed=[];terms=[];mechs=[];tensors=[];plane_rows=[];full=[]
 print('slices',ident,len(kk),flush=True)
 for j,b in enumerate(local):
  per=[populate(j,c,m,kk,b,V[:,ix,j],pk,fix)for ix,c in enumerate(codes)]
  xa=per[0]
  # Fraction of flange volume with a larger local value at the controlling instant of A.
  fractions=np.zeros((len(kk),len(codes)))
  if b=='Fo':
   n=len(m['A90'][b]['a']);hq=V[:,:,j]
   for off in range(0,n,1024):
    sel=slice(off,off+1024)
    for ci,c in enumerate(codes):
     v=m[c][b];a=v['a'][sel].reshape(-1,90).astype(float)
     val=vm((hq[:,ci,:]@a.T).reshape(len(kk),-1,6)*1e-6+v['sg'][sel])
     if ci==0:reference=val
     else:fractions[:,ci]+=(val-reference>0.)@v['weights'][sel]
  for z,key in enumerate(kk):
   meta=definition(key);a,ta,ip=pk[z,0,j]
   base=dict(key=key,metric=b,ta=meta['start_s']+ta*.005,ip0=int(ip),value0=a)
   assert abs(a-xa['at'][z])<4.e-6
   for ci,c in enumerate(codes):
    h=per[ci];p,t,i=pk[z,ci,j]
    case=dict(**base,case=c)
    v0=h['at'][z];v1=h['peak'][z];v2=p;vt=fix[z,ci,j,0]
    assert v0<=min(vt,v1)+4.e-6 and max(vt,v1)<=v2+4.e-6,(case,v0,vt,v1,v2)
    moved=int(ip!=i);shifted=int(ta!=t)
    rec=dict(**case,peak=v2,delta_peak=v2-a,delta_fixed=v0-a,space_first=v1-v0,time_after_space=v2-v1,time_first=vt-v0,space_after_time=v2-vt,delta_relocation=v2-v0,peak_ip0=int(i),peak_s=meta['start_s']+t*.005,delta_s=.005*(t-ta),point_moved=moved,time_moved=shifted,ip_at_t0=int(h['peak_idx'][z]),at_time0=v1,at_fixed=v0,time_peak_at_point0=vt,vol_mean_at_t0=h['mean'][z] if b.startswith('F')else np.nan,vol_dmean=h['mean'][z]-xa['mean'][z]if b.startswith('F')else np.nan,fraction_increasing=fractions[z,ci]if b=='Fo'else np.nan)
    row={q+s:t for q,x in [('G',h['g'][z]),('D',h['d'][z])] for s,t in zip(['11','22','33','12','13','23'],x)}
    tensors.append(dict(**case,**row,x=h['xyz'][z,0],y=h['xyz'][z,1],z=h['xyz'][z,2]))
    if not ci:continue
    signed.append(rec)
    if b=='Ct':
     x0=xa['planes'][z];x1=h['planes'][z];changes={'d_'+k:x1[k]-x0[k] for k in x0}
     assert abs(sum(changes['d_'+k]for k in ('membrane','bending','residual','nonaxial'))-(v0-a))<1.e-7
     plane_rows.append(dict(**case,**{'base_'+k:y for k,y in x0.items()},**changes))
    else:
     de=decomp(xa['g'][z],h['g'][z],xa['d'][z],h['d'][z])
     assert abs(de['delta_total_fixed']-(v0-a))<1.e-7
     terms.append(dict(**case,**de,relocation=v2-v0,delta_peak=v2-a))
   if len(codes)==4:
    assert codes==design
    def factor(x):return x[3]-x[2]-x[1]+x[0]
    a0=pk[z,:,j,0];a1=np.array([h['at'][z] for h in per]);a2=np.array([h['peak'][z]for h in per])
    full.append(dict(**base,S=a0[1],C=a0[2],SC=a0[3],sum_delta=a0[1]+a0[2]-2*a0[0],joint_delta=a0[3]-a0[0],interaction=factor(a0),interaction_fixed=factor(a1),interaction_space=factor(a2-a1),interaction_time=factor(a0-a2)))
  print(b,'complete',len(signed),flush=True)
 for label,data in [('effects',signed),('terms',terms),('tensors',tensors),('concrete',plane_rows),('factorial',full)]:
  if data:pd.DataFrame(data).to_csv(ident+'_'+label+'.csv',index=False,lineterminator='\n')
 np.savez_compressed(ident+'_slices.npz',Q=V,codes=codes,keys=kk,metrics=local,pks=pk,peaks_at_original_point=fix)
if __name__=='__main__':run(['E']+winds if sys.argv[1]=='all'else sys.argv[1].split(','),sys.argv[2:])
