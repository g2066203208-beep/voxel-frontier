"""Independent reconstruction from native modal GU, without impulse superposition.
The two dynamic control jobs already exist. They are code checks, not new test records.
"""
from check import *
from analyse import H
def peak(x):
 h=np.hypot(x[0],x[1]);j=h.argmax();return h[j],j
def replay(mod):
 fixed=load(mod+'_fixed.csv');audit=[];hashes={}
 M=np.load(mod+'_operators.npz')['M'][:,146,1:]
 ranking=load(mod+'_ranking.csv')
 for case,src,st,prefix in [('E_8R02',mod,'ER02',0),('W25_30_7D07','AW90'if mod=='A90'else mod,'W25D07',6000)]:
  p=P(src+'_extract')/(st+'_GU.npy')
  z=np.load(p)[:,prefix:].astype(float)
  if src=='AW90':z=np.load('AW_to_A.npy')@z
  h=H(p)
  for r in fixed:
   if r['key']!=case:continue
   assert z.shape==(90,int(r['n']))
   v=list(range(30))
   for rr in ranking:
    if rr['rule']==r['rule']and int(rr['count'])<=32:v+=[int(x)-1 for x in rr['modes'].split()]
   assert len(v)==int(r['k'])
   # No FFT and no interface to the sweep implementation for the response.
   total=np.einsum('ij,ik->jk',M,z);red=np.einsum('ij,ik->jk',M[v],z[v])
   p90,j90=peak(total);pred,j=peak(red)
   delta90=abs(p90-float(r['p90']));delta=abs(pred-float(r['pred_peak']))
   signed=100*(p90-pred)/p90
   same90=abs((j90+prefix)*.005-float(r['t90']))<1e-6
   same=abs((j+prefix)*.005-float(r['pred_t_s']))<1e-6
   audit.append(dict(model=mod,key=case,rule=r['rule'],GU_sha256=h,k=len(v),native_p90=p90,native_p_selected=pred,native_t90=(j90+prefix)*.005,native_t_selected=(j+prefix)*.005,native_signed=signed,err90_MNm=delta90,err_selected_MNm=delta,difference_pp=abs(signed-float(r['signed_pct'])),same90=int(same90),same_selected=int(same)))
 assert len(audit)==8
 return audit
if __name__=='__main__':
 vals=[]
 for c in ['A90','B90','S90','T90']:
  if (root/(c+'_fixed.csv')).exists():vals+=replay(c)
 save('native_check.csv',vals)
 print('Read',len(vals),'max difference MN m, pp',max(num(vals,'err90_MNm')),max(num(vals,'err_selected_MNm')),max(num(vals,'difference_pp')),sum(num(vals,'same90')),sum(num(vals,'same_selected')))
