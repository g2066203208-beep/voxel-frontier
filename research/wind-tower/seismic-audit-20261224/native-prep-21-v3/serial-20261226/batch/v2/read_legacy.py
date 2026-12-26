"""Legacy I8R EQ05 only. Read ODB with Abaqus Python, native files remain untouched."""
from pathlib import Path as P
from odbAccess import openOdb
import json,os,sys,hashlib,re,csv,io
import numpy as np

ROOT=P.cwd()
assert __debug__ and ROOT==P("D:/WT52/I8R/legacy_EQ05_extract")
F='FLANGE_SOLID-1';C='CSEG_31-1';S='SSEG_01-1';T='PT_36X15P2-1'
parts=['CSEG_%02d-1'%i for i in range(1,32)]+['SSEG_%02d-1'%i for i in range(1,5)]
rings=parts[:31]+[F]+parts[31:]
labels=['11','22','33','12','13','23']
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
def save(out,name,d):
 np.savez_compressed(str(out/(name+'.npz')),**d)
def data(fr,key,orders=None):
 a={}; links={}
 for b in fr.fieldOutputs[key].bulkDataBlocks:
  n=b.instance.name if b.instance else 'ASSEMBLY'
  assert n not in a,(key,n)
  if key in ('S','E'):
   assert tuple(b.componentLabels)==tuple(key+k for k in (['11','22','12'] if n==T else labels)),(n,key,b.componentLabels)
   assert b.localCoordSystem is None or not len(b.localCoordSystem)
  d=np.array(b.data)
  if b.elementLabels is not None: ids=np.stack((b.elementLabels,b.integrationPoints),axis=1)
  else: ids=np.array(b.nodeLabels)
  assert len(ids)==len(d) and np.isfinite(d).all()
  if orders is not None: assert np.array_equal(orders[n],ids),(key,n)
  a[n]=d;links[n]=ids
 if orders is not None:assert len(a)==len(orders)
 return a,links
def take(source,target):
 index={tuple(k):j for j,k in enumerate(source.tolist())}
 assert len(index)==len(source)
 ids=np.array([index[tuple(k)] for k in target.tolist()])
 assert len(set(ids))==len(ids) and np.array_equal(source[ids],target)
 return ids
def principal(a):
 x,y,z,l,m,n=a.T
 vm=np.sqrt(.5*((x-y)**2+(y-z)**2+(z-x)**2)+3*(l*l+m*m+n*n))
 q=(x+y+z)/3; X=x-q;Y=y-q;Z=z-q
 p=np.sqrt((X*X+Y*Y+Z*Z+2*(l*l+m*m+n*n))/6)
 det=X*Y*Z+2*l*m*n-X*n*n-Y*m*m-Z*l*l
 ang=np.arccos(np.clip(det/np.where(p>1.e-14,2*p*p*p,1.),-1,1))/3
 return vm,q+2*p*np.cos(ang),q+2*p*np.cos(ang+2*np.pi/3)
def projection(coords):
 x=coords-coords.mean(0)
 m=np.zeros(x.shape+(3,))
 m[:,0,1]=x[:,2];m[:,0,2]=-x[:,1];m[:,1,0]=-x[:,2];m[:,1,2]=x[:,0];m[:,2,0]=x[:,1];m[:,2,1]=-x[:,0]
 return np.linalg.pinv(m.reshape(-1,3))
def packfields(fr,names):
 d={}
 for key in names:
  if key not in fr.fieldOutputs:continue
  for i,b in enumerate(fr.fieldOutputs[key].bulkDataBlocks):
   n=b.instance.name if b.instance else 'ASSEMBLY'
   k=key+'_'+n+'_'+str(i)
   d[k]=np.array(b.data);d[k+'_labels']=np.array(b.componentLabels)
   if b.elementLabels is not None:d[k+'_ids']=np.stack((b.elementLabels,b.integrationPoints),axis=1)
   else:d[k+'_ids']=np.array(b.nodeLabels)
   assert np.isfinite(d[k]).all()
 return d
def run(case):
 assert case in ('I8R_EQ05_A100','I8R_EQ05_IR120')
 src=ROOT.parent/case;out=ROOT/case
 ref=next(r for r in json.load(open(ROOT.parent/'review19/legacy_EQ05_RNA.json')) if r['case']==case)
 assert not (src/'run.lck').exists() and sha(src/'run.inp')==ref['deck8_sha256']
 assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (src/'run.sta').read_text() and 'Abaqus JOB run COMPLETED' in (src/'solve.txt').read_text(encoding='latin1')
 for tag in ['ERROR MESSAGES','WARNING MESSAGES DURING ANALYSIS']: assert re.search(r'(?m)^\s*0\s+'+tag,(src/'run.msg').read_text(encoding='latin1'))
 out.mkdir(exist_ok=True)
 assert not (out/'complete.json').exists()
 print('reading',case,flush=True)
 deck=(src/'run.inp').read_text(encoding='latin1')
 b=[]
 for axis in ('X','Z'):
  m=re.search(r'(?m)^\*Amplitude, name=PE_'+axis+r', time=STEP TIME\s*\n([^*]+)',deck)
  a=np.loadtxt(io.StringIO(m[1]),delimiter=',')
  assert a.shape==(17000,2) and np.allclose(a[:,0],np.arange(17000)*.005,rtol=0,atol=1e-8)
  b.append(a[:,1])
 base=np.c_[a[:,0],b[0],b[1]]
 assert 'material=STRAND_1860\n0.00112,' in deck
 db=openOdb(path=str(src/'run.odb'),readOnly=True)
 try:
  g=db.steps['Gravity'].frames[-1];st=db.steps['E_I8R_EQ05']
  assert len(st.frames)==1701
  times=np.empty(1701,dtype=float); expected=np.r_[np.arange(1700)*.05,84.995]
  geom={};order={};initial={};sel={}
  for key in ('S','E','U','A'):
   a,order[key]=data(st.frames[0],key)
   if key in ('S','E'):
    G,ids=data(g,key);initial[key]={n:G[n][take(ids[n],o)].astype('d') for n,o in order[key].items()}
   for n,o in order[key].items():
    geom[key+'_ids_'+n]=o
    if key in initial:geom[key+'_gravity_'+n]=initial[key][n]
  assert set(order['S'])==set(parts+[T,F]) and set(order['E'])==set(parts)
  assert set(order['U'])==set(rings+['ASSEMBLY']) and set(order['A'])==set(order['U'])
  assert len(order['S'][T])==36
  H=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
  ip=H[[0,1,3,2,4,5,7,6]]/np.sqrt(3.)
  wt=np.prod(1+ip[:,None,:]*H[None,:,:],axis=2)/8.
  for n in parts+[T,F]:
   obj=db.rootAssembly.instances[n]
   nodes={q.label:q.coordinates for q in obj.nodes};els={e.label:e.connectivity for e in obj.elements}
   geom[n+'_node']=np.array(sorted(nodes));geom[n+'_xyz']=np.array([nodes[i] for i in sorted(nodes)])
   geom[n+'_element']=np.array(sorted(els));geom[n+'_connectivity']=np.array([els[i] for i in sorted(els)])
   if n==T:continue
   lab=order['S'][n];elements,idx=np.unique(lab[:,0],return_inverse=True)
   xyz=np.array([[nodes[k] for k in els[j]] for j in elements],float)
   assert xyz.shape[1:]==(8,3)
   points=xyz.mean(1)[idx] if lab[:,1].max()==1 else (wt@xyz)[idx,lab[:,1]-1]
   geom['S_xyz_'+n]=points
  radius=np.hypot(geom['S_xyz_'+F][:,0],geom['S_xyz_'+F][:,2])
  zones=[np.where(radius<2.35)[0],np.where(radius>=2.35)[0]]
  assert min(map(len,zones))>0
  band=json.load(open(src/'run.json'))['bands']
  for n in parts:
   e=order['E'][n]
   assert set(e[:,0])==set(band[n[:-2]]['ids']),n
   sel[n]=take(order['S'][n],e)
   geom['band_'+n]=sel[n]
  fits=[]
  for i,n in enumerate(rings,1):
   ns=db.rootAssembly.nodeSets['R46_%02d_U'%i].nodes
   node={q.label:q.coordinates for group in ns for q in group if q.instanceName==n}
   ids=order['U'][n];assert set(ids)==set(node) and np.array_equal(ids,order['A'][n])
   X=np.array([node[q] for q in ids],float);geom['ring_xyz_'+n]=X;fits.append(projection(X))
  save(out,'geometry_and_initial',geom)
  for step in ('PT_BALANCE','Gravity'):
   fr=db.steps[step].frames[-1]
   save(out,step,packfields(fr,list(fr.fieldOutputs.keys())))
  freq=[float(fr.frequency) for fr in db.steps['MODAL_30'].frames if fr.mode>0]
  assert len(freq)==30
  H=st.historyRegions[ref['rna_region']].historyOutputs
  arr=np.asarray([H[k].data for k in ('U1','U3','A1','A3')])
  assert arr.shape==(4,17000,2) and np.allclose(arr[:,:,0],base[:,0],rtol=0,atol=6e-6)
  rt=arr[0,:,0];ag=np.array([np.interp(rt,base[:,0],base[:,i]) for i in (1,2)])
  rel=arr[:,:,1];acc=rel[2:]+ag
  rna=np.c_[rt,rel.T,ag.T,acc.T,np.hypot(*rel[:2]),np.hypot(*acc)]
  assert abs(rna[:,9].max()-ref['U8_peak_m'])<1.e-8
  np.savetxt(out/'RNA.csv',rna,delimiter=',',fmt='%.12g',header='t_s,U1_rel_m,U3_rel_m,A1_rel,A3_rel,ground_AX,ground_AZ,A1_abs,A3_abs,U_horizontal_m,A_horizontal_abs',comments='')
  print('initial and RNA verified',case,flush=True)
  frames=[];pt=[];bandrows=[];local=[];env={};evt={}
  def emit(region,n,ip,tensor,i,strain=None):
   vm,p1,p3=principal(tensor)
   vals=[vm,p1,-p3,tensor[:,1],-tensor[:,1]];names=['VM','S1','S3','S22max','S22min']
   signs=[1,1,-1,1,-1]
   if strain is not None:
    vals.extend([strain[:,1],-strain[:,1]]);names.extend(['E22max','E22min']);signs.extend([1,-1])
   row=[]
   for field,k,sign in zip(vals,names,signs):
    j=int(field.argmax());value=float(field[j])
    row.extend([sign*value,int(ip[j,0]),int(ip[j,1])])
    if region in ('C31_full','S01_full','FL_inner','FL_outer') and k in ('VM','S1','S3'):
     kk=region+'_'+k
     if kk not in evt or value>evt[kk]['score']:evt[kk]=dict(score=value,frame=i,time_s=times[i],element=int(ip[j,0]),ip=int(ip[j,1]),MPa=sign*value)
   return row
  off=np.cumsum([0]+[len(order['E'][n]) for n in parts])
  ids_band=np.concatenate([order['E'][n] for n in parts])
  g_s=np.concatenate([initial['S'][n][sel[n]] for n in parts])
  g_e=np.concatenate([initial['E'][n] for n in parts])
  for i,fr in enumerate(st.frames):
   times[i]=fr.frameValue;assert abs(times[i]-expected[i])<6e-6
   stress,_=data(fr,'S',order['S']);strain,_=data(fr,'E',order['E']);u,_=data(fr,'U',order['U']);a,_=data(fr,'A',order['A'])
   if i==0:assert max(abs(z).max() for z in stress.values())<100.
   d=stress[T][:,0].astype(float)*1.e-6
   pt.append(d)
   ring=[]
   for n,h in zip(rings,fits):
    uu=u[n].astype('d');aa=a[n].astype('d')
    ring.append(np.r_[uu.mean(0),aa.mean(0),h@uu.ravel()])
   frames.append(ring)
   full={n:(initial['S'][n]+stress[n])*1.e-6 for n in (C,S,F)}
   for n,reg in [(C,'C31_full'),(S,'S01_full'),(F,'FL')]:
    for label,indices in ([('FL_inner',zones[0]),('FL_outer',zones[1])] if n==F else [(reg,slice(None))]):
     local.append([i,times[i],label]+emit(label,n,order['S'][n][indices],full[n][indices],i))
   bs=(g_s+np.concatenate([stress[n][sel[n]] for n in parts]))*1e-6
   be=np.concatenate([strain[n] for n in parts]).astype(float)
   # Engineering normal strain at saved band IPs, ODB perturbation output.
   for z,n in enumerate(parts):
    sl=slice(off[z],off[z+1])
    bandrows.append([i,times[i],n]+emit(n,n,ids_band[sl],bs[sl],i,be[sl]))
   if i%100==0:print('field',i,flush=True)
  def dump_rows(filename,rows,metrics):
   with (out/filename).open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['frame','t_s','region']+[m+s for m in metrics for s in ['','_element','_ip']]);w.writerows(rows)
  cols=['VM_MPa','S1_MPa','S3_MPa','S22max_MPa','S22min_MPa']
  dump_rows('joint_frames.csv',local,cols);dump_rows('bands35.csv',bandrows,cols+['E22max_delta','E22min_delta'])
  del bandrows
  pt=np.array(pt);pt0=initial['S'][T][:,0]*1.e-6
  force=(pt+pt0)*1.12
  save(out,'PT36',dict(time_s=times,element=order['S'][T][:,0],base_MPa=pt0,increment_MPa=pt,total_kN=force))
  rr=np.array(frames)
  ag3=np.c_[np.interp(times,base[:,0],base[:,1]),np.zeros(len(times)),np.interp(times,base[:,0],base[:,2])]
  save(out,'rings36',dict(time_s=times,instances=rings,U_rel_m=rr[:,:,:3],A_rel_mps2=rr[:,:,3:6],A_abs_mps2=rr[:,:,3:6]+ag3[:,None,:],rotation_rad=rr[:,:,6:],ring_height_m=[geom['ring_xyz_'+n][:,1].mean() for n in rings]))
  ctrl={k:row['frame'] for k,row in evt.items()}
  ctrl.update(RNA_U=int(np.argmin(abs(times-rt[rna[:,9].argmax()]))),RNA_A=int(np.argmin(abs(times-rt[rna[:,10].argmax()]))),PTmax=int(force.sum(1).argmax()),PTmin=int(force.sum(1).argmin()))
  for i in sorted(set(ctrl.values())):
   fr=st.frames[i]
   save(out,'key_%04d'%i,packfields(fr,list(fr.fieldOutputs.keys())))
   print('control',i,flush=True)
  hist=[];where=[];names=[]
  for n,h in st.historyRegions.items():
   m=re.search(r'FLANGE_SOLID-1\.(\d+).*?Point (\d+)',n,re.I)
   if not m:continue
   ar=np.array([h.historyOutputs['S'+label].data for label in labels])
   assert ar.shape==(6,len(rt),2) and np.array_equal(ar[:,:,0],np.broadcast_to(rt,(6,len(rt))))
   where.append(tuple(map(int,m.groups())));names.append(n);hist.append(ar[:,:,1].T.astype('f4'))
  assert len(set(where))==len(where)==48
  hist=np.stack(hist,0);ipidx=take(order['S'][F],np.array(where))
  save(out,'plate48',dict(element_ip=where,time_s=rt,names=names,components=['S'+q for q in labels],delta_Pa=hist,base_Pa=initial['S'][F][ipidx]))
  modes={}
  for fr in db.steps['MODAL_30'].frames:
   if fr.mode<=0:continue
   fields=packfields(fr,['U','UR'])
   for k,b in fields.items():
    if k.endswith(('_ids','_labels')):
     if k in modes:assert np.array_equal(modes[k],b)
     else:modes[k]=b
    else:modes['mode%02d_'%fr.mode+k]=b
  modes['frequencies_Hz']=freq;save(out,'modes',modes)
  print('finished fields',case,flush=True)
 finally:db.close()
 odbh=sha(src/'run.odb')
 assert odbh==ref['odb8_sha256']
 report=dict(case=case,scope='Legacy historical EQ05, independent of NEW21. Gravity stress added once to dynamic tensor before invariants. E is dynamic increment at the lowest band of each of 35 segments. Historical ODB has no dynamic RF, no whole-height lower rings or full dynamic displacement field, no modal coordinates or dynamic damage. Control frames preserve all originally requested field values; only summary/envelope histories retained outside these frames except PT, RNA and 48 plate IPs. Do not infer contact opening, yielding, cracking or damage.',odb_sha256=odbh,deck_sha256=ref['deck8_sha256'],step=ref['raw_step'],frequency_Hz=freq,frame_count=len(times),sample_count=len(rt),RNA_U_m=float(rna[:,9].max()),RNA_A_mps2=float(rna[:,10].max()),PT_force_range_MN=(float(force.sum(1).min()/1000),float(force.sum(1).max()/1000)),joint=evt,control=ctrl,fields='S and E in geometry_and_initial and key fields use native SI. Joint and band CSV total stress MPa. RNA and rings use relative motion with input acceleration added once for absolute acceleration. Key displacement fields cover only original selected nodes. Ring rotations are small rigid-body fits about XYZ from actual nodal U.')
 (out/'complete.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
 print('COMPLETE',case,flush=True)
if __name__=='__main__':run(sys.argv[1])

