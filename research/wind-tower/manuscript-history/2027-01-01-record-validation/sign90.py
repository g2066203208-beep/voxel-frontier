"""Sign of a paired difference under time/position subsampling.
No design changes. All numbers are computed on the same discrete modal trajectories.
This is a deterministic error assessment, not inference from independent events.
Usage: python sign90.py E B90
       python sign90.py all S90 B90 T90 --spatial
"""
from batch90 import *
import pandas as pd
regions=('S','Ct','Fi','Fo')
tol=[.0001,.1]
def reading(code,key):
 with np.load(P(code+'_history')/(key+'.npz'))as r:
  assert r['code'].item()==code and r['case'].item()==key
  a=r['local'];upper=r['upper'] if 'upper' in r else np.load(P(code+'_bounds')/(key+'.npy'))
  assert np.min(upper-a[:,2,0,None])>=-1.e-8
  assert np.min(np.diff(a[:,:,0],axis=1))>=-1.e-8
  assert np.min(upper[:,0]-upper[:,1])>=-1.e-8
  return {k:(a[i,:,0],upper[i]) for i,k in enumerate(kmain)if k in regions}
def sgn(x,d):return int(x>d)-int(x< -d)
def spatial(code,gps):
 h={}
 for gp in gps:
  src=P(code+'_'+gp+'_coverage.csv')
  for r in readcsv(src):
   if r['sample'].startswith(('old','band')):
    label='prior' if r['sample'].startswith('old')else 'ring'
    z=(r['key'],r['base'],label,round(float(r['dt_s'])*200))
    assert z not in h
    h[z]=float(r['restricted'])
 return h
def row(c,meta,meth,k,step,L0,L1,A,B,U0=None,U1=None):
 # All data except metadata identifiers and ratios in MPa. L = readout,
 # U = mode-residual upper bound, A and B = unthinned peaks.
 assert 0<L0<=A+4.e-6 and 0<L1<=B+4.e-6
 dl=float(L1-L0);d=float(B-A)
 e0=(A-L0)/A;e1=(B-L1)/B
 eps=max(e0,e1);lower=float('nan');upper=lower
 if U0 is not None:
  lower=L1-U0-GUARD;upper=U1-L0+GUARD
  assert lower<=d<=upper
 z=dict(design=c,key=meta['key'],category=meta['category'],wind=meta['wind'],record=meta['record'],event=meta['event'],deg=meta['deg'],shift_s=meta['shift_s'],metric=k,sample=meth,dt_s=step*.005,
  base=A,variant=B,base_read=L0,variant_read=L1,loss_base=e0,loss_variant=e1,
  deficit_max=eps,delta=d,read_delta=dl,error=dl-d,delta_lo=lower,delta_hi=upper,epsilon_critical=abs(dl)/max(L0,L1),both_le_1=int(eps<=.01))
 # If both peak deficits are at most 1%, exact peaks are in [L,L/.99].
 lo=L1-L0/.99;hi=L1/.99-L0
 if eps<=.01:
  assert lo-5.e-6<=d<=hi+5.e-6
 for cutoff,label in zip(tol,['small','large']):
  a=sgn(d,cutoff);b=sgn(dl,cutoff)
  cert=int(lower>cutoff)-int(upper< -cutoff)if U0 is not None else 0
  guaranteed=int(lo>cutoff)-int(hi< -cutoff)
  z.update({label+'_sign':a,label+'_read':b,label+'_reversal':int(a*b<0),label+'_class_change':int(a!=b),label+'_certified':cert,label+'_if_1pct':guaranteed})
  if cert:assert cert==a
  if guaranteed and eps<=.01:assert guaranteed==a
 return z
def run(gps,codes,do_space):
 assert set(codes)<=set(['S90','B90','T90'])
 desc=''.join(codes)+'_'+('all'if len(gps)==4 else ''.join(gps))
 if do_space:loc={c:spatial(c,gps)for c in ['A90',*codes]}
 data=[]
 for gp in gps:
  for key in keys(gp):
   meta=definition(key);a=reading('A90',key)
   for c in codes:
    b=reading(c,key)
    for k in regions:
     x,u=a[k];y,v=b[k]
     for h,inc in enumerate([50,10,1]):
      if h<2:data.append(row(c,meta,'time',k,inc,x[h],y[h],x[-1],y[-1],u[h],v[h]))
      if do_space:
       for scheme in ['prior','ring']:
        idx=(key,k,scheme,inc)
        data.append(row(c,meta,scheme,k,inc,loc['A90'][idx],loc[c][idx],x[-1],y[-1]))
 df=pd.DataFrame(data)
 assert not df.duplicated(['design','key','metric','dt_s','sample']).any()
 df.to_csv(desc+'_sign.csv',index=False,lineterminator='\n',float_format='%.12g')
 df=df.loc[df.category.isin(['E','WE','W'])].copy()
 df['within1_rev']=df.both_le_1*df.small_reversal
 df['within1_rev_large']=df.both_le_1*df.large_reversal
 df['proved']=df.small_certified.abs()
 df['robust_1pct']=df.small_if_1pct.abs()*df.both_le_1
 df['abs_error']=df.error.abs()
 grp=['design','category','sample','metric','dt_s']
 s=df.groupby(grp).agg(n=('key','size'),both_le_1=('both_le_1','sum'),within_1pct_clear=('robust_1pct','sum'),reversed=('small_reversal','sum'),reversed_le1=('within1_rev','sum'),reversed_large=('large_reversal','sum'),reversed_le1_large=('within1_rev_large','sum'),change_class=('large_class_change','sum'),certificate=('proved','sum'),error_absmax=('abs_error','max')).reset_index()
 s.loc[s['sample']!='time','certificate']=np.nan
 s.to_csv(desc+'_sign_summary.csv',index=False,lineterminator='\n')
 print(desc,'time only and full spatial field',flush=True)
 print(s.loc[s['sample']=='time'].groupby(['design','category','dt_s']).sum(numeric_only=True).drop(columns='error_absmax').to_string())
if __name__=='__main__':
 args=sys.argv[2:]
 run(['E']+winds if sys.argv[1]=='all'else sys.argv[1].split(','),[u for u in args if not u.startswith('--')],'--spatial'in args)
