"""Common times across designs. Use the complete within-1% tick sets, never interpolate.
Post-hoc diagnostic, not predictive selection. All comparisons use the same time origin.
"""
from pathlib import Path as P
import sys,itertools,math,csv,collections,statistics as st
regions=['S','Fi','Fo','Ct']
def read(n):
 with P(n+'.csv').open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def wr(path,fields):
 assert fields
 with P(path+'.csv').open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.DictWriter(f,fields[0].keys(),lineterminator='\n');w.writeheader();w.writerows(fields)
def tables(code):
 info={r['key']:r for r in read(code+'_all_cases')if r['category']=='WE'}
 assert len(info)==378
 ticks={k:{} for k in info}
 for w in ['W11','W25','W50']:
  for q in read(code+'_'+w+'_simultaneous'):
   k=q['key']
   if k not in info:continue
   assert q['case']==code and info[k]['wind']==w
   i=int(q['tick']); assert i not in ticks[k]
   assert abs(float(info[k]['start_s'])+.005*i-float(q['t_s']))<1e-7
   assert 0<=i<int(info[k]['n'])
   peaks=tuple(float(info[k][m])for m in regions)
   y=tuple(float(q[m])for m in regions)
   loss=max(1-v/u for u,v in zip(peaks,y))
   assert min(peaks)>0 and -1e-8<=loss<=.01+1e-8
   ticks[k][i]=(100*max(0.,loss),*y)
  for r in read(code+'_'+w+'_overlap'):
   k=r['key']
   if k in info:assert int(r['n_all'])==len(ticks[k])
 a={r['key']:r for r in read(code+'_time_choices')if r['category']=='WE'}
 for k,d in ticks.items():
  assert int(a[k]['proved_minimum'])==(1 if d else 2)
  if d:assert abs(min(v[0]for v in d.values())-float(a[k]['largest_deficit_pct']))<2e-7
 return info,ticks
def direction(v,cut):return (v>cut)-(v< -cut)
def examine(codes,destination):
 assert codes[0]=='A90'and len(set(codes))==len(codes)and len(codes)>=2
 raw={m:tables(m)for m in codes}
 base=raw['A90'][0];fixed=('category','wind','eq','record','event','deg','shift_s','start_s','n')
 for m,(d,t)in raw.items():
  assert set(d)==set(base)
  for k in base:assert all(d[k][f]==base[k][f]for f in fixed)
 out=[];rec=[];stats=[];gaps=[]
 groups=[codes[:1]+[m]for m in codes[1:]]
 if len(codes)>2:groups.append(codes)
 for group in groups:
  name='+'.join(group)
  for k,b in base.items():
   fields={m:raw[m][1][k]for m in group}
   multi=[m for m in group if not fields[m]]
   ok=sorted(set.intersection(*[set(a)for a in fields.values()]))
   meta=dict(designs=name,key=k,wind=b['wind'],record=b['record'],event=b['event'],deg=b['deg'],onset=b['shift_s'])
   classif='common' if ok else ('separate' if not multi else 'multiple')
   choice=None;score=None;second=None
   if ok:
    score,choice=min((max(r[i][0]for r in fields.values()),i)for i in ok)
    second=float(b['start_s'])+.005*choice
   out.append(dict(**meta,status=classif,rejected_self='+'.join(multi),n_intersection=len(ok),tick=choice,second=second,worst_deficit_pct=score))
   if not ok:continue
   for m in group[1:]:
    v=fields[m];u=fields['A90']
    for j,r in enumerate(regions,1):
     actual=float(raw[m][0][k][r])-float(b[r])
     vals=[v[i][j]-u[i][j]for i in ok]
     X=u[choice][j];Y=v[choice][j];same=Y-X
     d0=float(b[r])-X;d1=float(raw[m][0][k][r])-Y
     assert abs(same-actual-(d0-d1))<1e-9
     z=dict(**meta,modified=m,component=r,tick=choice,time_s=second,max_miss=score,n_common=len(ok),base_peak=b[r],modified_peak=raw[m][0][k][r],correct_delta=actual,base_read=X,modified_read=Y,same_time_delta=same,base_deficit=d0,mod_deficit=d1,error=same-actual,minimum_delta=min(vals),maximum_delta=max(vals))
     for lim,post in [(.0001,'small'),(.1,'tenth')]:
      a=direction(actual,lim);p=direction(same,lim)
      z.update({post+'_opposite':int(a*p<0),post+'_any_opposite':int(any(a*direction(x,lim)<0 for x in vals)),post+'_all_opposite':int(all(a*direction(x,lim)<0 for x in vals)),post+'_stable':int(a!=0 and all(a==direction(x,lim)for x in vals))})
     rec.append(z)
  for w in ['W11','W25','W50','WE']:
   R=[r for r in out if r['designs']==name and (w=='WE'or r['wind']==w)]
   K=collections.Counter(r['status']for r in R)
   assert sum(K.values())==(378 if w=='WE'else 126)
   stats.append(dict(designs=name,wind=w,n=len(R),one_each=K['common']+K['separate'],common=K['common'],disjoint=K['separate'],one_insufficient=K['multiple'],one_tick=sum(r['n_intersection']==1 for r in R),median_size=st.median(r['n_intersection']for r in R if r['n_intersection'])))
  for m in group[1:]:
   for c in regions:
    z=[r for r in rec if r['designs']==name and r['modified']==m and r['component']==c]
    counts={k:sum(r[k]for r in z)for k in z[0]if k.startswith(('small_','tenth_'))}
    high=max(z,key=lambda r:abs(r['error']))
    gaps.append(dict(designs=name,modified=m,component=c,n=len(z),**counts,maximum_absolute_error=abs(high['error']),worst_key=high['key']))
 for tag,t in [('windows',out),('readings',rec),('groups',stats),('counts',gaps)]:
  wr(destination+'_'+tag,t)
 for r in stats:
  if r['wind']=='WE':print(r)
 for r in gaps:
  if r['component']=='Fo':print(r['designs'],r['modified'],r['n'],*[r[k]for k in ('small_opposite','tenth_opposite','tenth_any_opposite','tenth_all_opposite','worst_key')])
if __name__=='__main__':examine(sys.argv[2:],sys.argv[1])
