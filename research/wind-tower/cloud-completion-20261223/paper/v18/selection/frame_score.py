"""Score fixed selection schemes. The choices are independent of target values."""
import pandas as pd, numpy as np
from pathlib import Path as P
import sys,itertools,hashlib
base=P(__file__).resolve().parent
out=P(sys.argv[1]) if len(sys.argv)>1 else base/'selection'
d=pd.read_csv(out/'saved_frames.csv',keep_default_na=False,encoding='utf-8-sig')
d.loc[d.group=='W40','block']=d.loc[d.group=='W40','case']  # three unbalanced streams shown separately
schemes=('U','B','M','K','UB','UM','UK')
targets='SCFDP'
def score(g,phase):
    g=g.reset_index(drop=True)
    t=g.t.to_numpy()
    assert len(t)>1 and t[-1]>t[0] and g.case.nunique()==1
    sel={k:int(g[k].to_numpy().argmax()) for k in 'UBMK'}
    a=dict(group=g.group[0],case=g.case[0],block=g.block[0],window=phase)
    frames.append({**a,'n':len(g),**{k+'_s':t[i] for k,i in sel.items()},**{k+'_max':g[k].max() for k in 'UBMK'},**{k+'_s':t[g[k].idxmax()] for k in targets}})
    for name in schemes:
        indices=sorted(set(sel[k] for k in name))
        for v in targets:
            z=g[v].to_numpy(); i=indices[z[indices].argmax()];j=int(z.argmax())
            assert np.min(z)>=0 and z[j]>0 and z[i]<=z[j]
            rows.append({**a,'rule':name,'nf':len(indices),'metric':v,'peak_t':t[j],'value_t':t[i],
                'peak_MPa':z[j],'read_MPa':z[i],'missing_MPa':z[j]-z[i],'missing_pct':100*(z[j]-z[i])/z[j]})
rows=[];frames=[]
for key,g in d.groupby('case',sort=False):
    score(g,'full')
    if key.startswith('U'):score(g[g.t>=60],'cut60')
z=pd.DataFrame(rows)
def save(df,name):
    df.to_csv(out/(name+'.csv'),float_format='%.10g',index=False,encoding='utf-8-sig')
save(z,'score')
save(pd.DataFrame(frames),'times')
# Preserve paired seeds as the experimental units for W50. Other groups are descriptive.
ids=['group','window','block','metric','rule']
q=z.groupby(ids).agg(miss=('missing_pct','max'),MPa=('missing_MPa','max'),count=('case','size')).reset_index()
assert len(z)==(25+15)*7*5 and len(q)==(6*2+3*2+7+3)*7*5
save(q,'blocks')
agg=q.groupby(['group','window','metric','rule']).agg(n=('miss','size'),med=('miss','median'),worst=('miss','max'),medMPa=('MPa','median'),worstMPa=('MPa','max')).reset_index()
save(agg,'summaries')
def compare(v,w,unit):
    stats=[]
    for alt,ref in [('B','U'),('K','U'),('M','U'),('K','B'),('K','M'),('UK','UB'),('UM','UB'),('UK','UM')]:
        good=v[alt].notna()&v[ref].notna()
        if w is not None and len(alt)==2:
            good=good&(w[alt]==2)&(w[ref]==2)
        if w is not None and len(alt)==1:continue
        y=v.loc[good,ref]-v.loc[good,alt]
        stats.append(dict(unit=unit,comparison=alt+'_vs_'+ref,n=len(y),better=int((y>1.e-7).sum()),same=int((abs(y)<=1.e-7).sum()),worse=int((y< -1.e-7).sum()),
            median_benefit_pp=y.median(),worst_benefit_pp=y.min(),best_benefit_pp=y.max()))
    return stats
pairs=[];loo=[]
for (group,window,metric),g in q.groupby(['group','window','metric']):
    a=dict(group=group,window=window,metric=metric)
    v=g.pivot(index='block',columns='rule',values='miss')
    pairs.extend({**a,**x} for x in compare(v,None,'block'))
    t=z[(z.group==group)&(z.window==window)&(z.metric==metric)]
    h=t.pivot(index='case',columns='rule',values='missing_pct')
    w=t.pivot(index='case',columns='rule',values='nf')
    pairs.extend({**a,**x} for x in compare(h,w,'both_distinct'))
    if group not in ['W50','EQ']:continue
    for i in v.index:
        sub=v.drop(index=i)
        for r in schemes:
            ref='U' if len(r)==1 else 'UB'
            loo.append(dict(**a,excluded=i,rule=r,median_pct=sub[r].median(),worst_pct=sub[r].max(),med_benefit_pp=(sub[ref]-sub[r]).median()))
save(pd.DataFrame(pairs),'comparisons')
save(pd.DataFrame(loo),'leave_one_out')
assert (z.pivot(index=['case','window','metric'],columns='rule',values='missing_pct').eval('((UK<=U) and (UM<=U) and (UB<=U) and (UK<=K) and (UM<=M) and (UB<=B))',engine='python')).all()
print('frame totals, streams, windows, scores, paired blocks, LOO',len(d),d.case.nunique(),len(frames),len(z),len(q),len(loo))
A=agg[(agg.window=='full')&agg.group.isin(['W50','EQ'])].pivot(index=['group','metric'],columns='rule',values=['med','worst'])
print(A.reindex(columns=pd.MultiIndex.from_product([['med','worst'],schemes])).round(2).to_string())
print(pd.DataFrame(pairs).query("unit=='block' & window=='full' & comparison in ['UK_vs_UB','UM_vs_UB'] & group in ['EQ','W50'] & metric in ['S','C']").round(3).to_string(index=False))
