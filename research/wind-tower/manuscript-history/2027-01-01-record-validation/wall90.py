"""Pointwise explanation of thickness effects, with forces on the wall material only.
Run after effect90.py, e.g. python wall90.py S90B90T90_all.
Positive Y upward. N, Mx, Mz integrate sigma_22 times (1,-z,x) over the
same horizontal sampling ring. No tendon or load combination factor is added.
All quantities use SI and MPa (MN and MN m). The numerically integrated bending
terms are NOT assumed to equal nodal resultants or design section capacity.
"""
from effect90 import *
from sections90 import fun,der

def build(code,idx,tag):
 d,g,n,s=fields(code)
 mat=loc[tag]
 el=g[mat+'_x'][g[mat+'_e']]
 if mat=='S01':
  J=np.einsum('iak,eaj->eikj',der,el)
  assert abs(J[:,:,1:,1]).max()<1e-7 and J[:,:,0,1].min()>0
  pos=(fun@el).reshape(-1,3)
  weights=(np.abs(np.linalg.det(J))/J[:,:,0,1]).ravel()
  assert weights.min()>0 and len(pos)==1536
  # Independent cross-section via the shoelace formula on the actual four corners.
  lo,hi=el[:,[0,3,7,4]],el[:,[1,2,6,5]]
  for i in (0,1):
   r=(1+(-1 if i==0 else 1)/np.sqrt(3))/2
   xy=(1-r)*lo+r*hi
   x,z=xy[:,:,0],xy[:,:,2]
   a=.5*abs((x*np.roll(z,1,1)-z*np.roll(x,1,1)).sum(1))
   np.testing.assert_allclose(a,weights.reshape(-1,8)[:,i::2].sum(1),rtol=1.e-10)
 else:
  weights,pos=midpoints(el)
  assert len(pos)==384
 sl=sliceidx(n,mat)
 B=g['Gravity'][sl].astype(float)*1e-6
 T=g['PT_BALANCE'][sl].astype(float)*1e-6
 A=s[:,sl,:].astype(float)*1e-6
 # One row for each ORIGINAL controlling point. Engineering variants have corresponding
 # natural coordinates, not identical radii. Each layer is integrated independently.
 y=pos[idx,1]
 pick=np.unique(y)
 R=np.column_stack([np.ones(len(pos)),-pos[:,2],pos[:,0]])
 L=np.empty((len(y),3));f=np.empty((len(y),92,3))
 area=np.empty(len(y));Iner=np.empty(len(y))
 for h in pick:
  match=np.abs(pos[:,1]-h)<1e-6;rows=np.flatnonzero(abs(y-h)<1e-6)
  assert match.sum()==(192 if tag=='S' else 96)
  H=weights[match,None]*R[match]
  G=R[match].T@H
  np.testing.assert_allclose(G,np.diag(np.diag(G)),atol=2e-6)
  np.testing.assert_allclose(G[1,1],G[2,2],rtol=1.e-6)
  L[rows]=np.linalg.solve(G,R[idx[rows]].T).T
  f[rows]=np.vstack((T[match,1],B[match,1],A[:,match,1]))@H
  area[rows]=G[0,0];Iner[rows]=G[1,1]
 return (B[idx],A[:,idx,:],L,f,area,Iner,pos[idx],T[idx,1])

def calc_wall(code,idx,q,tag):
 b,a,l,op,area,inert,pos,tens=build(code,idx,tag)
 f=op[:,1,:]+np.einsum('im,imj->ij',q,op[:,2:])
 hp=tens-(op[:,0,:]*l).sum(1)
 hg=b[:,1]-(op[:,1,:]*l).sum(1)
 total=b+np.einsum('im,mij->ij',q,a)
 u=total[:,1];fit=(l*f).sum(1);err=u-fit
 return dict(l=l,f=f,Gf=op[:,1],p0=hp,g0=hg-hp,dyn=err-hg,v=measure(total,int(tag=='Ct')),u=u,err=err,fit=fit,
  area=area,inert=inert,pos=pos)
def sep(a,b,sgn,final):
 s=sgn[:,None]
 H=(b['l']-a['l'])*(.5*(b['f']+a['f']))*s
 F=(b['f']-a['f'])*(.5*(b['l']+a['l']))*s
 G=(b['Gf']-a['Gf'])*(.5*(b['l']+a['l']))*s
 err=sgn*(b['err']-a['err'])
 phases={k:sgn*(b[k]-a[k]) for k in ('p0','g0','dyn')}
 np.testing.assert_allclose(sum(phases.values()),err,atol=1e-9,rtol=0)
 extra=(b['v']-sgn*b['u'])-(a['v']-sgn*a['u'])
 mov=final-b['v']
 assert mov.min()>-1e-5
 delta=final-a['v']
 closed=H.sum(1)+F.sum(1)+err+extra+mov-delta
 assert abs(closed).max()<1e-8
 return dict(geometry=H.sum(1),section_loads=F.sum(1),residual_axial=err,other_components=extra,
     migration=mov,change=delta,shape_N=H[:,0],shape_M=H[:,1:].sum(1),forces_N=F[:,0],forces_M=F[:,1:].sum(1),
     equilibrium_force_part=G.sum(1),dynamic_force_part=(F-G).sum(1),unclosed=closed,
     at_same_point=b['v']-a['v'],axial0=a['u'],axial1=b['u'],fit0=a['fit'],fit1=b['fit'],
     residual_PT=phases['p0'],residual_G=phases['g0'],residual_dyn=phases['dyn'],sign=sgn,area0=a['area'],area1=b['area'],inertia0=a['inert'],inertia1=b['inert'],
     elevation=a['pos'][:,1],radius0=np.hypot(*a['pos'][:,[0,2]].T),radius1=np.hypot(*b['pos'][:,[0,2]].T),
     N_0=a['f'][:,0],N_1=b['f'][:,0],Mx_0=a['f'][:,1],Mx_1=b['f'][:,1],Mz_0=a['f'][:,2],Mz_1=b['f'][:,2])
def main(ident):
 raw=np.load(ident+'_slices.npz')
 codes=raw['codes'];cases=raw['keys'];values=raw['pks'];q=raw['Q']
 assert list(raw['metrics'])==local and codes[0]=='A90'
 out=[]
 for j,tag in enumerate(('S','Ct')):
  idx=values[:,0,j,2].astype(int)
  a=calc_wall(codes[0],idx,q[:,0,j,:],tag)
  np.testing.assert_allclose(a['v'],values[:,0,j,0],atol=5.e-6,rtol=0)
  sgn=np.where(a['u']>=0,1,-1) if tag=='S' else np.ones(len(cases))
  for ci,c in enumerate(codes[1:],1):
   b=calc_wall(c,idx,q[:,ci,j,:],tag)
   np.testing.assert_allclose(a['pos'][:,1],b['pos'][:,1],atol=1.e-5,rtol=0)
   dec=sep(a,b,sgn,values[:,ci,j,0])
   for ii,key in enumerate(cases):
    meta=definition(key)
    r=dict(design=c,metric=tag,key=key,category=meta['category'],wind=meta['wind'],record=meta['record'],
       orig_tick=int(values[ii,0,j,1]),orig_index=idx[ii],peak0=a['v'][ii],peak1=values[ii,ci,j,0])
    r.update({k:float(v[ii])for k,v in dec.items()})
    out.append(r)
 csvout(ident+'_wall.csv',out)
 t=pd.DataFrame(out)
 zz=[]
 for (tag,c,cat),g in t.groupby(['metric','design','category']):
  if cat not in ('E','WE','W'):continue
  r=dict(metric=tag,design=c,category=cat,n=len(g),orig_compression=int((g.axial0<0).sum()),
         sign_change=int((g.axial0*g.axial1<0).sum()),closing_error=max(abs(g.unclosed)))
  for name in ('geometry','section_loads','residual_axial','other_components','migration','change','shape_N','shape_M',
               'forces_N','forces_M','residual_PT','residual_G','residual_dyn','equilibrium_force_part','dynamic_force_part','at_same_point'):
   v=g[name]
   r.update({name+'_mean':v.mean(),name+'_median':v.median(),name+'_lower':v.min(),name+'_upper':v.max(),name+'_down':int((v<-.0001).sum())})
  zz.append(r)
  if cat=='WE':print(tag,c,'mean of paired differences',*[round(r[x+'_mean'],6)for x in ('geometry','section_loads','residual_axial','other_components','migration','change')],r['orig_compression'],r['sign_change'])
 csvout(ident+'_wall_summary.csv',zz)
if __name__=='__main__':main(sys.argv[1])
