from pathlib import Path
import pandas as pd,numpy as np,json
from scipy.stats import spearmanr
w=Path('work/v18');prior=pd.read_csv('work/v16/截面配对结果.csv')
def features(df):
 a=df.query('L_m==.91').set_index(['time_s','upper']);b=df.query('L_m==1.82').set_index(['time_s','upper']);return pd.DataFrame(dict(error=(a.gap_native_mm-a.gap_local_mm).abs(),length_gap=(b.gap_local_mm-a.gap_local_mm).abs(),short_gap=a.gap_local_mm.abs(),length_area=(b.area_local_pct-a.area_local_pct).abs()))
train=features(prior);rows=[]
for L in [.91,1.82]:
 d=pd.read_csv(w/f't5.0_L{L}'/'bench_96.csv')
 native=pd.read_csv('outputs/混塔局部传力核验/all_native_joints.csv').query('time==5').set_index('upper')
 for j in json.loads((w/'plan.json').read_text())['test_upper']:
  a=d[d.upper==j].set_index('step');v=a.loc['LOW_PRELOAD']
  rows.append(dict(time_s=5.,upper=j,L_m=L,area_local_pct=100*v.CAREA_m2/a.loc['CENTER'].CAREA_m2,gap_local_mm=v.max_gap_mm,gap_native_mm=max(0,native.loc[j].native_max_COPEN_mm)))
test=features(pd.DataFrame(rows));report=[]
for k in ['length_gap','short_gap','length_area']:
 slope=train[k]@train.error/(train[k]@train[k]);test[k+'_prediction']=slope*test[k];report.append(dict(indicator=k,slope=slope,rho=spearmanr(test[k],test.error).statistic,worst_pred=int(test[k].idxmax()[1]),worst_actual=int(test.error.idxmax()[1]),MAE=float(abs(test[k+'_prediction']-test.error).mean())))
test.to_csv(w/'留出接缝.csv',encoding='utf-8-sig');pd.DataFrame(report).to_csv(w/'判据检验.csv',index=False,encoding='utf-8-sig');print(test);print(report)
