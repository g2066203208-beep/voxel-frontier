"""Snapshot at the flange global VM event, same time for all demands."""
from stats7 import *
out=[];ss=[]
for i in range(1,8):
 r='R%02d'%i;d=P('../NEW21_I8R_'+r+'_A100');v=d/'verified'
 p=pd.read_csv(v/'critical_stress_peaks.csv')
 ref=p[(p.region=='FLANGE_SOLID')&(p.metric=='VM_max_MPa')].iloc[0]
 t=ref.t_s;fr=int(ref.frame)
 a=pd.read_csv(d/'joint_v1/profiles.csv')
 sub=a[a.frame==fr]
 assert len(sub) and np.max(abs(sub.t_s-t))<.0001
 result=dict(eq=r,frame=fr,t_s=t)
 for reg,cond,metric in [('in',(sub.part=='FLANGE_SOLID')&(sub.r_m<2.35),'VM_MPa'),('out',(sub.part=='FLANGE_SOLID')&(sub.r_m>=2.35),'VM_MPa'),('S01',sub.part=='SSEG_01','VM_MPa'),('C31_t',sub.part=='CSEG_31','S1_MPa'),('C31_c',sub.part=='CSEG_31','S3_MPa')]:
  block=sub[cond];j=block[metric].idxmin() if reg=='C31_c' else block[metric].idxmax();b=block.loc[j]
  for k,val in [('MPa',b[metric]),('az_deg',b.angle_deg),('e',int(b.element)),('ip',int(b.ip))]:result[reg+'_'+k]=val
 assert abs(max(result['in_MPa'],result['out_MPa'])-ref.value_MPa)<1e-3
 pt=pd.read_csv(v/'PT_stress_frames.csv').iloc[fr]
 assert abs(pt.t_s-t)<1.e-4
 result.update(pt_min_MPa=pt.min_total_MPa,pt_max_MPa=pt.max_total_MPa,pt_force_MN=pt.sum_axial_force_MN)
 out.append(result)
 q=js(d/'transition.json')
 if 'frames' in q: q=next(z for z in q['frames'] if z['frame']==fr)
 if q['frame']==fr:
  for row in q['cuts']:ss.append(dict(eq=r,t_s=t,**row))
 else:
  c=pd.read_csv(v/'section_resultants.csv')
  for x in c[(c.frame==fr)&c.cut.isin(['CUT%03d'%j for j in range(120,131)])].itertuples():
   ss.append(dict(eq=r,t_s=t,cut=x.cut,part=x.part,height_m=x.height_m,dMx_MNm=x.delta_Mx_Nm/1e6,dMz_MNm=x.delta_Mz_Nm/1e6,dM_horizontal_MNm=np.hypot(x.delta_Mx_Nm,x.delta_Mz_Nm)/1e6))
assert len(ss)==77
save(out,'joint_same_frame.csv');save(ss,'cuts_same_frame.csv')
print(pd.DataFrame(out)[['eq','t_s','in_az_deg','out_az_deg','C31_t_az_deg','S01_az_deg']].round(1).to_string(index=False))