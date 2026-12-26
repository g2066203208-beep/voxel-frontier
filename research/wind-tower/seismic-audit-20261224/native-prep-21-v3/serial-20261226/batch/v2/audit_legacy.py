"""Validate a historic I8R_EQ05 extract; package for private archives only."""
import hashlib,json,sys,csv,math,re,zipfile,io
from pathlib import Path as P
import numpy as np
root=P.cwd()
assert __debug__ and root==P('D:/WT52/I8R/legacy_EQ05_extract')
case=sys.argv[1]
assert case in ('I8R_EQ05_A100','I8R_EQ05_IR120')
d=root/case;src=root.parent/case
assert not (src/'run.lck').exists() and (d/'complete.json').exists()
F='FLANGE_SOLID-1';T='PT_36X15P2-1';C='CSEG_31-1';S='SSEG_01-1'
parts=['CSEG_%02d-1'%i for i in range(1,32)]+['SSEG_%02d-1'%i for i in range(1,5)]
reg={'C31_full':C,'S01_full':S,'FL_inner':F,'FL_outer':F}
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
def jsonread(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p,s):
 if p.exists():assert p.read_bytes()==s,p
 else:p.open('xb').write(s)
def savejson(p,o):save(p,(json.dumps(o,indent=2,allow_nan=False)+'\n').encode('ascii'))
def rows(p):
 with open(p,newline='') as f:yield from csv.DictReader(f)
def tab(p):return np.loadtxt(p,delimiter=',',skiprows=1)
def vm(a):
 x,y,z,l,m,n=np.moveaxis(a,-1,0)
 return np.sqrt(.5*((x-y)**2+(y-z)**2+(z-x)**2)+3*(l*l+m*m+n*n))
def eig(a):
 return np.linalg.eigvalsh(a[:,[0,3,4,3,1,5,4,5,2]].reshape(-1,3,3))
def read_np(p):
 with np.load(p,allow_pickle=False) as dat:
  res={k:dat[k] for k in dat.files}
 for k,a in res.items():
  if a.dtype.kind=='f':assert np.isfinite(a).all(),(k,p)
 return res
def field(tab,tag,n):
 [k]=[k for k in tab if k.startswith(tag+'_'+n+'_') and k.split('_')[-1].isdigit()]
 return tab[k],tab[k+'_ids']
info=jsonread(d/'complete.json')
ref=next(r for r in jsonread(root.parent/'review19/legacy_EQ05_RNA.json') if r['case']==case)
assert case==info['case'] and info['frame_count']==1701 and info['sample_count']==17000
assert info['deck_sha256']==ref['deck8_sha256']==sha(src/'run.inp')
assert info['odb_sha256']==ref['odb8_sha256']==sha(src/'run.odb')
assert len(info['frequency_Hz'])==30 and min(info['frequency_Hz'])>0
assert (src/'run.sta').read_text().strip().endswith('THE ANALYSIS HAS COMPLETED SUCCESSFULLY')
rna=tab(d/'RNA.csv')
assert rna.shape==(17000,11) and np.isfinite(rna).all()
assert np.allclose(rna[:,0],np.arange(17000)*.005,atol=6e-6,rtol=0)
assert np.allclose(rna[:,3:5]+rna[:,5:7],rna[:,7:9],atol=1e-8,rtol=0)
assert np.allclose(rna[:,9],np.linalg.norm(rna[:,1:3],axis=1),atol=1e-8,rtol=0)
assert np.allclose(rna[:,10],np.linalg.norm(rna[:,7:9],axis=1),atol=1e-8,rtol=0)
assert abs(ref['U8_peak_m']-rna[:,9].max())<1e-8 and abs(info['RNA_A_mps2']-rna[:,10].max())<1e-8
ag=[]
deck=(src/'run.inp').read_text(encoding='latin1')
for k,axis in enumerate('XZ'):
 m=re.search(r'(?m)^\*Amplitude, name=PE_'+axis+r', time=STEP TIME\s*\n([^*]+)',deck)
 a=np.loadtxt(io.StringIO(m[1]),delimiter=',')
 ag.append(a[:,1])
 assert np.max(abs(np.interp(rna[:,0],a[:,0],a[:,1])-rna[:,k+5]))<1e-7
geo=read_np(d/'geometry_and_initial.npz')
gravity=read_np(d/'Gravity.npz')
pre=read_np(d/'PT_BALANCE.npz')
for n in parts+[F,T]:
 x,labels=field(gravity,'S',n)
 tab_ids={tuple(q):i for i,q in enumerate(labels.tolist())}
 ids=[tab_ids[tuple(q)] for q in geo['S_ids_'+n].tolist()]
 assert np.array_equal(x[ids],geo['S_gravity_'+n])
for phase in (gravity,pre):
 peeq,ip=field(phase,'PEEQ',F)
 assert len(peeq)==len(geo['S_ids_'+F])
peeq0=float(field(gravity,'PEEQ',F)[0].max())
del gravity,pre
modepath=d/'modes.npz'
with np.load(modepath,allow_pickle=False) as md:
 assert np.array_equal(md['frequencies_Hz'],info['frequency_Hz'])
 assert len({key[:6] for key in md.files if key.startswith('mode')})==30
 for name in md.files: 
  a=md[name]
  if a.dtype.kind=='f':assert np.isfinite(a).all(),name
pt=read_np(d/'PT36.npz')
rings=read_np(d/'rings36.npz')
t=pt['time_s']
assert t.shape==(1701,) and np.allclose(t,np.r_[np.arange(1700)*.05,84.995],atol=6e-6,rtol=0)
assert np.array_equal(rings['time_s'],t)
assert pt['total_kN'].shape==(1701,36) and len(set(pt['element']))==36
assert np.allclose(pt['total_kN'],(pt['base_MPa']+pt['increment_MPa'])*1.12)
assert np.array_equal(pt['element'],geo['S_ids_'+T][:,0])
assert np.allclose(pt['base_MPa'],geo['S_gravity_'+T][:,0]*1e-6)
assert list(rings['instances'])==parts[:31]+[F]+parts[31:]
for k in ['U_rel_m','A_rel_mps2','A_abs_mps2','rotation_rad']:assert rings[k].shape==(1701,36,3)
ground=np.column_stack([np.interp(t,np.arange(17000)*.005,ag[0]),np.zeros(len(t)),np.interp(t,np.arange(17000)*.005,ag[1])])
assert np.allclose(rings['A_rel_mps2']+ground[:,None,:],rings['A_abs_mps2'],rtol=0,atol=1e-7)
plate=read_np(d/'plate48.npz')
assert plate['delta_Pa'].shape==(48,17000,6) and plate['base_Pa'].shape==(48,6)
assert np.allclose(plate['time_s'],rna[:,0],atol=1e-8,rtol=0)
flmap={tuple(l):i for i,l in enumerate(geo['S_ids_'+F].tolist())}
plate_idx=np.array([flmap[tuple(l)] for l in plate['element_ip'].tolist()])
assert len(set(plate_idx))==48 and np.array_equal(plate['base_Pa'],geo['S_gravity_'+F][plate_idx])
ra=np.linalg.norm(geo['S_xyz_'+F][:,[0,2]],axis=1)
plate_zone=np.where(ra[plate_idx]<2.35,'FL_inner','FL_outer')
raw_idx=np.r_[np.arange(0,17000,10),16999]
assert np.max(abs(plate['time_s'][raw_idx]-t))<1e-5
sample=[]
for k,(e,ip) in enumerate(plate['element_ip']):
 y=vm((plate['base_Pa'][k]+plate['delta_Pa'][k])*1e-6)
 j=y.argmax();b=y[raw_idx].argmax()
 sample.append([int(e),int(ip),plate_zone[k],float(y[j]),float(plate['time_s'][j]),float(y[raw_idx][b]),float(t[b]),float((1-y[raw_idx][b]/y[j])*100)])
buf=io.StringIO(newline='')
w=csv.writer(buf);w.writerow(['element','ip','zone','VMtotal_MPa_history','time_history_s','VMtotal_MPa_field','time_field_s','relative_peak_loss_pct']);w.writerows(sample)
save(d/'plate_sampling.csv',buf.getvalue().encode('ascii'))
control=set(map(int,info['control'].values()))
assert {int(p.stem.split('_')[-1]) for p in d.glob('key_*.npz')}==control
joint={};band={};meta={}
def finite_row(row):
 assert all(math.isfinite(float(x)) for k,x in row.items() if k!='region')
def envelope(source,heads,labels,m):
 n=0;lookup={}
 for i,r in enumerate(rows(source)):
  f=i//m;region=r['region']
  assert int(r['frame'])==f and abs(float(r['t_s'])-t[f])<1e-6 and region==labels[i%m]
  finite_row(r)
  assert float(r['S1_MPa'])>=float(r['S3_MPa']) and float(r['VM_MPa'])>=0
  assert float(r['S22max_MPa'])>=float(r['S22min_MPa'])
  if m==35:assert float(r['E22max_delta'])>=float(r['E22min_delta'])
  n+=1
  for key in heads:
   value=float(r[key]);sign=-1 if key in ('S3_MPa','S22min_MPa','E22min_delta') else 1
   if region not in lookup:lookup[region]={}
   if key not in lookup[region] or sign*lookup[region][key]['value']<sign*value:
    lookup[region][key]=dict(frame=f,t_s=t[f],value=value,element=int(r[key+'_element']),ip=int(r[key+'_ip']))
  if f in control:
   if m==35:band[(f,region)]=r
   else:joint[(f,region)]=r
 assert n==1701*m
 return lookup
metrics=['VM_MPa','S1_MPa','S3_MPa','S22max_MPa','S22min_MPa']
meta['full_joint']=envelope(d/'joint_frames.csv',metrics,list(reg),4)
meta['representative_bands']=envelope(d/'bands35.csv',metrics+['E22max_delta','E22min_delta'],parts,35)
for name,entries in meta['full_joint'].items():
 for metric in ('VM','S1','S3'):
  rec=entries[metric+'_MPa'];pair=info['joint'][name+'_'+metric]
  assert rec['frame']==pair['frame'] and abs(rec['value']-pair['MPa'])<1e-8
  assert (rec['element'],rec['ip'])==(pair['element'],pair['ip'])
savejson(d/'envelopes.json',meta)

maxdif=0.;tensor_err=0.;frames_summary=[]
def check_values(r,ss,idmap,ee=None):
 global maxdif
 loc={tuple(p):j for j,p in enumerate(idmap.tolist())}
 ev=eig(ss)
 calc={'VM_MPa':vm(ss),'S1_MPa':ev[:,2],'S3_MPa':ev[:,0],'S22max_MPa':ss[:,1],'S22min_MPa':ss[:,1]}
 if ee is not None:calc.update(E22min_delta=ee[:,1],E22max_delta=ee[:,1])
 for k,a in calc.items():
  ix=loc[int(r[k+'_element']),int(r[k+'_ip'])]
  extreme=a.min() if k in ('S3_MPa','S22min_MPa','E22min_delta') else a.max()
  diff=max(abs(float(r[k])-a[ix]),abs(float(r[k])-extreme))
  tol=1e-10 if k.startswith('E22') else 2e-5
  assert diff<tol,(r['region'],k,diff)
  if not k.startswith('E22'):maxdif=max(maxdif,float(diff))
for frame in sorted(control):
 tab=read_np(d/('key_%04d.npz'%frame))
 assert frame<len(t)
 for n in parts+[F,T]:
  ds,lab=field(tab,'S',n)
  assert np.array_equal(lab,geo['S_ids_'+n])
  s=(ds+geo['S_gravity_'+n])*1e-6
  if n==T:
   assert np.allclose(s[:,0],pt['base_MPa']+pt['increment_MPa'][frame],atol=1e-8)
   continue
  if n==F:
   for label,mask in [('FL_inner',ra<2.35),('FL_outer',ra>=2.35)]:
    check_values(joint[frame,label],s[mask],lab[mask])
   err=abs(ds[plate_idx].astype(float)-plate['delta_Pa'][:,raw_idx[frame],:]).max()
   assert err<100,err
   tensor_err=max(tensor_err,float(err))
   continue
  if n in (C,S):check_values(joint[frame,'C31_full' if n==C else 'S01_full'],s,lab)
  e,elab=field(tab,'E',n);sel=geo['band_'+n]
  assert np.array_equal(elab,lab[sel]) and np.array_equal(elab,geo['E_ids_'+n])
  check_values(band[frame,n],s[sel],elab,e)
 for i,n in enumerate(rings['instances']):
  u,lu=field(tab,'U',n);a,la=field(tab,'A',n)
  assert np.array_equal(lu,la) and np.array_equal(lu,geo['U_ids_'+n])
  assert np.allclose(u.mean(0,dtype=float),rings['U_rel_m'][frame,i]) and np.allclose(a.mean(0,dtype=float),rings['A_rel_mps2'][frame,i])
  x=geo['ring_xyz_'+n];x=x-x.mean(0)
  rot=rings['rotation_rad'][frame,i]
  residual=u-u.mean(0,dtype=float)-np.cross(rot,x)
  assert np.linalg.norm(np.cross(x,residual).sum(0))<1e-6
 for kind,cols in [('U',[1,2]),('A',[3,4])]:
  a,ids=field(tab,kind,'ASSEMBLY')
  assert len(a)==1 and np.allclose(a[0,[0,2]],rna[raw_idx[frame],cols],rtol=1e-5,atol=2e-6)
 frames_summary.append(dict(frame=frame,t_s=t[frame],events=[k for k,i in info['control'].items() if i==frame]))
 del tab
print(case,'control frames checked',sorted(control),flush=True)
audit=dict(verified=True,case=case,odb_sha256=info['odb_sha256'],deck_sha256=info['deck_sha256'],RNA_U_m=info['RNA_U_m'],RNA_A_mps2=info['RNA_A_mps2'],frequency_Hz=info['frequency_Hz'][:4],
 historical=True,scope=info['scope'],PT_force_range_MN=info['PT_force_range_MN'],flange_PEEQ_Gravity_max=peeq0,
 joint={k:v for k,v in info['joint'].items() if (k.startswith('FL_') and k.endswith('_VM')) or k in ['C31_full_S1','C31_full_S3','S01_full_VM']},
 selected_frames=frames_summary,max_critical_stress_difference_MPa=maxdif,max_plate_tensor_difference_Pa=tensor_err,max_48pt_VM_MPa_history=max(v[3] for v in sample),max_48pt_VM_MPa_shared=max(v[5] for v in sample),
 samples=dict(RNA=17000,ring_count=36,frames=1701,full_joint_rows=6804,bands=35,band_rows=59535,tendon_count=36,plate_IPs=48,plate_samples=17000))
savejson(d/'audit.json',audit)
files={p.name:p for p in d.iterdir() if p.is_file() and p.suffix in ('.csv','.json','.npz')}
for name in ['run.inp','run.json','run.sta','run.dat','run.msg','check.dat','check.msg','solve.txt']:
 files['native/'+name]=src/name
files['read_legacy.py']=d/'read_legacy.py' if (d/'read_legacy.py').exists() else root/'read_legacy.py'
files['audit_legacy.py']=P(__file__)
log=next(p for p in sorted(root.glob(case+'_*.log'),reverse=True) if 'COMPLETE '+case in p.read_text(encoding='utf-8-sig'))
files['read.log']=log
files['old_pair_reference.json']=root.parent/'review19/legacy_EQ05_RNA.json'
files['README.md']=root/'README.md'
sums={n:sha(p) for n,p in files.items()}
package=P(case+'_legacy.zip')
if not package.exists():
 with zipfile.ZipFile(package,'x',8,compresslevel=4) as z:
  for name,f in files.items():z.write(f,name)
  z.writestr('manifest.json',json.dumps(sums,indent=2))
with zipfile.ZipFile(package) as z:
 assert z.testzip() is None and json.loads(z.read('manifest.json'))==sums
 for n,h in sums.items():assert hashlib.sha256(z.read(n)).hexdigest()==h
parts_list=[];actual=hashlib.sha256()
with package.open('rb') as f:
 for i,b in enumerate(iter(lambda:f.read(24000000),b''),1):
  dest=P(package.name+'.%03d'%i)
  save(dest,b)
  actual.update(dest.read_bytes())
  parts_list.append(dict(name=dest.name,sha256=sha(dest),bytes=dest.stat().st_size))
assert actual.hexdigest()==sha(package)
receipt=dict(key=case,archive=package.name,sha256=actual.hexdigest(),bytes=package.stat().st_size,parts=parts_list,odb_sha256=info['odb_sha256'],deck_sha256=info['deck_sha256'],audit_sha256=sha(d/'audit.json'),verified_members=len(sums),local_verified=True,remote_verified=False,delete_authorized=False)
savejson(P(case+'_receipt.json'),receipt)
print(json.dumps(receipt),flush=True)

