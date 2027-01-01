"""Four wall configurations. Diagnose a changing maximizer, with both orders and
signed terms. Model axes X,Z horizontal and Y up. Unit MPa.
The case chosen after inspecting model outputs is explanatory, not predictive.
"""
from pathlib import Path as P
import csv, numpy as np,statistics as st,collections
from response import fields,sliceidx,vm,csvout,dump,js
from sections90 import stress_positions
from batch90 import Inputs,definition
from effect90 import dot
from scipy.spatial import cKDTree
def read(x):
 with P(x+'.csv').open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
mods=['A90','S90','B90','T90']
src='S90B90T90_all'
def process():
 ef={(r['case'],r['key']):r for r in read(src+'_effects')if r['metric']=='Fo'}
 rv={(r['case'],r['key']):r for r in read(src+'_rivals')if r['metric']=='Fo'}
 cases=[r for r in read('factor_cases') if r['category']=='WE' and r['region']=='Fo']
 assert len(cases)==378
 audit=[]
 for x in cases:
  key=x['key'];cols=('fixed','spatial','timing');alt=('fixed','alternate_time','alternate_space')
  y=[ef[m,key] for m in mods[1:]];u=[rv[m,key]for m in mods[1:]]
  get=lambda a:float(x[a])
  move=lambda k:float(y[2][k])-float(y[1][k])-float(y[0][k])
  corr=get('interaction')-get('fixed')
  assert abs(corr-move('delta_relocation'))<1.e-5
  assert abs(corr-move('space_first')-move('time_after_space'))<1.e-5
  assert abs(corr-move('space_after_time')-move('time_first'))<1.e-5
  assert all(float(r['delta_relocation'])>=-5e-6 for r in y)
  biggest=lambda order:max(order,key=lambda k:abs(get(k)))
  rank1=biggest(cols);rank2=biggest(alt)
  high=get('original')+max([0.]+[get(k)for k in ['steel','concrete','combined']])
  assert abs(high-max(get('original'),*[float(r['peak'])for r in y]))<1.e-5
  audit.append(dict(**x,remaining=corr,largest1=rank1,largest2=rank2,space_both=int(rank1=='spatial'and rank2=='alternate_space'),
   any_changed_ip=int(any(int(r['peak_point_changed']) for r in u)),any_opposite=int(any(int(r['mirror'])for r in u)),
   max_outer_MPa=high,any_time_change=int(any(abs(float(r['delta_s']))>.0025 for r in y))))
 out=[]
 for name,grp in [('all',audit),('without_R05',[a for a in audit if a['record']!='R05']),('below_315',[a for a in audit if a['max_outer_MPa']<=315]),('both_rules',[a for a in audit if a['record']!='R05' and a['max_outer_MPa']<=315])]:
  for threshold in [.05,.1,.2,.5,1.]:
   zz=[a for a in grp if abs(float(a['interaction']))>threshold]
   assert len(zz)>0
   out.append(dict(selection=name,threshold=threshold,n=len(grp),above=len(zz),space_both=sum(r['space_both']for r in zz),at_least_one_move=sum(r['any_changed_ip']for r in zz),any_opposite=sum(r['any_opposite']for r in zz),
    first_time_changes=sum(r['any_time_change']for r in zz),fixed_above=sum(abs(float(r['fixed']))>threshold for r in zz),
    largest=max(abs(float(r['interaction']))for r in zz),key_largest=max(zz,key=lambda r:abs(float(r['interaction'])))['key']))
 csvout('factor_movement.csv',audit);csvout('factor_subsets.csv',out)
 for r in out:
  if r['threshold']==.1:print(r,flush=True)
 return ef,out
def field(ef,k):
 with np.load(src+'_slices.npz',allow_pickle=False)as f:
  j=list(f['keys']).index(k);l=list(f['metrics']).index('Fo')
  assert list(f['codes'])==mods
  Q=f['Q'][j,:,l]
 case=definition(k)
 parsed=[ef[m,k] for m in mods[1:]]
 p=parsed[0];ref=int(p['ip0']);t=float(p['ta']);tick=round((t-case['start_s'])*200)
 assert abs(t-case['start_s']-.005*tick)<1.e-7
 y=[];ph=[];out=[];pts=[];checks=[]
 for i,m in enumerate(mods):
  d,g,ns,S=fields(m);sl=sliceidx(ns,'F')
  coords=stress_positions(m,g)[0]['F']
  geom=g['F_x'][g['F_e']].mean(1)
  ids=np.flatnonzero(np.repeat(np.hypot(geom[:,0],geom[:,2])>=2.35,8));assert len(ids)==20736
  if not i:
   X=coords
   ang=np.degrees(np.arctan2(X[:,2],X[:,0]))%360
   tree=cKDTree(X[ids]);ex,local=tree.query(X[ref]*np.array([-1,1,-1]));assert ex<1e-6
   opp=int(ids[local])
  else:assert np.array_equal(coords,X)
  # Reload the wind and both horizontal ground motion increments.
  fresh=Inputs([m],False).get(case)[0][m][0][:,tick].copy()
  assert np.max(abs(fresh-Q[i]))<2e-10
  pt=g['PT_BALANCE'][sl].astype(float)*1e-6
  gr=g['Gravity'][sl].astype(float)*1e-6
  v=np.zeros_like(gr)
  v[ids]=np.einsum('i,ijk->jk',fresh,S[:,sl,:][:,ids,:].astype(float))*1e-6
  tot=vm(gr+v);ip=int(ids[tot[ids].argmax()])
  val=float(p['value0']if i==0 else parsed[i-1]['at_time0'])
  assert abs(tot[ip]-val)<1.e-5 and ip==(ref if not i else int(parsed[i-1]['ip_at_t0']))
  # Direct energy identity applied to two locations in the same aligned coordinate frame.
  dsum=(gr+v)[ref]+(gr+v)[opp]
  def term(z):return float(dot(dsum,z[ref]-z[opp])/(tot[ref]+tot[opp]))
  parts=[term(z)for z in [pt,gr-pt,v]]
  assert abs(sum(parts)-tot[ref]+tot[opp])<1.e-8
  row=dict(key=k,model=m,ref_s=t,first_deg=ang[ref],second_deg=ang[opp],first_total=tot[ref],second_total=tot[opp],
      gap=tot[ref]-tot[opp],same_time_angle=ang[ip],same_time_max=tot[ip],model_peak=float(p['value0']if not i else parsed[i-1]['peak']),
      model_peak_s=float(t if not i else parsed[i-1]['peak_s']),first_PE=float(g['Gravity_PEEQ_F'].reshape(-1)[ref]),second_PE=float(g['Gravity_PEEQ_F'].reshape(-1)[opp]))
  out.append(row)
  for kind,ip0 in [('original',ref),('opposite',opp)]:
   record=dict(key=k,model=m,point=kind,element=ip0//8+1,ip=ip0%8+1,t_s=t,theta=ang[ip0],radius=np.hypot(X[ip0,0],X[ip0,2]),y=X[ip0,1])
   for nm,z in [('prestress',pt),('gravity',gr-pt),('increment',v),('total',gr+v)]:
    record.update({nm+'_'+j:value for j,value in zip(('11','22','33','12','13','23'),z[ip0])})
   record['VM']=tot[ip0];pts.append(record)
  if i==0:
   y0=tot.copy();g0=gr.copy();v0=v.copy();pt0=pt.copy()
  else:
   u=(g0+v0)+(gr+v)
   r0=[]
   for j0 in [ref,opp]:
    aa=[float(dot(u[j0],b[j0])/(tot[j0]+y0[j0]))for b in [pt-pt0,gr-pt-(g0-pt0),v-v0]]
    assert abs(sum(aa)-tot[j0]+y0[j0])<1e-8
    r0.append(np.asarray(aa))
   diff=r0[0]-r0[1]
   assert abs(diff.sum()-row['gap']+out[0]['gap'])<1.e-8
   checks.append(dict(key=k,model=m,t_s=t,prestress=diff[0],gravity=diff[1],dynamic=diff[2],gap_change=diff.sum()))
  ad=np.round(ang[ids],3)
  for a in np.unique(ad):
   z=ids[ad==a];r=z[tot[z].argmax()]
   ph.append(dict(key=k,model=m,t_s=t,angle_deg=ang[r],VM=tot[r],element=r//8+1,ip=r%8+1))
  print(m,*[round(float(row[r]),5)for r in ['first_total','second_total','gap','same_time_max','model_peak','first_PE','second_PE']],flush=True)
 assert len(ph)==4*432 and len(checks)==3 and len(pts)==8
 for nm,z in [('arc',ph),('pair',out),('stage',checks),('tensor',pts)]:csvout('factor_'+nm+'.csv',z)
if __name__=='__main__':
 a,b=process()
 k=next(t['key_largest']for t in b if t['threshold']==.1 and t['selection']=='both_rules')
 assert k=='W11_30_8R03'
 field(a,k)