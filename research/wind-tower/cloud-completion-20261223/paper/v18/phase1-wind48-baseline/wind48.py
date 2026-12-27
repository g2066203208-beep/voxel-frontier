from pathlib import Path as P
import csv,hashlib, json,pandas as pd,numpy as np,re
W=P('D:/WT52/W98')
assert __debug__
def sh(f):
 with f.open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def read(f):return json.loads(f.read_text(encoding='utf-8-sig'))
q=pd.read_csv(W/'queue98.csv');q=q.loc[(q.model=='A100')&(q.kind=='wind')].copy()
dc=pd.read_csv(W/'dc98.csv').set_index('case')
load=pd.read_csv('wind_review/load_evidence.csv').set_index('case')
assert len(q)==48 and len(dc)==98 and len(load)==36
out=[]
for f in q.itertuples():
 k=f.case_id+'_A100';d=W/'jobs'/k;r=dc.loc[k];j=read(d/'job.json');n=read(d/'native.json')
 assert r.errors==n['errors']==0 and r.warnings==n['warnings']==12
 assert r.sha256==n['sha']==f.expected_deck_sha256==j['deck_sha256']==sh(d/'run.inp')
 assert j['duration_s']==599.95
 assert r.state==n['state']=='DC_COMPLETED_REVIEW_REQUIRED'
 a=W/'screen'/k
 source=''
 if (a/'matched_solution.json').is_file():
  ptr=read(a/'matched_solution.json');a=W/ptr['evidence_folder'];source='MATCHED_A100'
  assert sh(a/'acceptance/result.json')==ptr['receipt_sha256']
 elif (a/'remote_verified.json').is_file():
  source='SCREEN_A100'
  assert read(a/'remote_verified.json')['sha256'].lower()==read(a/'local_archive.json')['Hash'].lower()
 status='DC_ONLY';fields='';sha='';resp=''
 if source:
  sm=read(a/'verified'/'summary.json')
  assert sm['case_id']==f.case_id and sm['model']=='A100' and sm['status']=='EXTRACTED' and abs(sm['field_last_s']-599.95)<1e-4
  assert sm['RNA']['samples']==119991 and sm['ring_count']==72 and sm['reference_cut_count']==143
  assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (a/'run.sta').read_text()
  status='NATIVE_SOLVED';fields=sm['field_frames'];sha=sm['source_deck_sha256'];resp=sh(a/'verified'/'summary.json')
  assert sm['source_deck_sha256']==read(a/'job.json')['deck_sha256']
 typ='EWM' if float(f.speed_mps)>=40 else 'ETM' if '1ETM' in k else 'NTM'
 group=load.loc[f.case_id] if f.case_id in load.index else None
 yaw,seed,Mb,Mj,bts='','','','',''
 if group is not None:
  yaw=group.yaw_deg;seed=group.seed;Mb=group.base_Mh_peak_Nm/1e6;Mj=group.joint_Mh_peak_Nm/1e6;bts=group.bts
 out.append(dict(case_id=k,speed_mps=float(f.speed_mps),model='A100',turbulence=typ,seed_index=seed,yaw_deg=yaw,dc_errors=0,dc_warnings=12,status=status,verified_source=source,frames=fields,duration_input_s=599.95,external_peak_Mbase_MNm=Mb,external_peak_Mjoint_MNm=Mj,original_dc_sha256=f.expected_deck_sha256,screen_solution_deck_sha256=sha,response_receipt_sha256=resp,wind_field_sha256=bts))
a=pd.DataFrame(out).sort_values(['speed_mps','case_id'],ascending=[False,True]);assert (a.status=='NATIVE_SOLVED').sum()==16
assert a.original_dc_sha256.nunique()==48
a.to_csv('cases48.csv',encoding='utf-8-sig',index=False,float_format='%.10g')
b=a.groupby(['speed_mps','turbulence'],as_index=False).agg(prepared=('case_id','size'),dc_errors=('dc_errors','sum'),complete=('status',lambda x:(x=='NATIVE_SOLVED').sum())).sort_values('speed_mps',ascending=False)
b['remaining']=b.prepared-b.complete
b.to_csv('counts48.csv',index=False)
print(b.to_string(index=False))
for (s,ty),x in a[a.speed_mps>=25].groupby(['speed_mps','turbulence']):
 for c in ['external_peak_Mjoint_MNm','external_peak_Mbase_MNm']:
  kv=x.loc[x[c].astype(float).idxmax()]
  print(ty,c,kv.case_id,kv[c],kv.status)
