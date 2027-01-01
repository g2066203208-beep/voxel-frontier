"""Portable audit. Takes published rows only. No Abaqus or third-party packages.
Run python check_common_grid.py in the folder containing the CSV files.
"""
from read_ring import table,vm,sub,plus,fvec,bilinear
from collections import defaultdict,Counter
import statistics as st,json,sys,math,csv
from pathlib import Path
def audit(stem,tag):
 states=table(stem+'_states.csv');tensor=table(stem+'_tensors.csv')
 effects=table(stem+'_pairs.csv');stats=table(stem+'_contrast.csv')
 pairs=table(tag+'_pairs.csv')
 grids=[('AB90','A90','B90'),('R90','RA9','RB9'),('I90','IA9','IB9')][:len(pairs)//21]
 err=[]
 def ck(x,y):
  d=abs(float(x)-float(y));assert d<3.e-6,(x,y)
  err.append(d)
 def v(j):return float(j)
 sm={(r['model'],r['record']):r for r in states}
 tv={}
 for r in tensor:
  k=r['record'];q=r['model']
  m=sm[q,k];which=r['point']
  x,y,z=[fvec(r,l0)for l0 in ('tension','gravity','earthquake')];total=plus(plus(x,y),z)
  ck(vm(total),r['stress_eq']);ck(r['stress_eq'],m['first'if which=='reference'else'opposite'])
  ck(r['t_s'],sm['A90',k]['t_peak'])
  tv[q,k,which]=(x,y,z,total)
  if which=='reference':
   for a,b in zip((vm(x),vm(plus(x,y)),vm(z)),('ref_vm_PT','ref_vm_G','ref_vm_D')):ck(a,m[b])
   assert r['element']==sm['A90',k]['element']and r['ip']==sm['A90',k]['ip']
  else: assert abs((float(r['angle'])-float(m['angle']))%360-180)<1.e-5
 assert len(sm)*2==len(tv)==len(tensor) and len(sm)==len(states)==len(grids)*42
 for u in states:
  ck(v(u['first'])-v(u['opposite']),u['gap'])
  ck(v(u['first'])+v(u['location'])+v(u['time']),u['peak'])
  assert min(v(u['location']),v(u['time']))>=-2.e-6
  if u['record']=='R02':assert v(u['R02_direct_max_error'])<2.e-5
 eq={}
 for r in effects:
  a,b,k=r['base'],r['after'],r['record']
  eq[a,b,k]=r
  part={}
  for name in ('reference','opposite'):
   x=tv[a,k,name];y=tv[b,k,name]
   part[name]=[bilinear(plus(x[-1],y[-1]),sub(w,u))/(vm(x[-1])+vm(y[-1]))for u,w in zip(x[:3],y[:3])]
  for key,w1,w2 in zip(('PT','G','dyn'),part['reference'],part['opposite']):
   ck(r['fixed_'+key],w1);ck(r['gap_'+key],w1-w2)
  for key in ('first','opposite','gap','location','time','peak','mean_at_t'):ck(r[key],v(sm[b,k][key])-v(sm[a,k][key]))
  ck(v(r['peak']),sum(part['reference'])+v(r['location'])+v(r['time']))
 for j,a,b in grids:
  for r in [u for u in pairs if u['pair']==j]:
   k=r['record'];t=eq[a,b,k]
   ck(r['Fo_diff'],t['peak']);ck(r['Fo_t0'],sm[a,k]['t_peak']);ck(r['Fo_t1'],sm[b,k]['t_peak'])
 for q in stats:
  k=q['record'];_,a,b=next(r for r in grids if r[0]==q['grid'])
  ck(q['peak'],v(eq[a,b,k]['peak'])-v(eq['A90','B90',k]['peak']))
  ck(q['peak'],v(eq['B90',b,k]['peak'])-v(eq['A90',a,k]['peak']))
  ck(v(q['new_gap'])-v(q['original_gap']),sum(v(q[l])for l in ('initial_change','gravity_change','seismic_change')))
  ck(q['peak'],v(q['first'])+v(q['location'])+v(q['time']))
 out=[];subs=[]
 for j,a,b in grids:
  g=[r for r in effects if r['base']==a and r['after']==b]
  assert len(g)==21
  A=[q for q in pairs if q['pair']==j]
  assert len(A)==21
  for lvl in ('all','F','D','R'):
   zz=[r for r in g if lvl=='all'or r['record'][0]==lvl]
   for col in ['first','opposite','gap','mean_at_t','peak','fixed_PT','fixed_G','fixed_dyn','location','time']:
    y=[v(r[col])for r in zz]
    out.append(dict(grid=j,level=lvl,quantity=col,n=len(y),lower=sum(x<-.0001 for x in y),
     upper=sum(x>.0001 for x in y),lower_tenth=sum(x<-.1 for x in y),upper_tenth=sum(x>.1 for x in y),
     average=st.mean(y),median=st.median(y),smallest=min(y),largest=max(y)))
  for item in ['Ct_diff','C22avg_diff','Fo_diff','Fi_diff','zone_outer_loc_PT','zone_outer_loc_total','zone_outer_fit_total','MF_magnitude_diff']:
   subsets=[('all',A),('without_D05',[r for r in A if r['record']!='D05']),('without_R05',[r for r in A if r['record']!='R05']),
    ('outer_below_315',[r for r in A if max(float(r['Fo_0']),float(r['Fo_1']))<=315])]
   for desc,zz in subsets:
    ys=[float(r[item]) for r in zz]
    subs.append(dict(grid=j,selection=desc,quantity=item,n=len(ys),lower=sum(vv<-.0001 for vv in ys),
     higher=sum(vv>.0001 for vv in ys),lower_tenth=sum(vv<-.1 for vv in ys),higher_tenth=sum(vv>.1 for vv in ys),
     median=st.median(ys),average=st.mean(ys)))
 def save(s,t):
  with open(s,'w',encoding='utf-8-sig',newline='')as g:
   writer=csv.DictWriter(g,list(t[0]),lineterminator='\n');writer.writeheader();writer.writerows(t)
 save(stem+'_summary.csv',out);save(stem+'_subsets.csv',subs)
 z=dict(models=len(grids)*2,records=21,states=len(sm),directions=len(tensor),pairs=len(effects),comparisons=len(err),
  max_absolute_discrepancy=max(err),max_field_error_R02_MPa=max(float(r['R02_direct_max_error'])for r in states if r['record']=='R02'),passed=True)
 Path(stem+'_check.json').write_text(json.dumps(z,indent=1)+'\n');print(z)
if __name__=='__main__':audit(*(sys.argv[1:] or ['common_grid','grid']))
