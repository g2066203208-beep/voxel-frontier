"""Internal arithmetic and threshold checks using only existing tables."""
import sys
sys.dont_write_bytecode=True
from common import *
def main():
 dest=dpath()
 verify=[]
 for dr in ('aligned','audit1'):
  for r in rows(D/dr/'manifest.csv'):
   h=digest(top/r['path']);assert h==r['sha256']
   verify.append(dict(folder=dr,path=r['path'],sha256=h))
 z=table(D/'aligned/aligned.csv');g=table(D/'audit1/parked_group.csv')
 out=[]
 for (speed,k),u in g.groupby(['speed','metric']):
  x=z[(z.speed==speed)&(z.metric==k)]
  assert len(x)==len(u)*6
  err=100*np.where(x.adverse=='lower',1.-x.WE/np.minimum(x.W,x.E),x.WE/np.maximum(x.W,x.E)-1.)
  near(x.gain_pct,err,1.e-7)
  for t in (0.,.1,1.,5.):
   sel=(u.smallest_gain_pct< -t)&(u.largest_gain_pct>t)
   out.append(dict(speed=speed,metric=k,tolerance_pct=t,wind_record_groups=len(u),all_above=int((u.smallest_gain_pct>t).sum()),
    strong_reversals=int(sel.sum()),n_cells=len(x),positive_cells=int((x.gain_pct>t).sum()),negative_cells=int((x.gain_pct< -t).sum())))
 df=table(D/'audit1/operating.csv')
 for win in ('prefix','full'):
  x=df[(df.window==win)&(df.metric=='inner_VM_MPa')].sort_values(['wind','record'])
  y=df[(df.window==win)&(df.metric=='plate48_VM_MPa')].sort_values(['wind','record'])
  assert np.array_equal(x.site.values,y.site.values)
  near(x.WE,y.WE,1.e-8)
 assert len(df)==210 and df.abs_peak_check.max()<1.e-7
 assert z.identity_residual.count()==630*17 and z.prior_abs_error.count()==630*17
 assert z.identity_residual.abs().max()<1.e-9 and z.prior_abs_error.max()<1.e-6
 assert len(z)==13230 and (z.prior_metric==0).sum()==2520
 t=pd.DataFrame(out);u=t[(t.speed==50)&(t.metric=='FL_dM')]
 assert list(u.strong_reversals)==[47,43,39,14]
 dest.mkdir()
 write(dest/'threshold.csv',out);write(dest/'checked.csv',verify);manifest(dest)
 print('OK',len(verify),len(out),len(df),len(z))
if __name__=='__main__':main()
