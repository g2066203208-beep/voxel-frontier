"""Paired signed section increments, synchronized load windows and peak definition.
A secondary reweighting of the wind and horizontal earthquake increments of M
is a sensitivity demonstration only. It is NOT a code load case or design check.
"""
from batch90 import *
import pandas as pd
def mag(x):return np.sqrt(np.square(x).sum(0))
def control(u):
 a=mag(u);j=int(np.argmax(a));return float(a[j]),j
def compare(c):
 table=pd.read_csv(c+'_all_cases.csv').set_index('key')
 m=np.load(c+'_operators.npz')['M'][:,146,1:].T
 pairs=[];traj=[];windows=[];start=time.perf_counter();ncase=0
 for w in winds:
  wd=wind(c,w,False)[0]
  allz=m@wd.astype(float)
  assert abs(mag(allz).max()-table.loc[w].M_F)<1.e-5
  for v in records:
   e8=record('8'+v)
   eq=m@conv(P(c+'_extract'),e8)
   for on in [30,300]:
    span=slice(on*200,on*200+len(e8));a=allz[:,span]
    ref=w+'_ref_'+str(on)+'_'+v;prefix=w+'_prefix_'+str(on)
    A,tA=control(a);Tpre,ta=control(allz[:,:on*200+1])
    assert abs(A-table.loc[ref].M_F)<1.e-6 and abs(Tpre-table.loc[prefix].M_F)<1.e-6
    for deg in [6,7,8]:
     sk=str(deg)+v;event=src_event(sk);key=w+'_'+str(on)+'_'+sk
     r=float(db[sk]['target_instrument_PGA_mps2'])/float(db['8'+v]['target_instrument_PGA_mps2'])
     b=eq*r;B,tB=control(b)
     ALL=a+b;C,tC=control(ALL)
     assert abs(C-table.loc[key].M_F)<1.e-6 and abs(B-table.loc['E_'+sk].M_F)<1.e-6
     assert abs(.005*tC+on-table.loc[key].M_F_s)<1.e-6
     assert abs(A-B)<=C+1.e-7 and C<=A+B+1.e-7
     aw=mag(a);ae=mag(b);p=ALL[:,tC]/C
     coh=C/(A+B)
     s=a[:,tC]@p;q=b[:,tC]@p
     assert abs(s+q-C)<1.e-7
     loss_time=A-aw[tC]+B-ae[tC];loss_dir=aw[tC]+ae[tC]-C
     assert abs(loss_time+loss_dir-(A+B-C))<1.e-7
     # Diagnostic effects use 1.4 x 0.7 and 1.3 as a numerical sensitivity axis.
     weighted=.98*a+1.30*b;H,tH=control(weighted);Z=mag(weighted)[tC]
     meta=dict(case=c,key=key,wind=w,record=v,event=event,deg=deg,onset=on)
     pairs.append(dict(**meta,n=len(e8),W=A,E=B,WE=C,W_s=on+.005*tA,E_s=.005*tB,WE_s=on+.005*tC,pre_max=Tpre,pre_s=.005*ta,
      wind_at_peak=aw[tC],eq_at_peak=ae[tC],W_proj=s,E_proj=q,coherence=coh,
      time_loss=loss_time,angle_loss=loss_dir,cosine=a[:,tC]@b[:,tC]/(aw[tC]*ae[tC])if aw[tC]*ae[tC]>1.e-10 else np.nan,
      difference_to_larger=C-max(A,B),ratio_to_larger=C/max(A,B),W098_E130=H,W098_E130_s=on+.005*tH,
      weighting_rel=H/C-1,weighting_at_old_peak=Z,migration=H-Z,weighted_win=max(.98*Tpre,H)))
     pre=table.loc[prefix];orig=table.loc[key];windonly=table.loc[w]
     for k in ['top_U_m','Amax_mps2','M_0455','M_C','M_S','M_F','S','Ct','Fi','Fo','PT_MN']:
      i=orig[k];p0=pre[k];alone=table.loc[ref][k];earth=table.loc['E_'+sk][k]
      assert alone<=windonly[k]+3.e-6 and p0<=windonly[k]+3.e-6
      windows.append(dict(**meta,metric=k,equivalent_window=i,equivalent_time=orig[k+'_s'],
        wind_same=alone,seismic_alone=earth,wind_before=p0,wind_full=windonly[k],
        max_through_eq=max(i,p0),before_controls=int(p0>i+1.e-6),above_both=int(i>max(earth,alone)+1.e-6),relative_change_to_wind=i/alone-1,relative_change_to_larger=i/max(earth,alone)-1))
     if key in ['W25_30_7D07','W11_30_7D05','W11_30_7D07','W50_300_8R02']:
      for j in range(len(e8)):
       traj.append((key,on+j*.005,*a[:,j],*b[:,j],aw[j],ae[j],np.linalg.norm(ALL[:,j]),np.linalg.norm(weighted[:,j])))
     ncase+=1
   if ncase%42==0:print(c,w,ncase,round(time.perf_counter()-start,2),flush=True)
 assert len(pairs)==378 and len(windows)==4158
 csvout(c+'_wind_eq_vectors.csv',pairs);csvout(c+'_window_tests.csv',windows)
 df=pd.DataFrame(traj,columns=['key','t_s','W_x','W_z','E_x','E_z','mag_W','mag_E','mag_total','mag_scaled'])
 df.to_csv(c+'_wind_eq_curves.csv.gz',index=False,compression={'method':'gzip','compresslevel':4,'mtime':0},float_format='%.10g',lineterminator='\n')
 print(c,'verified windows',ncase,flush=True)
if __name__=='__main__':
 for c in sys.argv[1:]:compare(c)
