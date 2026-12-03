from pathlib import Path
import pandas as pd, numpy as np
w=Path('work/v19');results=[];validation=[]
for xi in [.005,.01,.02]:
 for suite in ['base','external']:
  d=(Path('work/v18')/('external' if suite=='external' else '')) if xi==.01 else w/(str(xi)+'_'+suite)
  a=pd.read_csv(d/'时序设计损失.csv')
  assert len(a)==363 and a[['n','delay']].drop_duplicates().shape[0]==363 and a.delay.nunique()==121
  peaks=a.pivot(index='delay',columns='n',values='peak')
  for label,xx in [('all',peaks),('integer',peaks[peaks.index%1==0]),('half',peaks[peaks.index%1!=0])]:
   loss=(xx.div(xx.min(axis=1),axis=0)-1).max()*100
   q=loss.sort_values();ratio=np.sqrt((1+q.iloc[1]/100)/(1+q.iloc[0]/100))
   results.append([xi,suite,label,*loss,*xx.max(),int(q.index[0]),int(xx.max().idxmin()),(ratio-1)/(ratio+1)*100])
  if suite=='external':
   raw=pd.read_csv(d/'分台站设计.csv')
   for name,z in raw.groupby('record'):
    p=z.pivot(index='delay',columns='n',values='A');loss=(p.div(p.min(axis=1),axis=0)-1).max()*100
    validation.append([xi,name,*loss,int(loss.idxmin())])
out=pd.DataFrame(results,columns='damping suite grid R8 R9 R10 A8 A9 A10 regret_best peak_best sufficient_error_pct'.split());out.to_csv(w/'design-comparison.csv',index=False)
pd.DataFrame(validation,columns='damping station R8 R9 R10 best'.split()).to_csv(w/'station-check.csv',index=False)
print(out[out.grid=='all'].round(4).to_string(index=False));print(validation)
