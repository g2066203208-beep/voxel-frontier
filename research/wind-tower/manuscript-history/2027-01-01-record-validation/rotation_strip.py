"""Layer contribution to the outer-minus-inner rotation on a common 0.70 m physical strip.
The two quadratures use the same displacement field. No rescaling of loads.
"""
from pathlib import Path as P
import csv,sys,statistics as st
def read(p):
 with P(p+'.csv').open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def dump(n,table):
 with P(n+'.csv').open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.DictWriter(f,list(table[0]),lineterminator='\n');w.writeheader();w.writerows(table)
def analyse(prefix,models):
 result=[];raw=[];summary=[]
 for m in models:
  source=read(m+'_mesh_layers')
  data=read(m+'_compatibility')
  controls=read(m+'_mesh_check')
  assert len(controls)==21 and len(set(z['record']for z in controls))==21
  for c in controls:
   rec=c['record'];N=int(c['layers']);assert N in (4,8)
   original=[x for x in source if x['record']==rec and x['source']=='reconstructed']
   d=[x for x in data if x['record']==rec and x['layer']!='all']
   assert len(original)==len(d)==N and all(abs(float(x['t_s'])-float(c['at_M_s']))<1.e-6 for x in d)
   outer=float(c['outer_urad']);inner=float(c['inner_urad']);full=outer-inner
   assert abs(full)>.001
   cap=dict(model=m,form=c['form'],layers=N,record=rec,t_s=c['at_M_s'],MF=c['MF_magnitude'])
   pieces=[]
   for x,y in zip(original,d):
    assert int(x['j'])==int(y['layer'])
    for f,g in [('outer','outside'),('inner','inside'),('area','area_fit')]:
     assert abs(float(x[f])-float(y[g]))<1e-5
    a=float(x['outer']);b=float(x['inner']);dh=2.8/N
    h=float(x['mid_m']);assert abs(h-109.2-(int(x['j'])-.5)*dh)<1e-7
    z=dict(**cap,low=round(h-dh*.5,3),high=round(h+dh*.5,3),outer=a,inner=b,whole=float(x['area']),gap=a-b,share_pct=100*(a-b)/full)
    raw.append(z);pieces.append(z)
   assert abs(sum(x['gap']for x in pieces)-full)<.00001
   def band(name,start,stop):
    q=[x for x in pieces if x['low']>=start and x['high']<=stop]
    assert len(q)==N//4
    return sum(x[name]for x in q)
   fo=band('outer',111.3,112.0);fi=band('inner',111.3,112.0)
   result.append(dict(**cap,full_outer=outer,full_inner=inner,full_gap=full,top_outer=fo,top_inner=fi,top_gap=fo-fi,share_pct=100*(fo-fi)/full,absolute_pct=100*abs(fo-fi)/sum(abs(band('gap',a,b))for a,b in [(109.2,109.9),(109.9,110.6),(110.6,111.3),(111.3,112.0)]),opposed=int(fo*fi<0),below_gap=full-(fo-fi)))
  sample=[x for x in result if x['model']==m]
  z=dict(model=m,form=sample[0]['form'],layers=sample[0]['layers'],n=len(sample),opposed=sum(q['opposed']for q in sample))
  for key in ['share_pct','absolute_pct','full_gap','top_gap','top_inner','top_outer']:
   for name,op in [('min',min),('median',st.median),('max',max)]:
    z[key+'_'+name]=op(q[key]for q in sample)
  summary.append(z)
  print(m,z['n'],z['opposed'],*[round(z[k],5)for k in ('share_pct_min','share_pct_median','share_pct_max','absolute_pct_median')])
 for n,t in [('layers',raw),('records',result),('summary',summary)]:dump(prefix+'_'+n,t)
if __name__=='__main__':analyse(sys.argv[1],sys.argv[2:])
