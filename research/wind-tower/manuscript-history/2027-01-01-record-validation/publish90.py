"""Time-coincidence of actual stresses at the transition.
The four stress traces each use a spatial search. The possible existence
of a common time is checked independently of nine preassigned choices.
A conditional window is not an independent physical earthquake.
"""
from pathlib import Path as P
import numpy as np,pandas as pd,sys
zones=['S','Ct','Fi','Fo']
options=['topU','MF','C31_rotation','localRotation','S','Ct','Fi','Fo','Mbase']
def read(c,f):
 rows=[pd.read_csv(c+'_'+k+'_'+f+'.csv') for k in ['E','W11','W25','W50']]
 return pd.concat(rows,ignore_index=True)
def time_summary(c):
 a=pd.read_csv(c+'_all_cases.csv').set_index('key');assert len(a)==576 and a.index.is_unique
 a=a.loc[(a.category.isin(['WE','W']))|((a.category=='E')&(a.deg==8))]
 assert len(a)==402,list(a.category.unique())
 k=a.index
 r=read(c,'range').set_index('key').loc[k]
 o=read(c,'overlap').set_index('key').loc[k]
 q=read(c,'triggers')
 # localRotation in the pre-existing files spans only 112.0-112.1 m.
 # C31_rotation and ring_time span the 2.8 m concrete segment, 109.2-112.0 m.
 rot=read(c,'rotation')
 ring=rot[rot.indicator=='ring_time'].set_index('key').loc[k]
 check=rot[rot.indicator=='M_time'].set_index('key').loc[k]
 add=ring[['model','t_s','four_within_1pct']].rename(columns={'t_s':'time_s'}).copy()
 add['tick']=np.rint((ring.t_s-a.start_s)/.005).astype(int)
 add['trigger']='C31_rotation'
 add['simultaneous_count']=0
 for z in zones:
  add[z+'_MPa']=ring[z+'_read_MPa']
  add['simultaneous_count']+=(ring[z+'_loss_pct']<=1.).astype(int)
 assert np.array_equal(add.simultaneous_count==4,ring.four_within_1pct.astype(bool))
 assert np.max(abs(ring.t_M_s-a.M_F_s))<.000001
 assert np.max(abs(check.t_M_s-a.M_F_s))<.000001
 q=pd.concat([q,add.reset_index()],ignore_index=True)
 flags=q.pivot(index='key',columns='trigger',values='tick').loc[k,options]
 peaks=r[[s+'_peak'for s in zones]].to_numpy()
 increments=r[[s+'_gain'for s in zones]].to_numpy()
 assert abs(peaks-a[zones].to_numpy()).max()<1e-5
 yes=r.eligible.to_numpy()
 n=len(a)
 scores={};complete=[]
 for m in options:
  h=q.loc[q.trigger==m].set_index('key').loc[k]
  values=h[[s+'_MPa'for s in zones]].to_numpy()
  d=peaks-values
  assert d.min()>-1e-5
  vt=100*d/peaks
  vg=np.divide(d*100,increments,out=np.full_like(d,np.nan),where=yes[:,None])
  assert np.array_equal((vt.max(1)<=1.),(h.simultaneous_count==4).to_numpy())
  scores[m]=dict(total=vt,gain=vg)
  block=a[['category','wind','deg','event','record','shift_s']].copy()
  block['method']=m;block['time']=h.time_s;block['eligible']=yes;block['same_four']=o.equal_maximum_tick
  for j,v in enumerate(zones):block[v+'_total']=vt[:,j];block[v+'_gain']=vg[:,j]
  block['total_max_pct']=vt.max(1);block['gain_max_pct']=vg.max(1)
  block['any_total_1']=r.hit_10;block['any_gain_1']=r.hit_gain10
  complete.append(block.reset_index())
 assert np.array_equal(o.n_all>0,r.hit_10)
 feat=[];summ=[]
 filters={'8E':(a.category=='E')&(a.deg==8),'W':a.category=='W','WE':a.category=='WE'}
 for w in ('W11','W25','W50'):
  filters[w]=(a.category=='WE')&(a.wind==w)
 for label,mask in filters.items():
  assert mask.sum()>0,label
  for typ in ('total','gain'):
   part=mask.to_numpy().copy()
   if typ=='gain':part &= yes
   count=int(part.sum());assert count>0
   rating={m:np.max(scores[m][typ][part],axis=1)for m in options}
   for level,t in ((.1,'01'),(.5,'05'),(1.,'10')):
    exact=r[('hit_'if typ=='total'else'hit_gain')+t].to_numpy()[part]
    hit={m:v<=level for m,v in rating.items()}
    assert all(np.all(exact[h])for h in hit.values())
    U,L,M=hit['topU'],hit['C31_rotation'],hit['MF']
    row=dict(model=c,group=label,n_windows=int(mask.sum()),basis=typ,n=int(part.sum()),percent=level,
       exact_tick=int(o.equal_maximum_tick.to_numpy()[part].sum()),possible=int(exact.sum()),
       **{m:int(h.sum())for m,h in hit.items()},
       both=int((U&L).sum()),U_only=int((U&~L).sum()),local_only=int((~U&L).sum()),
       neither_but_possible=int((exact&~U&~L).sum()),impossible=int((~exact).sum()),
       same_M_and_local=int((M&L).sum()),same_tick_M_and_local=int(np.sum((flags.MF==flags.C31_rotation).to_numpy()[part])),
       any_local_stress=int(np.sum(np.logical_or.reduce([hit[m]for m in zones]))))
    assert sum(row[f]for f in ['both','U_only','local_only','neither_but_possible','impossible'])==row['n']
    summ.append(row)
   for m,level in rating.items():
    ix=level.argmax();sub=a.loc[part]
    feat.append(dict(model=c,group=label,basis=typ,method=m,n=count,median_pct=np.median(level),
     max_pct=level[ix],control=sub.index[ix],zone=zones[np.argmax(scores[m][typ][part][ix])]))
 for name,tab in [('outcomes',pd.DataFrame(summ)),('severity',pd.DataFrame(feat)),('four_readings',pd.concat(complete,ignore_index=True))]:
  tab.to_csv(c+'_'+name+'.csv',index=False,float_format='%.10g',lineterminator='\n')
 print(c,len(k),'windows',len(summ),'rows')
if __name__=='__main__':
 for c in sys.argv[1:]:time_summary(c)