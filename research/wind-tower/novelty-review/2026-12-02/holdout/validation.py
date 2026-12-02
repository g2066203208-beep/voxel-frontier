"""Usage: python validation.py R56_ALL_CASES_DELIVERY.zip V2_extracted_directory"""
from pathlib import Path
import os, sys, json, hashlib, itertools, time, ast
os.environ['OPENBLAS_NUM_THREADS']='1'
import pandas as pd
import numpy as np
out=Path(__file__).resolve().parent
v2=Path(sys.argv[2]).resolve()
source=v2/'study.py'
sha=lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
# Load exactly the published input parsing and modal functions, before the V2 batch driver.
module=ast.parse(source.read_text(encoding='utf8'))
end=next(i for i,node in enumerate(module.body) if isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Name) and node.targets[0].id=='dt')
module.body=module.body[:end]
metrics=['postU','postA','postV']
group=['modes','damping','onset_s']
train=pd.read_csv(v2/'screen.csv')
def matrices(df):
 df=df.assign(case=df.wind+'_'+df['eq'])
 return [df.pivot(index=group,columns='case',values=m).sort_index(axis=1) for m in metrics]
T=matrices(train);names=T[0].columns.tolist()
assert all(x.shape==(27,14) and x.notna().all().all() for x in T)
def loss(matrix,subset):
 values=matrix.to_numpy()
 return 100*(1-values[:,list(subset)].max(axis=1)/values.max(axis=1))
design=[]
for m,X in zip(metrics,T):
 baseline=X.loc[(30,.01,30)].sort_values(ascending=False,kind='stable').index
 for k in range(1,5):
  # Minimize worst training loss, then mean loss, then lexicographic index.
  def score(s):
   z=loss(X,s);return (z.max(),z.mean(),s)
  s=min(itertools.combinations(range(14),k),key=score)
  for label,subset in [('minimax',s),('baseline_topk',tuple(names.index(n) for n in baseline[:k]))]:
   design.append(dict(metric=m,k=k,rule=label,cases=[names[i] for i in subset],train_max_pct=loss(X,subset).max()))
config=dict(modes=[15,25],damping=[.03,.04],onset_s=[22.5,45,52.5],step=.005,source_sha=sha(source),training_sha=sha(v2/'screen.csv'),selected=design)
(out/'locked_design.json').write_text(json.dumps(config,indent=2),encoding='utf8')
scope={'__file__':str(source)}
exec(compile(module,str(source),'exec'),scope)
rows=[];times=[]
for xi in config['damping']:
 sols={}
 for key in [*scope['wind'],*scope['quake']]:
  sols[key],sec=scope['solve'](key,xi,.005,config['modes']);times.append(sec)
 for n,w,e,onset in itertools.product(config['modes'],sorted(scope['wind']),sorted(scope['quake']),config['onset_s']):
  tick=round(onset/.005);E=sols[e][n];W=sols[w][n][tick:tick+len(E)]
  assert W.shape==E.shape
  rows.append(dict(modes=n,damping=xi,onset_s=onset,wind=w,eq=e,**dict(zip(metrics,scope['peaks'](W+E)))))
test=pd.DataFrame(rows);test.to_csv(out/'heldout.csv',index=False);H=matrices(test)
assert all(x.shape==(12,14) and x.columns.tolist()==names and x.index.intersection(T[0].index).empty for x in H)
detail=[]
for rule in design:
 X=H[metrics.index(rule['metric'])];sub=[names.index(c) for c in rule['cases']]
 for pars,val in zip(X.index,loss(X,sub)):
  detail.append(dict(metric=rule['metric'],k=rule['k'],rule=rule['rule'],**dict(zip(group,pars)),miss_pct=val))
results=pd.DataFrame(detail);results.to_csv(out/'loss_by_setting.csv',index=False)
tab=results.groupby(['metric','k','rule']).miss_pct.agg(['max','mean']).reset_index()
tab.to_csv(out/'results.csv',index=False)
print(tab.to_string(index=False));print('max component seconds',max(times))
(out/'run.json').write_text(json.dumps(dict(r56_sha=sha(Path(sys.argv[1])),training_rows=len(train),holdout_rows=len(test),max_component_seconds=max(times),outputs={f:sha(out/f) for f in ['heldout.csv','loss_by_setting.csv','locked_design.json','results.csv']}),indent=2),encoding='utf8')
