from pathlib import Path as P
import hashlib, json
import numpy as np,pandas as pd
import scipy.signal as sig
def js(f):return json.loads(f.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(rows,f):pd.DataFrame(rows).to_csv(f,index=False,float_format='%.10g')
def main():
 rows=[];events=[];origin=[];height=[];cuts=[];tiers=[]
 for i in range(1,8):
  rid='R%02d'%i;d=P('../NEW21_I8R_'+rid+'_A100');v=d/'verified'
  s=js(d/'pilot_results.json');m=js(d/'modal_checks.json');a=js(d/'pilot_start.json');z=js(v/'summary.json')
  assert s['case']==d.name and sha(d/'run.inp')==s['inp_sha256']==z['source_deck_sha256'] and s['odb_sha256']==js(d/'field_receipt.json')['source_odb']
  assert m['counts']['ERROR MESSAGES']==0 and m['counts']['WARNING MESSAGES DURING ANALYSIS']==0 and m['mode_count']==30
  assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (d/'run.sta').read_text() and 'Abaqus JOB run COMPLETED' in (d/'solve_console.log').read_text()
  origin.append(dict(record=rid,source_record=a['source_record'],scale=a['scale'],dt_s=a['dt_s'],INP=s['inp_sha256'],ODB=s['odb_sha256'],motion=sha(d/'base_motion.csv'),RNA=sha(v/'RNA_reference.csv'),warnings=m['counts']['WARNING MESSAGES DURING USER INPUT PROCESSING'],**{('f%d_Hz'%(k+1)):f for k,f in enumerate(m['first_four_Hz'])}))
  row=dict(record=rid,duration_s=a['duration_s'],samples=a['samples'],field_frames=s['field_frames'])
  def peak(key,vals,times,low=False,where=''):
   j=int(np.argmin(vals) if low else np.argmax(vals));val=float(np.asarray(vals)[j]);t=float(np.asarray(times)[j]);assert np.isfinite(val+t)
   row[key]=val; events.append(dict(record=rid,metric=key,value=val,t_s=t,location=where))
  r=pd.read_csv(v/'RNA_reference.csv');g=pd.read_csv(d/'base_motion.csv').to_numpy()
  assert len(r)==a['samples'] and np.max(abs(r.t_s-g[:,0]))<2e-5
  peak('PGA_h_mps2',np.linalg.norm(g[:,1:],axis=1),g[:,0])
  for k,f in enumerate(m['first_four_Hz'][:2]):
   # Discrete 5% elastic spectral displacement at T1/T2 using piecewise-linear interpolation.
   w=2*np.pi*f;A=np.array([[0,1],[-w*w,-.1*w]])
   _,y,_=sig.lsim((A,np.array([[0],[-1]]),np.array([[1,0]]),np.zeros((1,1))),U=g[:,1+k],T=g[:,0])
   row['Sd_5pct_dir%d_m'%k]=np.max(abs(y))
  for col,key in [('U_horizontal_m','RNA_U_m'),('A_horizontal_abs','RNA_A_abs_mps2')]:peak(key,r[col],r.t_s,where='RNA 160 m')
  assert abs(row['RNA_U_m']-s['rna']['U_peak_m'])<1.e-6
  h=pd.read_csv(v/'ring_history.csv')
  h['uh']=np.hypot(h.U1_rel_m,h.U3_rel_m);h['ah']=np.hypot(h.A1_abs,h.A3_abs)
  for name,block in h.groupby('ring'):
   height.append(dict(record=rid,ring=name,h_m=block.height_m.iloc[0],U_m=block.uh.max(),A_abs_mps2=block.ah.max()))
   if name=='R46_36_U':
    peak('top158_U_m',block.uh,block.t_s,where=name);peak('top158_A_abs_mps2',block.ah,block.t_s,where=name)
  for field,key in [('shear_MN','base_dV_MN'),('moment_MNm','base_dM_MNm')]:
   b=s['sampled_base_horizontal_delta_'+field];peak(key,[b['value']],[b['time_s']],where='supports')
  tr=js(d/'transition.json')
  for pair,ev in tr['ring_rotation_differences'].items():peak(pair+'_urad',[ev['rad']*1.e6],[ev['t_s']],where=pair)
  for reg,metric,fr,t,el,ip,val,az in s['critical_fields']:
   key={'FLANGE_R_GE_2P35':'out_VM','FLANGE_R_LT_2P35':'in_VM','SSEG_01':'S01_VM','CSEG_31':'C31_'+metric[:2]}[reg]
   peak(key+'_MPa',[val],[t],where=f'{reg} el{el} ip{ip} az{az:.3f}')
  p=pd.read_csv(v/'PT_stress_frames.csv')
  for k,c,lo in [('PTmax_MPa','max_total_MPa',False),('PTmin_MPa','min_total_MPa',True),('PTforce_min_MN','sum_axial_force_MN',True),('PTforce_max_MN','sum_axial_force_MN',False)]:peak(k,p[c],p.t_s,lo,'36 PT')
  p=pd.read_csv(v/'critical_stress_peaks.csv')
  for pattern,metric,k in [('CSEG','S1_max_MPa','Cmax'),('CSEG','S3_min_MPa','Cmin'),('SSEG','VM_max_MPa','Steel')]:
   q=p[(p.metric==metric)&p.region.str.startswith(pattern)]
   assert len(q)==(4 if pattern=='SSEG' else 31)
   q=q.loc[q.value_MPa.abs().idxmax()]
   peak(k+'_MPa',[q.value_MPa],[q.t_s],where=f'{q.region} el{q.element} ip{q.ip}')
   for e in p[(p.metric==metric)&p.region.str.startswith(pattern)].itertuples(): tiers.append(dict(record=rid,region=e.region,metric=metric,value_MPa=e.value_MPa,t_s=e.t_s,element=e.element,ip=e.ip))
  c=pd.read_csv(v/'section_resultants.csv',usecols=['cut','part','height_m','t_s','delta_Mx_Nm','delta_Mz_Nm','delta_Fx_N','delta_Fz_N'])
  c['M']=np.hypot(c.delta_Mx_Nm,c.delta_Mz_Nm)/1.e6;c['V']=np.hypot(c.delta_Fx_N,c.delta_Fz_N)/1.e6
  for cut,a1 in c.groupby('cut'):
   cuts.append(dict(record=rid,cut=cut,part=a1.part.iloc[0],h_m=a1.height_m.iloc[0],M_MNm=a1.M.max(),V_MN=a1.V.max(),tM_s=a1.loc[a1.M.idxmax()].t_s,tV_s=a1.loc[a1.V.idxmax()].t_s))
  rows.append(row)
 assert len(height)==504 and len(cuts)==1001 and len(tiers)==462
 stats=[];dr=pd.DataFrame(rows).set_index('record')
 for col in dr.columns[3:]:
  q=dr[col]
  stats.append(dict(metric=col,mean=q.mean(),sample_sd=q.std(ddof=1),cv_pct=100*q.std(ddof=1)/abs(q.mean()),median=q.median(),min=q.min(),max=q.max(),governing=q.idxmin() if col in ['PTmin_MPa','PTforce_min_MN'] else q.abs().idxmax()))
 for data,name in zip([origin,rows,events,stats,height,cuts,tiers],['source7','peaks7','events7','stats7','rings7','cuts7','segments7']):save(data,name+'.csv')
 print(dr[['RNA_U_m','top158_U_m','PGA_h_mps2','in_VM_MPa','out_VM_MPa','S01_VM_MPa','C31_S1_MPa']].round(3))
 print(pd.DataFrame(stats).groupby('governing').metric.apply(list).to_dict())
if __name__=='__main__':main()