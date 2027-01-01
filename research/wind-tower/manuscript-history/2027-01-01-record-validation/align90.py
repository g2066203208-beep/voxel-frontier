"""Basis reconciliation for the separately computed wind on the original tower.
T obeys S_A @ T = S_AW (stresses as columns of modes).
GU_A = T @ GU_AW; the inverse takes a convolution back to the wind basis.
"""
from response import fields,dump,js,P,np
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
 assert np.linalg.cond(scale)<1.e10
 T=np.linalg.solve(scale,B/weights[:,None])/weights[:,None]
 signed=np.diag(np.sign(np.diag(B)))
 if np.max(abs(T-signed))<1e-11:T=signed
 energy=np.zeros(90);Y=np.zeros(90);max_err=0.
 for i in range(0,shape[1],4096):
  x=U[:,i:i+4096].astype(float).reshape(90,-1)*1e-6
  y=V[:,i:i+4096].astype(float).reshape(90,-1)*1e-6
  err=T.T@x-y
  energy+=np.sum(err*err,axis=1);Y+=np.sum(y*y,axis=1);max_err=max(max_err,float(abs(err).max()))
 val=dict(Modes=90,frequency_max_rel=freq,gravity_max_error_MPa=z0,normalized_gram_condition=float(np.linalg.cond(scale)),identity=bool(np.array_equal(T,np.eye(90))),axis_signs=bool(np.array_equal(T,signed)),offdiagonal_max=float(abs(T-np.diag(np.diag(T))).max()),T_condition=float(np.linalg.cond(T)),S_rel_max_by_mode=float(np.sqrt(energy/Y).max()),S_rel_total=float(np.sqrt(energy.sum()/Y.sum())),S_error_MPa_per_generalized_unit=max_err,U_rel=rel(np.tensordot(T.T,ref['U'],1),g['U']),R_rel=rel(np.tensordot(T.T,ref['R'],1),g['R']))
 val['passed']=max(val['S_rel_max_by_mode'],val['U_rel'],val['R_rel'])<1.e-5 and val['T_condition']<1.01
 dump('alignment.json',val);print(val,flush=True)
 assert val['passed']
 np.save('AW_to_A.npy',T,allow_pickle=False)
 return T
if __name__=='__main__':match()
