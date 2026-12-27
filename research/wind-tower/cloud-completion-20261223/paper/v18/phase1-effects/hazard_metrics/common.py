"""A100 nonparametric, paired input diagnostics. No FE solver or ODB.
Run Python 3.11+ with NumPy and pandas, -B. Every output is a new D: subdirectory.
"""
import sys,os,hashlib,csv,io,re,json,itertools,math
from pathlib import Path as P
sys.dont_write_bytecode=True
D=P(__file__).resolve().parent
assert __debug__ and D.drive.upper()=='D:' and D.name=='hazard_metrics'
for x in ('TEMP','TMP','TMPDIR','MPLCONFIGDIR'):os.environ[x]=str(D)
for x in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[x]='1'
import numpy as np
import pandas as pd
p=D.parent;b=p.parent;S=b/'stage1_20261226';T=b/'stage1_synthesis_20261226';V=b/'paper_v18_20261227';H=V/'ch4_revision/window_check';X=V/'scope_revision/condensed';Q=p/'eq_review';W=P('D:/WT52/W98/screen');top=W.parents[1]
def near(x,y,atol=1.e-7):
 assert np.allclose(x,y,atol=atol,rtol=0.),(np.max(abs(np.asarray(x)-np.asarray(y))),atol)
def digest(f):
 with f.open('rb')as h:return hashlib.file_digest(h,'sha256').hexdigest()
def rel(f):return f.resolve().relative_to(top).as_posix()
sources={}
def src(f,expected=None,h=None):
 key=rel(f)
 if key not in sources:sources[key]=h or digest(f)
 if expected:assert expected==sources[key],f
 return f
def rows(f):
 with src(f).open(encoding='utf-8-sig')as r:return list(csv.DictReader(r))
def table(f):
 return pd.read_csv(src(f),encoding='utf-8-sig',dtype={'station':str})
def write(f,items):
 df=items if isinstance(items,pd.DataFrame)else pd.DataFrame(items)
 assert not df.empty and not np.isinf(df.select_dtypes('number').values).any()
 df.to_csv(f,encoding='utf-8-sig',lineterminator='\n',float_format='%.13g',mode='x',index=False)
def dpath():
 assert len(sys.argv)==2 and re.fullmatch('[a-zA-Z0-9_]+',sys.argv[1])
 x=D/sys.argv[1];assert not x.exists()
 return x
def manifest(dest):
 write(dest/'sources.csv',[dict(path=k,sha256=v)for k,v in sorted(sources.items())])
 write(dest/'manifest.csv',[dict(path=rel(x),bytes=x.stat().st_size,sha256=digest(x))for x in sorted(list(dest.iterdir())+list(D.glob('*.py')))])
def norm(x):return np.sqrt(np.sum(x*x,axis=-1))
def vm2(s):
 a,b,c,x,y,z=np.moveaxis(s,-1,0)
 return ((a-b)**2+(a-c)**2+(b-c)**2)*.5+3.*(x*x+y*y+z*z)
def vm(s):return np.sqrt(vm2(s))
def inner_product(a,b):
 if len(a)!=6:return float(a@b)
 da=a[:3]-a[:3].mean();db=b[:3]-b[:3].mean()
 return float(1.5*(da@db)+3.*(a[3:]@b[3:]))
def split_peak(w,e,c,wi,ei,g,cross):
 # W and E are full single-action peaks in the same window. wi, ei and g are co-located
 # instantaneous norms at the combination maximizer, including the same gravity state.
 B=max(w,e);den=B*B
 J=min(w,e)**2/den
 H=g*g/den
 L=(w*w+e*e-wi*wi-ei*ei)/den
 R=cross/den
 value=c*c/den-1.
 check=value-(J-H-L+R)
 assert min(w,e,c)>0. and L>=-1.e-7 and abs(check)<1.e-7,(value,L,R,check)
 return dict(smaller_sq_pct=100*J,base_sq_pct=100*H,lost_coincidence_sq_pct=100*L,cross_sq_pct=100*R,
             excess_sq_pct=100*value,identity_residual=check)
def summary(vals):
 a=np.asarray(vals,float)
 return dict(min_pct=a.min(),q25_pct=np.percentile(a,25),median_pct=np.median(a),q75_pct=np.percentile(a,75),max_pct=a.max(),
             mean_pct=a.mean(),RMS_pct=np.mean(a*a)**.5,n=int(a.size),positive=int((a>0.).sum()),
             gt1pct=int((a>1.).sum()),gt5pct=int((a>5.).sum()))
def relative_amplitude(y,ax):
 return 100*np.sqrt(np.mean(np.var(y,axis=ax)))/np.mean(y)
