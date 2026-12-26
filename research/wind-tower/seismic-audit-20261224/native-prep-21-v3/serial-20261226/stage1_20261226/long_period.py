"""Audit input hashes and an independent 5% SDOF displacement spectrum. Never re-scale."""
from paired_inputs import *
import scipy.integrate as integrate
def main():
 rel=pd.read_csv('../../review19/input_order63.csv');rel=rel[rel.scenario=='I8R'].set_index('case_id')
 src=pd.read_csv('peaks7.csv').set_index('record');out=[]
 for d in E:
  r=d.name[10:13];p=rel.loc[d.name[:-5]]
  s=js(d/'pilot_results.json');q=js(d/'pilot_start.json')
  assert s['input_sha256']==p.input_sha256 and q['sha256']['base_motion.csv']==sha(d/'base_motion.csv')
  m=pd.read_csv(d/'base_motion.csv').to_numpy();t=m[:,0];g=m[:,1:]
  assert abs(np.max(abs(g))-4)<1.e-5
  v=integrate.cumulative_trapezoid(g,t,axis=0,initial=0);x=integrate.cumulative_trapezoid(v,t,axis=0,initial=0)
  w=2*np.pi/p.T1_s;A=[[0.,1.],[-w*w,-.1*w]];B=[[0.],[-1.]]
  sd=np.array([sig.lsim((A,B,[[1.,0.]],[[0.]]),U=a,T=t)[1] for a in g.T])
  theta=np.deg2rad(np.arange(180));mx=[]
  for b in range(0,180,15):
   th=theta[b:b+15];mx.extend(np.max(abs(np.cos(th[:,None])*sd[0]+np.sin(th[:,None])*sd[1]),axis=1))
  out.append(dict(eq=r,period_s=p.T1_s,instrument_peak_mps2=np.max(abs(g)),combined_peak_mps2=src.loc[r,'PGA_h_mps2'],recorded_RotD50_T1_mps2=p.RotD50_T1_mps2,recorded_target_T1_mps2=p.T1_target_mps2,ratio=p.RotD50_T1_mps2/p.T1_target_mps2,check_5pct_RotD50_PSA_mps2=np.median(mx)*w*w,end_vx_mps=v[-1,0],end_vz_mps=v[-1,1],end_dx_m=x[-1,0],end_dz_m=x[-1,1],RNA_U_m=src.loc[r,'RNA_U_m'],source_release=p.release))
 save(out,'T1.csv')
 a=pd.DataFrame(out)
 print(a[['eq','ratio','recorded_RotD50_T1_mps2','check_5pct_RotD50_PSA_mps2','end_vx_mps','end_vz_mps','end_dx_m','end_dz_m']].round(4).to_string(index=False))
 print('mean ratio',a.ratio.mean(),'rank',a.ratio.rank().corr(a.RNA_U_m.rank()))
if __name__=='__main__':main()