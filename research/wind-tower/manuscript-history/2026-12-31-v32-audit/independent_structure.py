"""V32 independent sectional mechanics, chronology, calibration and ablation checks.
Does not import any code from the original package. Python 3.12, NumPy and SciPy.
"""
from pathlib import Path as P
import json, sys, csv, numpy as np
from scipy.spatial import ConvexHull
root=P(sys.argv[1] if len(sys.argv)>1 else 'source_v32')
src=root/'inputs'
def read(n):return list(csv.DictReader((root/'results'/(n+'.csv')).open(encoding='utf-8-sig')))
def write(n,columns,rows):
 with open(n+'.csv','w',newline='',encoding='utf-8') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(columns.split());w.writerows(rows)
def amax(y):return int(np.argmax(y))
def chronology():
 d=np.loadtxt(src/'D05_D07.csv',skiprows=1,delimiter=',')
 assert d.shape==(360,11) and np.allclose(np.diff(d[:,0]),.25)
 rows=[]
 for eq,c in [('D05',3),('D07',7)]:
  w,e,raw=d[:,1:3],d[:,c:c+2],d[:,c+2:c+4]
  residual=np.max(abs(w+e-raw));assert residual<2.e-6
  io=amax(np.linalg.norm(w+e,axis=1))
  for a,b in [(1.,1.),(.98,1.3)]:
   y=np.linalg.norm(a*w+b*e,axis=1);i=amax(y)
   rows.append([eq,a,b,d[i,0],y[i],d[i,0]-d[io,0],y[io],100*(1-y[io]/y[i]),residual])
 write('chronology','case wind earthquake peak_time_s max_MNm shift_s at_old_MNm loss_pct native_max_component_diff_MNm',rows)
def decompose():
 a=np.genfromtxt(src/'line5018.csv',names=True,delimiter=',')
 # Write signed bending as m*q, q=6/t^2 with conversion from kN*m per metre.
 m0,m1=a['A_m'],a['B_m']
 q0,q1=6000/a['A_t_mm']**2,6000/a['B_t_mm']**2
 g=m1[0]-m0[0];pert=m1-m0-g
 t=a['time_s'];i0=t>=30
 assert i0.sum()==421
 rows=[];table=[]
 for path,weight in [('geometry_first',0.),('symmetric',.5),('geometry_last',1.)]:
  geometry=((1-weight)*m0+weight*m1)*(q1-q0)
  coeff=(1-weight)*q1+weight*q0
  base=coeff*g;dynamic=coeff*pert
  change=m1*q1-m0*q0;diff=np.abs(m1*q1)-np.abs(m0*q0)
  assert np.max(abs(geometry+base+dynamic-change))<1.e-9
  cancel=-100*(base+dynamic)/geometry
  for i in np.flatnonzero(i0):rows.append([path,t[i],m0[i]*q0[i],m1[i]*q1[i],geometry[i],base[i],dynamic[i],change[i],diff[i],cancel[i]])
  for tag,use in [('design',t==59.25),('other',i0&(t!=59.25)),('all',i0)]:
   table.append([path,tag,int(use.sum()),int((diff[use]>0).sum()),diff[use].min(),np.median(diff[use]),diff[use].max(),cancel[use].min(),np.median(cancel[use]),cancel[use].max()])
 assert len(read('line_terms'))==421
 for row,r in zip(rows[:421],read('line_terms'),strict=True):
  assert max(abs(float(r[k])-row[j]) for j,k in enumerate(('time','A','B','geometry','gravity_shift','dynamic_shift',None,'peak_demand_change','cancel_pct'),1) if k)<1.e-7
 write('attribution','order time_s original modified geometry base dynamic signed_change abs_change offset_pct',rows)
 write('order_summary','order series n increase min_delta median_delta max_delta min_cancel median_cancel max_cancel',table)
def spatial():
 z=np.load(src/'sections9216.npz')
 a=z['A100'];b=z['F103844'];assert a.shape==b.shape==(5,9216,4)
 for d,th in ((a,'t0'),(b,'t1')):
  assert np.max(abs(d[:,:,2]-.006*d[:,:,1]/z[th]**2))<1e-9
 assert np.all(z['area']>0) and (z['zone']==0).sum()==3168
 stages=['PT','G']+[str(j*.25) for j in z['frames']]
 rows=[];split=[];overlap=[]
 for zone,id in [('uniform',0),('ramp',1),('rest_inner',2),('outer',3),('whole',None)]:
  ix=(z['zone']==id) if id is not None else np.ones(len(z['zone']),bool)
  ar=z['area'][ix];w=ar/ar.sum()
  def pct(ms):return 100.*w[ms].sum()
  for code,k in [('membrane',0),('bending',2),('max_ip_vm',3)]:
   u,v=a[:,ix,k],b[:,ix,k]
   delta=abs(v)-abs(u)
   for j,stage in enumerate(stages):
    d=delta[j]
    rows.append([zone,code,stage,len(w),ar.sum(),int((d>0).sum()),pct(d>0),pct(d>1),pct(d<-1),abs(u[j]).max(),abs(v[j]).max(),d@w,np.sqrt(u[j]**2@w),np.sqrt(v[j]**2@w)])
    if j<2:continue
    # Positive/negative area disagreement and amplitude relative to preloaded G.
    overlap.append([zone,code,stage,pct((d>0)!=(delta[1]>0)),pct((d>0)!=(delta[0]>0)),np.max(abs(d-delta[1])),np.sqrt(w@((d-delta[1])**2)),np.sqrt(w@(delta[1]**2))])
    if code!='max_ip_vm':
     # Difference between absolute increments cannot be inferred from abs(total)-abs(base).
     d0=abs(u[j]-u[1]);d1=abs(v[j]-v[1])
     split.append([zone,code,stage,pct(d>0),pct(d1>d0),w@d0,w@d1,d0.max(),d1.max()])
 ref={(r['zone'],r['measure'],r['stage']):r for r in read('spatial_measures')}
 tested=0
 for row in rows:
  k=tuple(row[:3])
  if k in ref:
   check=ref[k]
   assert abs(float(check['increase_area_pct'])-row[6])<1e-6 and int(check['n_increase'])==row[5],(row[:7],check['n_increase'])
   tested+=1
 assert tested>=15
 write('zone_comparison','zone measure stage lines area_m2 positive_lines positive_pct up_gt1_pct down_gt1_pct max0 max1 mean_abs_change rms0 rms1',rows)
 write('direction_change','zone measure stage changed_sign_vs_G_pct changed_sign_vs_PT_pct max_abs_delta_vs_G rms_delta_vs_G rms_delta_at_G',overlap)
 write('total_vs_increment','zone measure stage total_up_pct dynamic_up_pct mean_dynamic0 mean_dynamic1 max_dynamic0 max_dynamic1',split)
 print('checked spatial rows',tested)
def gap():
 z=np.load(src/'site_support.npz')
 expected={r['case']:r for r in read('site_support')}
 out=[]
 for name in z.files:
  rec=z[name];t=rec[:,0]
  if rec.shape[1]==4:full=rec[:,1];mon=rec[:,2:4].max(1)
  else:
   assert rec.shape[1]==9
   full=rec[:,1:3].max(1);mon=rec[:,3:5].max(1)
  i=amax(full);j=amax(mon)
  deficit=100*(1-mon[j]/full[i])
  assert abs(deficit-float(expected[name]['monitor_miss_pct']))<1e-7
  out.append([name,expected[name]['load'],len(t),full[i],mon[j],t[i],t[j],deficit,100*(1-full[j]/full[i]),100*(full[j]-mon[j])/full[i]])
 write('coverage','case load n full_MPa monitor_MPa t_full_s t_monitor_s miss_pct time_pct site_pct',out)
def calibration():
 z=np.load(src/'three_coordinates.npz')
 c=z['static_C'];v=z['static_V'];assert c.shape==(600,2)
 # A symmetric hull of ALL original-response targets suffices for each norm.
 y=v[ConvexHull(v).vertices]
 def gain(q):
  h=ConvexHull(np.vstack((q,-q))).equations
  # One row per support line. Max over original-response targets.
  return float(np.max((y@h[:,:2].T)/(-h[:,2])))
 bound=gain(c)
 i,j=np.triu_indices(len(c),1)
 cross=c[:,0,None]*y[:,1]-c[:,1,None]*y[:,0]
 det=c[i,0]*c[j,1]-c[i,1]*c[j,0]
 losses=np.full(len(i),np.inf)
 for start in range(0,len(i),4096):
  rows=np.arange(start,min(len(i),start+4096));rows=rows[det[rows]!=0.]
  losses[rows]=np.max(np.abs(cross[i[rows]])+np.abs(cross[j[rows]]),axis=1)/abs(det[rows])
 k=int(losses.argmin());pair=[int(i[k]),int(j[k])];assert pair==[198,417]
 assert losses[k]>bound+1.e-5 and abs(gain(c[pair])-losses[k])<1.e-9
 data=[(gain(c[pair+[n]]),n) for n in range(len(c)) if n not in pair]
 val,best=min(data)
 assert val>bound+1.e-5
 options=[('all',range(600)),('best_pair',pair),('locked_one',pair+[best]),('locked_two',pair+[411,421]),('free_three',[411,421,456])]
 result=[]
 for name,ind in options:
  g=gain(c[list(ind)])
  if name in ('free_three','locked_two'):assert abs(g-bound)<1.e-10
  result.append([name,len(ind),' '.join(map(str,ind)) if name!='all' else 'all',g,100*(g/bound-1)])
 write('gain_check','method n selected gain over_min_pct',result)
 print('gain',result,'pairs',len(i),'valid',np.isfinite(losses).sum(),'additions',len(data))
def score():
 # Compute mean across the published spatial RMSE values (not new FE).
 data=read('field_transfer')
 table=[]
 for key in ('F103844','STEEL40','CONC10','C31C70','IR120','GRADE400'):
  scores=[]
  for method in ('reuse','scalar','pair','projected'):
   e=[float(r['linear_RMSE_MPa']) for r in data if r['target']==key and r['band']=='whole' and r['method']==method]
   assert len(e)==(8 if key=='IR120' else 3)
   v=float(np.mean(e))
   row=next(r for r in read('structure_summary') if r['target']==key and r['band']=='whole' and r['method']==method)
   assert abs(float(row['mean_RMSE'])-v)<1.e-9
   scores.append(v)
  table.append([key,len(e),*scores])
 write('recheck_methods','case n reuse scalar pair projected',table)
 p=[r for r in read('calibration_three') if r['basis']=='static' and r['zone']=='inner']
 result=[]
 for load in sorted(set(t['load'] for t in p)):
  diffs=[float(next(t['point_mae'] for t in p if t['load']==load and t['method']==m)) for m in ('best_pair','minimum')]
  result.append([load,*diffs,100*(diffs[1]/diffs[0]-1)])
 write('errors_recheck','load point_mae_pair point_mae_three change_pct',result)
if __name__=='__main__':
 chronology();decompose();spatial();gap();calibration();score();print('passed')
