"""Basis reconciliation for the separately computed wind on the original tower.
T obeys S_A @ T = S_AW (stresses as columns of modes).
GU_A = T @ GU_AW; the inverse takes a convolution back to the wind basis.
"""
from response import fields,dump,js,P,np,filehash,csvout
def match():
 parent,ref,n,U=fields('A90');child,g,m,V=fields('AW90')
 assert n==m and js('AW90_run.json')['passed']
 hist=js('AW90_input.json')
 assert hist['recovery_parent']==js('A90_input.json')['new_sha256']
 for k in list(ref):
  if k.endswith(('_x','_e'))or k=='ring_tags':assert np.array_equal(ref[k],g[k])
 def rel(a,b):return float(np.linalg.norm(a-b)/np.linalg.norm(b))
 freq=float(np.max(abs(ref['EIGFREQ']/g['EIGFREQ']-1)))
 z0=float(np.max(abs(ref['Gravity'].astype(float)-g['Gravity']))*1e-6)
 assert freq<1e-6 and z0<1.e-4,(freq,z0)
 shape=U.shape;assert shape==V.shape and shape[0]==90
 G=np.zeros((90,90));B=np.zeros_like(G);BB=np.zeros_like(G)
 for i in range(0,shape[1],4096):
  x=U[:,i:i+4096].astype(float).reshape(90,-1)*1.e-6
  y=V[:,i:i+4096].astype(float).reshape(90,-1)*1.e-6
  G+=x@x.T;B+=x@y.T;BB+=y@y.T
 weights=np.sqrt(np.diag(G));alt=np.sqrt(np.diag(BB))
 scale=G/weights[:,None]/weights[None,:]
 # Near-null directions in the stress-only normal equations cannot be inverted.
 # Use all modal U, allowing rotations within identical mass-normalized eigenspaces only.
 a,b=P('A90_modes'),P('AW90_modes')
 ps=[js(p/'proof.json')for p in (a,b)]
 for k in ('blocks','node_count','mode_count','label_sha256'):assert ps[0][k]==ps[1][k]
 assert all(filehash(p/'nodes.npy')==proof['node_matrix_sha256']for p,proof in zip((a,b),ps))
 assert np.array_equal(np.load(a/'ids.npy'),np.load(b/'ids.npy'))
 ua,ub=[np.load(p/'nodes.npy','r').reshape(90,-1)for p in (a,b)]
 for k in ('EIGFREQ','EIGVAL','GM','CD'):assert np.array_equal(ref[k],g[k]),k
 assert np.allclose(ref['GM'],1,rtol=0,atol=1e-6)
 eig=ref['EIGVAL'];T=np.zeros((90,90));recs=[]
 for e in np.unique(eig):
  ids=np.where(eig==e)[0];assert len(ids) in (1,2)
  X=ua[ids].astype(float).T;Yb=ub[ids].astype(float).T
  assert np.linalg.matrix_rank(X)==len(ids)
  L,s,R=np.linalg.svd(X.T@Yb)
  D=L@R;T[np.ix_(ids,ids)]=D
  recs.append(dict(first=int(ids[0])+1,last=int(ids[-1])+1,eig=float(e),frequency=float(ref['EIGFREQ'][ids[0]]),relative_U=rel(X@D,Yb),condition=float(s.max()/s.min()),block=' '.join(format(t,'.15g')for t in D.ravel())))
 csvout('alignment_groups.csv',recs)
 signed=np.diag(np.sign(np.diag(T)))
 energy=np.zeros(90);Y=np.zeros(90);max_err=0.
 for i in range(0,shape[1],4096):
  x=U[:,i:i+4096].astype(float).reshape(90,-1)*1e-6
  y=V[:,i:i+4096].astype(float).reshape(90,-1)*1e-6
  err=T.T@x-y
  energy+=np.sum(err*err,axis=1);Y+=np.sum(y*y,axis=1);max_err=max(max_err,float(abs(err).max()))
 val=dict(Modes=90,frequency_max_rel=freq,gravity_max_error_MPa=z0,normalized_gram_condition=float(np.linalg.cond(scale)),identity=bool(np.array_equal(T,np.eye(90))),axis_signs=bool(np.array_equal(T,signed)),offdiagonal_max=float(abs(T-np.diag(np.diag(T))).max()),T_condition=float(np.linalg.cond(T)),S_rel_max_by_mode=float(np.sqrt(energy/Y).max()),S_rel_total=float(np.sqrt(energy.sum()/Y.sum())),S_error_MPa_per_generalized_unit=max_err,U_rel=rel(np.tensordot(T.T,ref['U'],1),g['U']),R_rel=rel(np.tensordot(T.T,ref['R'],1),g['R']))
 val.update(method='orthogonal Procrustes using all modal nodal U by equal eigenvalue',node_count=ps[0]['node_count'],unique_eigenvalues=len(recs),nodes_residual=max(u['relative_U'] for u in recs),orthogonal_error=float(abs(T.T@T-np.eye(90)).max()),PF_rel=max(rel(T.T@ref[k],g[k])for k in ('PF1','PF3')))
 val['passed']=max(val['nodes_residual'],val['orthogonal_error'],val['PF_rel'],val['S_rel_max_by_mode'],val['U_rel'],val['R_rel'])<1.e-5 and val['T_condition']<1.01
 dump('alignment.json',val);print(val,flush=True)
 assert val['passed']
 np.save('AW_to_A.npy',T,allow_pickle=False)
 return T
if __name__=='__main__':match()
