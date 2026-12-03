from pathlib import Path
import json, numpy as np,pandas as pd
from scipy.stats import spearmanr
w=Path('work/v18');v=Path('work/v17/study.py').read_text(encoding='utf-8-sig')
i=v.index(' for w') if False else v.index(' def metrics(y)')
v=v[:i]+" histories[n]={k:np.ascontiguousarray(v[:,2:4]) for k,v in h.items()}\n";v=v.replace('for n in [6,7,8,9,10]:','for n in [8,9,10]:')
histories={};exec(v);w=Path('work/v18')
quakes=sorted(s['quake']);winds=sorted(s['wind']);reports=[];details=[];design_rows=[];by_station=[]
def parts(wv,ev):
 return np.array([wv@wv,ev@ev,2*(wv@ev)])
for delay in np.arange(15,75.01,.5):
 off=round(delay/dt);peaks={}
 for n,hist in histories.items():
  for wind in winds:
   for eq in quakes:
    ev=hist[eq];wv=hist[wind][off:off+len(ev)];xx=wv[:,0]+ev[:,0];zz=wv[:,1]+ev[:,1];power=xx*xx+zz*zz;ix=int(power.argmax());peaks[n,wind,eq]=(power[ix],ix)
 for wind in winds:
  for eq in quakes:
   y=peaks[8,wind,eq][0];z=peaks[10,wind,eq][0];details.append([delay,wind,eq,100*(np.sqrt(z/y)-1)])
 ctrl={n:max(((v[0],wind,eq,v[1]) for (nn,wind,eq),v in peaks.items() if nn==n)) for n in histories}
 for eq in quakes:
  for n in histories:by_station.append([delay,eq,n,np.sqrt(max(peaks[n,wind,eq][0] for wind in winds))])
 for n,c in ctrl.items():design_rows.append([delay,n,np.sqrt(c[0]),c[1]+'_'+c[2]])
 y,z=ctrl[8][0],ctrl[10][0];D=z-y;vec=[]
 for n in [8,10]:
  _,wind,eq,ix=ctrl[n]
  part=[parts(histories[j][wind][off+ix],histories[j][eq][ix]) for j in [8,10]]
  vec.extend(part[1]-part[0])
 assert sum(vec[:3])<=D+1e-12 and D<=sum(vec[3:])+1e-12
 reports.append([delay,*(ctrl[n][1]+'_'+ctrl[n][2] for n in [8,10]),*(delay+dt*ctrl[n][3] for n in [8,10]),np.sqrt(y),np.sqrt(z),100*(np.sqrt(z/y)-1),D,*vec])
df=pd.DataFrame(reports,columns='delay case8 case10 time8 time10 A8 A10 change_pct delta_sq wind8 quake8 cross8 wind10 quake10 cross10'.split());df.to_csv(w/'相位扫描.csv',index=False,encoding='utf-8-sig');pd.DataFrame(details,columns=['delay','wind','eq','change_pct']).to_csv(w/'逐记录相位.csv',index=False,encoding='utf-8-sig')
print(df[df.delay.isin([30,60])].to_string(index=False));print(df.change_pct.describe());print(df[['case8','case10']].value_counts())

design=pd.DataFrame(design_rows,columns=['delay','n','peak','control']);design['regret_pct']=100*(design.peak/design.groupby('delay').peak.transform('min')-1);design['subset']=np.where(design.delay%1==0,'integer','half');design.to_csv(w/'时序设计损失.csv',index=False,encoding='utf-8-sig');print(design.groupby(['subset','n']).regret_pct.max())

pd.DataFrame(by_station,columns=['delay','record','n','A']).to_csv(w/'分台站设计.csv',index=False)
