"""RNA only, refine continuous direction sampling of screening record R05 at fixed wind onset."""
from paired_inputs import *
from direction import trig
checks=pd.read_csv('check_rna.csv')
assert len(checks)==14 and checks[['Linf_normalized','L2_relative']].max().max()<.001
d=np.load('check_R05.npz')
x,z=d['original'],d['calc90']
meta=pd.read_csv('pairs22.csv').set_index('case')
full=[];out=[]
for w in [None]+wind:
 name=w.name if w else 'pure'
 v=read(w)[:,6000:6000+x.shape[1]] if w else np.zeros_like(x)
 data=[]
 for deg in range(360):
  c,s=trig(deg)
  u,t,a,b=peak4(v+x*c+z*s)
  rel=(meta.loc['NEW21_I8R_R05_A100','energy_axis_deg']+deg-meta.loc[name,'mean_force_axis_deg'])%180 if w else np.nan
  data.append(dict(wind=name,deg=deg,axis_to_mean_force_deg=min(rel,180-rel),U_m=u,U_t_s=t,A_mps2=a,A_t_s=b))
 j=pd.DataFrame(data);full.extend(data)
 for k,f,t in [('U','U_m','U_t_s'),('A','A_mps2','A_t_s')]:
  idx=j[f].idxmax();coarse=j[j.deg%15==0]
  out.append(dict(wind=name,metric=k,deg=int(j.deg[idx]),value=j[f][idx],t_after_s=j[t][idx],axis_to_mean_force_deg=j.axis_to_mean_force_deg[idx],min=j[f].min(),zero=j[f][0],coarse_max=coarse[f].max(),gain_pct=100*(j[f].max()/coarse[f].max()-1)))
save(out,'R05_refine.csv')
save(full,'R05_degree_local.csv')
df=pd.DataFrame(out);print(df.loc[df.groupby('metric').value.idxmax()].to_string(index=False));print(df.head(2).to_string(index=False))
assert np.max(df.gain_pct)<2
