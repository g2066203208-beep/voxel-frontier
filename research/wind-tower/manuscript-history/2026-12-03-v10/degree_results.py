from pathlib import Path
import pandas as pd,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt,json
o=Path('outputs/工作室学位论文');plots=o/'plates';p=o/'manuscript-v8-bem.json';d=json.loads(p.read_bytes());chs={c['id']:c for c in d['chapters']}
plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':10,'axes.unicode_minus':False})
def fig(c,label,filename,title):
 b={'id':'results-'+label,'kind':'figure','text':'图'+label+'　'+title,'figure_caption_match':'图'+label+'　'+title,'figure_asset':'./degree-plates-v10/'+filename+'.png'}
 chs[c]['blocks'].append(b)
def text(c,k,t):
 chs[c]['blocks'].append({'id':'results-'+k,'kind':'text','text':t})
def captable(c,k,title,rows):
 chs[c]['blocks']+=[dict(id='caption-'+k,kind='caption',text='表'+k+'　'+title),dict(id='table-'+k,kind='table',rows=rows)]
df=pd.read_csv('outputs/简化论文定稿审阅/cases.csv');df=df[(df.branch=='BF8')&(df.wind!='-')&(df['eq']!='-')].copy();df['工况']=df.wind+'_'+df['eq']
cols=['U_m','A_ms2','tendon_delta_MPa'];names=['塔顶位移','绝对加速度','筋束拉应力增量']
def subset(n):return df[df.modes==n].set_index('工况')[cols].sort_index()
v=subset(30);r=v.rank(ascending=False,method='min').astype(int).sort_values('U_m');f,ax=plt.subplots(figsize=(6.3,5.1),layout='constrained')
im=ax.imshow(r,aspect='auto',cmap='Blues_r',vmin=.5,vmax=14.5);ax.set_xticks(range(3),names);ax.xaxis.tick_top();ax.set_yticks(range(len(r)),r.index)
for y,row in enumerate(r.to_numpy()):
 for x,val in enumerate(row):ax.text(x,y,str(val),ha='center',va='center',color='white' if val<7 else '#17212b')
for sp in ax.spines.values():sp.set_visible(False)
f.savefig(plots/'ranks.png',dpi=220,bbox_inches='tight');plt.close(f)
fig('04','4-2','ranks','设计配置下14个联合工况在三项需求中的名次（1为最大）')
rows=[['按位移保留的工况数','位移低估率（%）','加速度低估率（%）','筋束拉应力增量低估率（%）']]
for k in (1,2,3):
 chosen=r.index[:k];err=(1-v.loc[chosen].max()/v.max())*100;rows.append([str(k)]+[f'{max(y,0):.2f}' for y in err])
captable('04','4-3','按位移降序截取工况对联合响应包络的影响',rows)
text('04','ranks','表4-3在同一设计配置、相同阻尼及起震时刻下评价筛选规则。仅保留位移最大的工况，加速度包络低估'+rows[1][2]+'%；同时保留位移前两位后，两个控制记录均被选入。这里的覆盖来自同一组14个输入。第五章另用冻结的名单考察改变数值参数后的覆盖能力。')
rows=[['保留阶数','需求指标','14个工况中相对偏差范围（%）','绝对偏差最大工况']]
for n in (10,20):
 delta=100*(subset(n)/v-1)
 for col,name in zip(cols,names):
  a=delta[col];rows.append([str(n),name,f'{a.min():+.2f} ～ {a.max():+.2f}',a.abs().idxmax()])
captable('05','5-4','各联合工况相对30阶结果的截断偏差',rows)
text('05','order','表5-4逐条比较相同输入，以30阶结果为分母。20阶与30阶在绝对加速度上的差异随记录而变，表中的极值工况可用于复查截断影响。该表评价所取模态子空间内的阶数敏感性，包络差与逐记录差分别统计。')
a=pd.read_csv('outputs/混塔局部传力核验/first_crossings.csv').query('odb==0')
rows=[['接触面积损失阈值（%）','5 s内达到阈值的接缝数 / 30','最早达到阈值的高度（m）','最早时刻（s）','最低接缝时刻（s）']]
for th,g in a.groupby('threshold_pct'):
 g=g.sort_values('first_time');hit=g.dropna(subset=['first_time']);base=g[g.upper==2].first_time.iloc[0]
 rows.append([str(int(th)),str(len(hit))+' / 30',f'{(hit.iloc[0].upper-1)*3.64:.2f}' if len(hit) else '—',f'{hit.first_time.iloc[0]:.3f}' if len(hit) else '—',f'{base:.3f}' if pd.notna(base) else '—'])
captable('06','6-3','低预压整塔30道接缝在不同面积损失阈值下的首次越限',rows)
text('06','threshold','表6-3按各接缝自身的初始接触面积计算损失比例。“—”表示风载步前5 s内未达到该阈值。改变阈值可以区分最先发生的小范围脱开与随后受压面积的持续收缩；表中越限数量仅描述这一条纯风时程。')
p.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':')),encoding='utf8')


