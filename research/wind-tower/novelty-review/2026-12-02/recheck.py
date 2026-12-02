from pathlib import Path
import json,zipfile,io,hashlib,requests
import pandas as pd
import numpy as np
out=Path(__file__).resolve().parent
prefix='https://raw.githubusercontent.com/g2066203208-beep/voxel-frontier/5cb6697920597b1feeec7097dcd1b17bfc4ca147/public/thesis-studio/inp-archive/'
def archive(path):
 r=requests.get(prefix+path,timeout=80);r.raise_for_status();return zipfile.ZipFile(io.BytesIO(r.content))
z=archive('R57_MODAL_SCREEN_V2/results.zip');s=pd.read_csv(z.open('screen.csv'));s['case']=s.wind+'_'+s['eq'];groups=['modes','damping','onset_s'];rows=[];rr=[]
for key in ('postU','postA','postV','commonU','commonA','commonV'):
 b=s.query('modes==30 and damping==.01 and onset_s==30');fixed=b.loc[b[key].idxmax(),'case']
 for pars,d in s.groupby(groups):
  rank=d.sort_values(key,ascending=False);peak=rank.iloc[0][key];gap=100*(1-rank.iloc[1][key]/peak)
  for cut in [0,.1,.5,1,2,5]:
   c=rank.loc[rank[key]>=peak*(1-cut/100),'case'];rr.append([key,*pars,cut,peak,gap,rank.iloc[0]['case'],len(c),' '.join(c)])
  rows.append([key,*pars,fixed,100*(1-d.set_index('case').at[fixed,key]/peak),' '.join(rank.loc[rank[key]==peak,'case'])])
pd.DataFrame(rr,columns=['指标','阶数','阻尼','起震秒','距冠军百分比','峰值','前二间距百分比','第一','入选数','入选工况']).to_csv(out/'阈值逐组复算.csv',index=False,encoding='utf-8-sig')
pd.DataFrame(rows,columns=['指标','阶数','阻尼','起震秒','基准候选','相对少报百分比','全部精确冠军']).to_csv(out/'错选与并列复算.csv',index=False,encoding='utf-8-sig')
old=archive('R57_MODAL_SCREEN_20261202/results.zip');ws=np.load(old.open('histories/1ETM_FULL.npz'))['U_XZ'][12000:28000];times={}
for k in sorted(s['eq'].unique()):
 e=np.load(old.open('histories/'+k+'.npz'))['U_XZ'][:16000];a=np.linalg.norm(ws+e,axis=1);times[k]=[int(a.argmax())*.005,float(a.max())]
assert len(s)==378 and len(pd.read_csv(z.open('baseline.csv')))==25 and all(t[0]==0 for t in times.values())
(out/'原时程并列检验.json').write_text(json.dumps(times,indent=1),encoding='utf8')
