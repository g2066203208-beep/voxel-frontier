"""Retain control records by response and evidence window. No synthetic combinations of independent peak scalars."""
from pathlib import Path as P
import pandas as pd,numpy as np,json
assert __debug__
s=P('../stage1_20261226');op=P('../operating_20261226')
def wr(f,r):pd.DataFrame(r).to_csv(f+'.csv',index=False,lineterminator='\n',float_format='%.10g')
c=pd.concat([pd.read_csv('combo_%d.csv'%n) for n in (30,40,50)],ignore_index=True)
idcols=['wind','eq','deg','onset_s'];assert len(c)==630 and not c.duplicated(idcols).any()
metrics=pd.read_csv('combo_controls.csv')
ang=pd.read_csv(s/'angles_wind_eq.csv')
assert len(ang)==2520
same=c.loc[c.onset_s==30].merge(ang,on=['wind','eq','deg'])
assert len(same)==210 and np.max(abs(same.U-same.U160))<1.e-6 and np.max(abs(same.A-same.A160))<1.e-6
rows=[]
for name,df,grp in [('timing3',c,['wind','eq','deg']),('polarity2',c,['wind','eq','onset_s']),('angle24',ang.rename(columns={'U':'U160','A':'A160'}),['wind','eq'])]:
 for k in metrics.metric:
  if k not in df.columns:continue
  gb=df.groupby(grp)[k];lo=gb.min();hi=gb.max();delta=hi-lo
  assert (lo>0).all()
  pct=100*delta/hi
  rows.append(dict(factor=name,metric=k,pairs=len(delta),values_per_group=int(gb.size().iloc[0]),median_range=delta.median(),median_range_over_max_pct=pct.median(),p90_pct=pct.quantile(.9),max_range=delta.max(),max_range_case=' / '.join(map(str,delta.idxmax()))))
wr('matched_ranges',rows)
out=[]
def add(group,case,role,source,method='native',angle=None,start=None):
 out.append(dict(family=group,case=case,rotation_deg=angle,onset_s=start,metrics=role,evidence=source,method=method))
q=pd.read_csv('wind_controls.csv')
for subset in ['dynamic','static']:
 for case,d in q[q.envelope==subset].groupby('case'):add('wind_'+subset,case,','.join(d.metric),'wind_controls.csv')
for case,d in pd.read_csv('eq_controls.csv').groupby('record'):
 add('I8R',case,','.join(d.metric),'eq_controls.csv')
for case,desc in [('F05','frequent'),('D07','design')]:
 add('9_levels_'+desc,case,'RNA,119_IP','../stage1_20261226/levels_summary.csv','pulse_screen')
for w,desc,src,meth in [('W09','plate48_9v19','reuse_summary.csv','signed_reconstruction'),('W11.4','U160,plate48,full_joint','native_history.csv','native'),('W19','A160','reuse_summary.csv','signed_reconstruction')]:
 add('operation_D05',w+' + D05',desc,'../operating_20261226/'+src,meth,0,30)
for key,g in metrics.groupby(idcols):
 w,e,d,t=key
 add('parked_time',w+' + '+e,','.join(g.metric),'combo_controls.csv','signed_reconstruction',d,t)
for file,k,metric,value in [('R05_refine','metric','U','value'),('R05_refine','metric','A','value'),('plate_refine','zone','inner','peak_MPa'),('plate_refine','zone','outer','peak_MPa')]:
 v=pd.read_csv(s/(file+'.csv'));v=v[(v[k]==metric)&(v.wind!='pure')];a=v.loc[v[value].idxmax()]
 add('parked_angle',a.wind+' + R05',metric,'../stage1_20261226/'+file+'.csv','pulse_screen',int(a.deg),30)
z=pd.DataFrame(out)
assert z[z.family=='parked_time'].shape[0]==7 and z[z.family=='I8R'].shape[0]==3
wr('control_union',z)
# Keep a point-level proof of the plate, PT and moment maxima by direct reference to the signed raw rows.
from io import StringIO
def row(f,frame,key,offset):
 with f.open() as fp:
  head=fp.readline()
  for line in fp:
   if line.startswith(str(frame)+',') and line.split(',')[offset]==key:return pd.read_csv(StringIO(head+line)).iloc[0]
 raise ValueError(f)
check=[]
for r in metrics.itertuples():
 k=r.metric
 if k not in ['base_dM','C31_dM','FL_dM','S01_dM','PTmax','PTmin','PT_high_MN','PT_low_MN','A72']:continue
 w=P('../../../W98/screen')/r.wind/'verified';e=P('../NEW21_I8R_'+r.eq+'_A100/verified')
 i=int(round(r.global_s*4));j=int(round(r.t_after_s*4));sgn=1 if r.deg==0 else -1
 if k.endswith('_dM') or k=='A72':
  key={'C31_dM':'CUT123','FL_dM':'CUT125','S01_dM':'CUT127','base_dM':'ALL','A72':r.site}[k]
  file='ring_history.csv' if k=='A72' else ('base_reactions.csv' if k=='base_dM' else 'section_resultants.csv')
  cols=['A1_abs','A3_abs'] if k=='A72' else ['delta_Mx_Nm','delta_Mz_Nm']
  a,b=[row(d/file,t,key,2)[cols].to_numpy(float)*(1 if k=='A72' else 1.e-6) for d,t in [(w,i),(e,j)]]
  val=np.linalg.norm(a+sgn*b)
 else:
  a,b=[np.load(d/'extra.npz') for d in [w,e]]
  val0=(a['total_kN'][i]+sgn*(b['total_kN'][j]-b['base_MPa']*1.12))
  if k.endswith('_MN'):val=sum(val0)*.001
  else:val=val0[np.where(a['element']==int(float(r.site)))[0][0]]/1.12
  a.close();b.close()
 assert np.isclose(val,r.peak,rtol=1e-8,atol=1e-8),(k,val,r.peak)
 check.append(dict(metric=k,reported=r.peak,independent_value=val,abs_difference=abs(r.peak-val)))
wr('control_check',check)
print(z.groupby('family').size())
print(pd.DataFrame(rows).query("metric in ['U160','A160','C31_dM','outer','PTmax']").round(3)[['factor','metric','median_range_over_max_pct','p90_pct']].to_string(index=False))
