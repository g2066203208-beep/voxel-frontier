"""Paired regional peaks; all coefficients and stress criteria in MPa unless explicitly MN.
Use python compare_clock.py <archive_root> G624_WE [G324_E ...]. Includes G648_WE each time.
"""
from pathlib import Path as P
import pandas as pd,numpy as np,zipfile,sys,hashlib
from series import csvout
def data648(root):
 p=root/'Release7_20261229/evidence/CONC10_peaks.zip'
 v=root/'V32_Audit_20261231'
 x=pd.read_csv(v/'archive_inputs.csv')
 h=x[(x.model=='CONC10')&(x.file_kind=='peaks')].iloc[0].sha256
 with p.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h
 a=pd.read_csv(v/'baseline_peaks.csv')
 with zipfile.ZipFile(p) as z:b=pd.read_csv(z.open('per_frame.csv'))
 assert len(a)==len(b)==541 and np.max(abs(a.t_s-b.t_s))<2.e-5
 out=pd.DataFrame(dict(frame=a.frame,t_s=np.round(a.t_s,3)))
 for k in ['S01','C31','compression','inner','outer','strand','PT']:
  key=k+'_total_MPa' if k!='PT' else 'PT_sum_MN'
  out[k+'_A']=a[key];out[k+'_B']=b[key];out[k+'_d']=b[key]-a[key]
 return out
def window(x,action):
 d=x.iloc[0 if action=='E' else 120:].copy().reset_index(drop=True);assert len(d)==421
 d['since_start']=np.round(d.t_s-(0. if action=='E' else 30.),3)
 t=np.arange(421)*.25;t[-1]-=.005;assert np.max(abs(t-d.since_start))<1.e-5
 return d
def top(d,q):
 return np.argsort(-d.C31_A.to_numpy(),kind='stable')[:int(np.ceil(len(d)*q))]
def summarize(root,tags):
 old=window(data648(root),'WE')
 peaks=[];selections=[];clock=[];flags=[]
 for tag in ['G648_WE']+tags:
  case,action=tag.split('_')
  d=old if tag=='G648_WE' else window(pd.read_csv(tag+'_clock.csv'),action)
  assert np.isfinite(d.to_numpy()).all()
  if case in ['G324','G624'] and action=='WE':
   ref=pd.read_csv(root/'I8R/NEW21_pilot_20261226/mesh_20261226/mesh_frames.csv')
   ref=ref.loc[ref.layers==(3 if case=='G324' else 6)].reset_index(drop=True)
   assert np.array_equal(ref.frame,d.frame)
   for k,other in zip(['C31','inner','outer','S01','PT','strand','compression'],['C31_tension','inner','outer','S01','PT','PT_high','C31_compression']):
    err=np.max(np.abs(ref[other+('_MN' if k=='PT' else '_MPa')]-d[k+'_A']))
    flags.append(dict(case=tag,metric=k,max_abs_difference=err));assert err<1.e-4,(tag,k,err)
  for k in ['S01','inner','outer','C31','compression','strand','PT']:
   f=np.argmin if k=='compression' else np.argmax
   a=f(d[k+'_A'].to_numpy());b=f(d[k+'_B'].to_numpy())
   x=d.loc[a,k+'_A'];y=d.loc[b,k+'_B']
   peaks.append(dict(case=tag,part=k,unit=('MN' if k=='PT' else 'MPa'),t_A=d.t_s[a],A=x,t_B=d.t_s[b],B=y,peak_change=y-x,pct=100*(y/x-1),d_at_tA=d.loc[a,k+'_d']))
  for group,ii in [('all',np.arange(len(d))),('top20',top(d,.2)),('top10',top(d,.1)),('top05',top(d,.05)),('G648_WE_top05',top(old,.05))]:
   if action!='WE' and group.startswith('G648'):continue
   sel=d.iloc[ii]
   for choice in ['region','point']:
    suffix='_d' if choice=='region' else '_fixed_d'
    if 'C31'+suffix not in sel:continue
    c=sel['C31'+suffix];m=sel['outer'+suffix]
    good=(c<-.0001)&(m>.0001);strong=(c<-.1)&(m>.1)
    selections.append(dict(case=tag,group=group,selection=choice,n=len(sel),C_down=int((c<-.0001).sum()),F_up=int((m>.0001).sum()),joint=int(good.sum()),joint_01=int(strong.sum()),C_min=c.min(),C_med=c.median(),C_max=c.max(),F_min=m.min(),F_med=m.median(),F_max=m.max()))
    if group=='top05' and choice=='region':print(tag,'top',len(sel),int(good.sum()),int(strong.sum()),'median',round(c.median(),5),round(m.median(),5))
  for i,r in d.iterrows():
   clock.append(dict(case=tag,t_s=r.t_s,rank_top05=int(i in top(d,.05)),reference05=int(i in top(old,.05)) if action=='WE' else '',C31_A=r.C31_A,C31_d=r.C31_d,outer_A=r.outer_A,outer_d=r.outer_d))
 csvout('peak_comparison',peaks);csvout('matched_times',selections);csvout('clock_summary',clock)
 if flags:csvout('original_crosscheck',flags)
if __name__=='__main__':summarize(P(sys.argv[1]).resolve(),sys.argv[2:])
