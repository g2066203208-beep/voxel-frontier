"""Rebuild the two optional V32 numerical inputs from project archives, with label/time checks.
Run: python recover_inputs.py <WT52-root> source_v32 supplement
"""
import numpy as np,zipfile,io,csv,re,hashlib,sys
from pathlib import Path as P
base=P(sys.argv[1]);inp=P(sys.argv[2])/'inputs';dest=P(sys.argv[3])
dest.mkdir(parents=True,exist_ok=True)
wind=base/'W98';eq=base/'I8R/NEW21_pilot_20261226';legacy=base/'I8R/legacy_EQ05_extract'
labels=list(csv.DictReader((inp/'monitors48.csv').open(encoding='utf-8-sig')))
names=np.array([x['full_ip'] for x in labels]);expected=np.array([[int(x['element']),int(x['ip'])]for x in labels])
assert len(labels)==48 and len(set(names))==48
columns=['S11','S22','S33','S12','S13','S23']
manifest=[]
def receipt(key,path,source,n,delta):
 with path.open('rb')as f:dg=hashlib.file_digest(f,'sha256').hexdigest()
 manifest.append([key,source,dg,n,delta])
def raw(q):
 assert np.array_equal(q['history_region'],names)
 assert np.array_equal(q['components'],columns)
 x=q['history_raw_Pa'].transpose(1,0,2)
 assert np.all(np.isfinite(x)) and np.array_equal(x,x.astype('f4'))
 return q['stress_time_s'],x.astype('f4')
def grid(t,n,start=0):
 assert len(t)==n,(n,len(t))
 delta=np.max(abs(t-(np.arange(n)*.05+start)))
 assert delta<4.e-5,(delta,n)
 return float(delta)
def global_vm(s):
 x,y,z,a,b,c=np.moveaxis(s,-1,0)
 return ((x-y)**2+(x-z)**2+(y-z)**2)/2+3*(a*a+b*b+c*c)
def transform(s,angle):
 c=np.cos(angle);d=np.sin(angle);Q=np.zeros((len(c),3,3))
 Q[:,0,0]=Q[:,2,2]=c;Q[:,0,2]=d;Q[:,2,0]=-d;Q[:,1,1]=1
 a=s[:,[0,3,4,3,1,5,4,5,2]].reshape(-1,3,3)
 return (Q@a@Q.transpose(0,2,1)).reshape(-1,9)[:,[0,4,8,1,2,5]]
with np.load(inp/'monitor_templates.npz') as t: transfer={k:t[k] for k in t.files}
reg=transfer['inside']
assert np.array_equal(reg,np.array([float(row['r_m'])<2.35 for row in labels]))
response={'inside':reg}
eo=[]
for variant,basefield in [('A100','ga'),('IR120','gb')]:
 f=legacy/('I8R_EQ05_'+variant)/'plate48.npz'
 with np.load(f)as q:
  assert np.array_equal(q['names'],names) and np.array_equal(q['element_ip'],expected)
  assert np.array_equal(q['components'],columns)
  init=q['base_Pa']/1.e6
  assert np.max(abs(transform(init,transfer['ang'])-transfer[basefield]))<.0001
  if variant=='A100':response['g']=init
  arr=q['delta_Pa'][:,::10,:].transpose(1,0,2)
  assert arr.shape==(1700,48,6)
  eo.append(arr);receipt(variant+'_EQ05',f,'legacy-005s',1700,grid(q['time_s'][::10],1700))
transfer['EQ05']=np.stack(eo)
for rec in csv.DictReader((inp/'source_check.csv').open(encoding='utf-8-sig')):
 key=rec['record'];n=int(rec['n_monitored_history'])
 d=eq/('NEW21_I8R_'+key+'_A100')
 with np.load(d/'joint_v1/joint.npz')as stat:
  gg=stat['FLANGE_SOLID_gravity_S_MPa'][expected[:,0]-1,expected[:,1]-1]
  assert np.max(abs(gg-response['g']))<.0001,(key,np.max(abs(gg-response['g'])))
 f=d/'verified/extra.npz'
 with np.load(f)as z:t,x=raw(z)
 assert n<=len(t)<=n+1 and int(np.ceil(n/5))==int(rec['n_cut_times'])
 if len(t)>n:assert abs(t[n]-n*.05)>4.e-5
 receipt(key,f,'R-regular-only',n,grid(t[:n],n));response[key]=x[:n]
print('confirmed',len(response)-2,'earthquake histories',flush=True)
for f in sorted(wind.glob('U[45]0_*_A100.zip')):
 m=re.fullmatch(r'U(40|50)_1EWM(?:1|50)_(S\d\d)_Y([MP])(?:8|20)_A100.zip',f.name)
 if not m:continue
 sp,s,sign=m.groups();key='W'+sp+s+sign
 def get(path,label):
  with zipfile.ZipFile(path)as fs,np.load(io.BytesIO(fs.read('verified/extra.npz')))as z:t,x=raw(z)
  receipt(label,path,'wind-regular',len(t),grid(t,12000));return x
 w=get(f,key);response[key]=w[600:5800]
 short=s+'_Y'+sign+'8'
 if sp=='50' and short in ('S01_YM8','S01_YP8','S02_YM8'):
  alt=get(f.with_name(f.name.replace('_A100','_IR120')),short+'_IR120')
  transfer[short]=np.stack((w,alt))
assert len(response)==24 and len(transfer)==10
assert set(response)-{'inside','g'}==set(np.load(inp/'moments.npz').files)-{'height_m'}
with open('recovered_sources.csv','w',encoding='utf-8',newline='') as f:
 w=csv.writer(f,lineterminator='\n');w.writerow('case group file_sha256 regular_points max_abs_clock_error_s'.split());w.writerows(manifest)
for data,name in [(response,'response_005'),(transfer,'monitor_transfer')]:
 np.savez(dest/(name+'.npz'),**data)
 print(name,sorted(data),flush=True)
