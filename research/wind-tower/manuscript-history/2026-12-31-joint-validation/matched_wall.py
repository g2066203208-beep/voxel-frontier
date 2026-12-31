"""Recover corresponding parent regions for G648, C96, R4, I4.
Note that the changed wall volume is a physical difference, so integral weights are checked separately.
"""
import numpy as np,sys,json,hashlib,csv
from pathlib import Path as P
from series import older,native,csvout,vm,principal
from mechanics import der,archive_alt
from refinement import readmesh,vol
def get(root,code):
 if code in ['R4','I4']:
  a,b=[np.load(code+model+'_local.npz') for model in ['A','B']]
  for m in (a,b):
   assert m['C_x'].shape==(2160,3) and m['C_e'].shape==(1536,8)
  assert np.array_equal(a['C_e'],b['C_e'])
  return [(v['C_x'],v['C_e'],v['C_G'].astype(float),v['C_d'],v['frequency'][0]) for v in [a,b]]
 a,b=(older(root,'G648','WE'),archive_alt()) if code=='G648' else [native('C96'+k+'_data','WE')for k in ['A','B']]
 return [(v.C_xyz,v.C_cn-1,v.g['C'].reshape(-1,1,6),v.delta['C'].reshape(541,-1,1,6),v.freq[0] if hasattr(v,'freq') else None)for v in (a,b)]
def process(root):
 ip=json.loads(P('ip_extrapolation.json').read_text())
 assert len(ip)==10 and all(u['relative_error_lexicographic']<1.e-6 and u['relative_error_node_order']>1.e-3 for u in ip)
 old=root/'I8R/NEW21_pilot_20261226'
 inputs=[old/'stage1_synthesis_20261226/run.inp',root/'WE50_R05_7308_20261229/CONC10/run.inp']
 mesh=[readmesh(p.read_bytes())for p in inputs]
 volumes=[vol(x,c)[0]for x,c in mesh]
 x,c=mesh[0];center=x[c].mean(1)
 top=np.flatnonzero(abs(center[:,1]-2.45)<.0001)
 sel=top[np.argsort(np.hypot(center[top,0],center[top,2]))[48:]]
 assert len(sel)==48 and 161 in sel
 t=np.minimum(np.arange(541)*.25,134.995)
 results=[];timing=[];fixed=[];sk=[];rotation=[]
 for code in ['G648','C96','R4','I4']:
  pair=get(root,code)
  parents=np.arange(384) if code=='G648' else np.tile(np.arange(384),2) if code=='C96' else np.repeat(np.arange(384),4)
  indices=np.stack([np.flatnonzero(parents==j) for j in sel])
  j0=int(np.where(sel==161)[0][0]);sets=[]
  for m,(X,E,g,z,hz) in enumerate(pair):
   nip=z.shape[2]
   assert nip==g.shape[1] and len(E)==len(parents)
   geom=X[E]
   jac=np.linalg.det(np.einsum('iak,eaj->eikj',der,geom))
   assert jac.min()>0
   w=jac if nip==8 else jac.sum(1,keepdims=True)
   v=np.bincount(parents,weights=w.sum(1))
   emax=np.max(abs(v/volumes[m]-1))
   assert emax<2.e-5,emax
   def weights(x):return x[indices]/x[indices].sum((1,2),keepdims=True)
   def red(val,wts):
    return ((np.asarray(val,dtype=float)[...,indices,:])*wts).sum((-2,-1))*1.e-6
   omega=weights(w)
   grav=red(g[:,:,1],omega);inc=red(z[:,:,:,1],omega)
   tot=grav[None,:]+inc
   if m==0:coarse=omega
   oldw=red(z[:,:,:,1],coarse)+red(g[:,:,1],coarse)[None,:]
   ix,l=np.unravel_index(np.argmax(tot[120:]),tot[120:].shape);ix+=120
   u=dict(code=code,model='AB'[m],ip_per_element=nip,parent=162,children=len(indices[0]),first_Hz=hz if hz is not None else '',parent_volume_m3=v[161],max_volume_difference_from_corresponding_mesh=emax,gravity_MPa=grav[j0],dynamic_MPa=inc[237,j0],S22_MPa=tot[237,j0],max_MPa=tot[ix,l],max_time_s=t[ix],max_parent=sel[l]+1,old_weight_S22=oldw[237,j0],weight_change_only_MPa=tot[237,j0]-oldw[237,j0])
   if nip==8:
    legacy=weights(w[:,[0,1,3,2,4,5,7,6]])
    legacy22=red(g[:,:,1],legacy)+red(z[237,:,:,1],legacy)
    rotation.append(dict(code=code,model='AB'[m],legacy_value=legacy22[j0],corrected_value=tot[237,j0],difference=tot[237,j0]-legacy22[j0]))
   results.append(u);sets.append((tot,grav,inc,omega))
   print(code,u['model'],'G D total peak n t',*(round(float(u[k]),6) for k in ['gravity_MPa','dynamic_MPa','S22_MPa','max_MPa','max_parent','max_time_s']))
   if m==0:
    for key,ref in [('G648',26.341),('C96',26.34),('I4',19.701),('R4',20.892)]:
     if key==code and key!='C96':assert abs(tot[237,j0]-ref)<.00051
  A,B=sets[0][0],sets[1][0];hi=np.argsort(-A[120:].max(axis=1),kind='stable')[:22]+120
  for i in range(120,541):
   j=A[i].argmax();k=B[i].argmax()
   timing.append(dict(case=code,frame=i,t_s=t[i],top22=int(i in hi),A=A[i,j],B=B[i,k],d=B[i,k]-A[i,j],original_parent=sel[j]+1,modified_parent=sel[k]+1,B_at_A=B[i,j],A_162=A[i,j0],B_162=B[i,j0]))
  for u,ii in [('all',np.arange(120,541)),('top22',hi)]:
   ch=B[ii].max(axis=1)-A[ii].max(axis=1)
   fixed.append(dict(case=code,window=u,n=len(ii),down=int(np.sum(ch<-.0001)),rise=int(np.sum(ch>.0001)),delta_min=ch.min(),delta_med=np.median(ch),delta_max=ch.max(),same_parent=int(np.sum(A[ii].argmax(axis=1)==B[ii].argmax(axis=1)))))
  if code in ('R4','I4'):
   for m in ['A','B']:
    h=np.load(code+m+'_local.npz')
    for k in ['C','S','F','P']:
     g=h[k+'_G'].astype(float);dz=h[k+'_d'];best=-np.inf
     for lo in range(120,541,12):
      s=(g+dz[lo:lo+12])*1.e-6
      val=principal(s)[...,2] if k=='C' else s[...,0] if k=='P' else vm(s)
      idx=np.unravel_index(val.argmax(),val.shape)
      if val[idx]>best:
       best=val[idx];time=t[lo+idx[0]];ele=h['monitor_elements'][idx[1]] if k=='F' else idx[1]+1;ip=idx[2]+1
     sk.append(dict(case=code,model=m,part=k,coverage='six_monitored_elements_only' if k=='F' else 'full_component',peak_MPa=best,t_s=time,element=ele,ip=ip))
 csvout('wall_controls',results);csvout('wall_clock',timing);csvout('wall_signs',fixed);csvout('local_peaks',sk);csvout('ip_correction',rotation)
if __name__=='__main__':process(P(sys.argv[1]).resolve())
