"""Paired peak summaries by sample; rows are conditional windows, not replications."""
from pathlib import Path as P
import csv,sys,statistics as st
def read(k):return {r['key']:r for r in csv.DictReader(open(k+'_all_cases.csv',encoding='utf-8-sig'))}
def table(m):
 a,b=read('A90'),read(m)
 assert len(a)==len(b)==576 and set(a)==set(b)
 for k in a:
  for n in ['n','record','wind','event','start_s','category','deg']:assert a[k][n]==b[k][n]
 we=[k for k in a if a[k]['category']=='WE']
 e=[k for k in a if a[k]['category']=='E']
 assert len(we)==378 and len(e)==63
 bad=a['W25_30_7D05']['event']
 selections={'wind':[k for k in a if a[k]['category']=='W'],'8E':[k for k in e if a[k]['deg']=='8'],'all_E':e,'WE':we}
 for w in ('W11','W25','W50'):selections['WE_'+w]=[k for k in we if a[k]['wind']==w]
 selections.update(WE_except_R05=[k for k in we if a[k]['record']!='R05'],
   WE_except_event_D05=[k for k in we if a[k]['event']!=bad],
   WE_except_R=[k for k in we if not a[k]['record'].startswith('R')],
   WE_S_Fo_subgroup=[k for k in we if all(float(x[k]['S'])<345 and float(x[k]['Fo'])<315 for x in (a,b))])
 for event in sorted(set(a[k]['event']for k in we)):
  selections['WE_without_'+event]=[k for k in we if a[k]['event']!=event]
 result=[]
 for name,ks in selections.items():
  for reg in ['S','Fi','Fo','Ct','C22','PT_MN','M_F','top_U_m','Amax_mps2']:
   y=[float(a[k][reg])for k in ks]
   v=[float(b[k][reg])-float(a[k][reg])for k in ks]
   rel=[100*dx/ref for dx,ref in zip(v,y)if ref>1.e-8]
   row=dict(model=m,subset=name,n=len(ks),region=reg,minimum=min(v),min_key=ks[v.index(min(v))],
      median=st.median(v),maximum=max(v),max_key=ks[v.index(max(v))],
      pct_n=len(rel),median_paired_pct=st.median(rel)if rel else '')
   if reg in ['S','Fi','Fo','Ct','C22']:
    for tol,tag in [(.0001,'small'),(.1,'tenth')]:
     row['increase_'+tag]=sum(w>tol for w in v)
     row['decrease_'+tag]=sum(w< -tol for w in v)
     row['inside_'+tag]=sum(abs(w)<=tol for w in v)
   else:
    for tag in ['small','tenth']:
     for n in ['increase','decrease','inside']:row[n+'_'+tag]=''
   result.append(row)
 with P(m+'_paired_groups.csv').open('w',encoding='utf-8',newline='')as fp:
  w=csv.DictWriter(fp,list(result[0]),lineterminator='\n');w.writeheader();w.writerows(result)
 print(m,len(result))
if __name__=='__main__':
 for m in sys.argv[1:]:table(m)