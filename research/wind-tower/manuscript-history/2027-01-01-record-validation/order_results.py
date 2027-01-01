"""One native input under reversed surface roles versus its original pair.
Read all GA/GU samples. Check position, time and direct full S at 62.995 s.
Never mix modal coordinates between models.
"""
from mesh90 import flange_mid
from sections90 import *
from search90 import Space,Time,from_modal
from turn90 import local
from read_ring import bilinear,sub,plus
import sys,statistics as st
def compare(c):
 d,g,ns,S=fields(c)
 assert js(c+'_quality.json')['ok']
 if c in ('A90','B90'):
  Q=conv(d,record('8D07'))
  via='convolution';native=None
 else:
  assert js(c+'_run.json')['passed']
  Q=history(d,'ED07','GU').astype(float)
  qa=dict(np.load(d/'ED07_qa.npz'))
  j=np.where(qa['fieldticks']==12599)[0].item()
  native=np.load(d/'ED07_field.npy',mmap_mode='r')[j].astype(float)*1.e-6
  via='direct'
 assert Q.shape==(90,17980)
 tr=Time(Q)
 M=flange_mid(c,g,ns,S).T@Q
 mag=np.linalg.norm(M,axis=0)
 w,p,el=plate(c,g)
 ids=np.arange(len(p));inner=np.repeat(np.hypot(el.mean(1)[:,0],el.mean(1)[:,2])<2.35,8)
 assert inner.sum()==89856 and (~inner).sum()==20736
 primary=(13674-1)*8+5;opposite=(13782-1)*8+5
 assert np.linalg.norm(p[primary]*[-1,1,-1]-p[opposite])<1.e-6
 P0=g['PT_BALANCE'].astype(float)*1.e-6;grav=g['Gravity'].astype(float)*1.e-6
 val=dict(model=c,record='8D07',modal=via,first_Hz=g['EIGFREQ'][0],second_Hz=g['EIGFREQ'][1],
   M=mag.max(),tM=.005*mag.argmax(),moment_fixed=mag[12599],
   F_PT_PEEQ_max=g['PT_BALANCE_PEEQ_F'].max(),F_G_PEEQ_max=g['Gravity_PEEQ_F'].max(),
   Fo_PT_PEEQ_max=g['PT_BALANCE_PEEQ_F'][~inner].max(),Fo_G_PEEQ_max=g['Gravity_PEEQ_F'][~inner].max())
 series=dict(clock=np.arange(Q.shape[1])*.005,Mx=M[0],Mz=M[1],Mmag=mag)
 sections=[];points=[]
 for comp,k,meas,nip,filter0 in [('S','S01',0,8,None),('Ct','C31',1,1,None),('Fi','F',0,8,inner),('Fo','F',0,8,~inner)]:
  sl=sliceidx(ns,k);A,B=from_modal(S,g,ns,k);sp=Space(A,B,meas)
  rr=np.arange(len(B))if filter0 is None else np.flatnonzero(filter0)
  vs,stat=sp.peak(tr,rr)
  peak,tick,j=vs[-1];tick,j=int(tick),int(j)
  measure=vm if meas==0 else first
  trace=measure((A[j]@Q).T+B[j]);series[comp+'_at_controlling_point']=trace
  assert abs(trace[tick]-peak)<1.e-6
  T=measure(P0[sl][rr]);G=measure(grav[sl][rr])
  H=measure(B[rr]+(A[rr]@Q[:,12599]))
  diff=''
  if native is not None:
   target=measure(B[rr]+native[sl][rr])
   diff=np.max(abs(H-target));assert diff<1.e-4
   assert abs(H.max()-target.max())<1.e-4
  val[comp]=peak;val[comp+'_s']=tick*.005
  r=dict(model=c,region=comp,points=len(rr),PT_max=T.max(),gravity_max=G.max(),
    global_peak=peak,t_s=tick*.005,element=j//nip+1,ip=j%nip+1,peak_at_62995=H.max(),
    fixed_direct_error_MPa=diff)
  sections.append(r)
  if k=='F'and comp=='Fo':
   val['Fo_fixed_mean']=np.average(H,weights=w[rr])
   val['Fo_fixed_max']=H.max()
   val['Fo_angle']=np.degrees(np.arctan2(p[j,2],p[j,0]))%360.
   for lab,k0 in [('reference',primary),('opposite',opposite)]:
    hist=(A[k0]@Q).T
    series[lab]=vm(B[k0]+hist)
    xx,zz=p[k0,[0,2]]/np.linalg.norm(p[k0,[0,2]])
    basis=np.array([[xx,0,zz],[0,1,0],[-zz,0,xx]])
    pt=dict(model=c,point=lab,element=k0//8+1,ip=k0%8+1,t_s=62.995,
     total=series[lab][12599],P=vm(P0[sl][k0]),G=vm(B[k0]),D=vm(hist[12599]),PEEQ=g['Gravity_PEEQ_F'][k0])
    for stage,X in [('pt',P0[sl][k0]),('g',B[k0]-P0[sl][k0]),('d',hist[12599])]:
     for name,v in zip(('rr','yy','tt','ry','rt','yt'),local(X,basis)):pt[stage+'_'+name]=float(v)
    points.append(pt);val[lab]=pt['total']
   val['gap']=val['reference']-val['opposite']
  del sp,A,B
 if c in ('A90','B90'):
  src=next(x for x in readcsv(c+'_mesh_check.csv')if x['record']=='D07')
  for key in ['Fo','Fi','S','Ct']:assert abs(val[key]-float(src[key]))<1.e-5
  assert abs(val['M']-float(src['MF_magnitude']))<1.e-6
 klist=list(series)
 assert len(set(len(t0)for t0 in series.values()))==1
 dest=P(c+'_order_curves.csv.gz')
 import gzip
 with dest.open('wb')as h:
  with gzip.GzipFile(filename='',mode='wb',fileobj=h,mtime=0)as stream:np.savetxt(stream,np.column_stack(list(series.values())),fmt='%.11g',delimiter=',',header=','.join(klist),comments='')
 val['curves_sha256']=filehash(dest)
 print(c,'first, M, S Fi Fo Ct gap at 62.995',*[round(val[k],6)for k in ['first_Hz','M','S','Fi','Fo','Ct','gap']],flush=True)
 csvout(c+'_order.csv',[val]);csvout(c+'_order_sections.csv',sections);csvout(c+'_order_points.csv',points)
def summary():
 cases=['A90','B90','UA9','UB9']
 V={c:readcsv(c+'_order.csv')[0]for c in cases}
 W={c:readcsv(c+'_order_sections.csv')for c in cases}
 S={(c,v['point']):v for c in cases for v in readcsv(c+'_order_points.csv')}
 out=[]
 for a,b in [('A90','B90'),('UA9','UB9'),('A90','UA9'),('B90','UB9')]:
  z=dict(base=a,after=b)
  for n in ('first_Hz','M','S','Fi','Fo','Ct','Fo_fixed_mean','Fo_fixed_max','reference','opposite','gap'):
   z[n]=float(V[b][n])-float(V[a][n])
  vec=lambda c,p,n:tuple(float(S[c,p][n+'_'+k])for k in ['rr','yy','tt','ry','rt','yt'])
  for pt in ('reference','opposite'):
   t0,h0,d0,t1,h1,d1=[vec(i,pt,j)for i in [a,b]for j in ('pt','g','d')]
   u,v=plus(plus(t0,h0),d0),plus(plus(t1,h1),d1)
   for key,x,y in [('PT',t0,t1),('G',h0,h1),('dyn',d0,d1)]:
    z[pt+'_'+key]=bilinear(plus(u,v),sub(y,x))/(vm(u)+vm(v))
   assert abs(sum(z[pt+'_'+k]for k in ('PT','G','dyn'))-z[pt])<1.e-6
  for k in ('PT','G','dyn'):z['gap_'+k]=z['reference_'+k]-z['opposite_'+k]
  z['spatial']=z['Fo_fixed_max']-z['reference'];z['time']=z['Fo']-z['Fo_fixed_max']
  assert abs(z['Fo']-z['reference']-z['spatial']-z['time'])<1.e-6
  out.append(z)
 csvout('order_summary.csv',out);csvout('order_readings.csv',list(V.values()))
 csvout('order_sections.csv',sum(W.values(),[]));csvout('order_points.csv',list(S.values()))
 print('Four comparisons checked',max(float(r['fixed_direct_error_MPa'])for c in cases[2:]for r in W[c]))
if __name__=='__main__':
 for c in sys.argv[1:]:
  if c=='results':summary()
  else:compare(c)
