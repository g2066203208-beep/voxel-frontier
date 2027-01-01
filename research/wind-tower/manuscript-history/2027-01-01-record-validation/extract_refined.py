"""Read-only transfer and retained native fields, run with Abaqus Python 2025.
The interrupted original is read only for its first six complete steps. Never remove lock files.
"""
from odbAccess import openOdb
from abaqusConstants import INTEGRATION_POINT
from pathlib import Path as P
import json,re,numpy as np,os,sys,hashlib,time
def sha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(4<<20),b''):h.update(b)
 return h.hexdigest()
def js(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def out(p,x):p.write_text(json.dumps(x,indent=1,ensure_ascii=True)+'\n',encoding='utf-8')
def tag(n):return n.upper().replace('CSEG_','C').replace('SSEG_','S').replace('FLANGE_SOLID','F').replace('PT_36X15P2','P').split('-')[0]
def used(inst):
 return inst is not None and inst.name.upper().startswith(('CSEG_','SSEG_','FLANGE_SOLID','PT_36X15P2'))
def get_s(fr,ns):
 v={}
 for b in fr.fieldOutputs['S'].bulkDataBlocks:
  if b.position!=INTEGRATION_POINT or not used(b.instance):continue
  name=tag(b.instance.name)
  assert name not in v
  if name!='P':assert b.localCoordSystem is None or not len(b.localCoordSystem)
  lab=np.asarray(b.elementLabels);ip=np.asarray(b.integrationPoints)
  n=ns[name]['n'];m=ns[name]['nip']
  a=np.asarray(b.data,dtype=np.float32).reshape(len(lab),-1)
  if name=='P':a=a[:,:1]
  assert a.shape==(n*m,1 if name=='P' else 6) and np.isfinite(a).all()
  r=np.lexsort((ip,lab))
  assert np.array_equal(lab[r],np.repeat(np.arange(1,n+1),m)) and np.array_equal(ip[r],np.tile(np.arange(1,m+1),n))
  v[name]=a[r]
 assert set(v)==set(ns),(fr.frameValue,list(v))
 return v
def geometry(odb):
 g={};ns={}
 for n,ins in odb.rootAssembly.instances.items():
  if not used(ins):continue
  k=tag(n);els=ins.elements;nds=ins.nodes
  assert k not in ns
  assert np.array_equal([nd.label for nd in nds],np.arange(1,len(nds)+1))
  assert np.array_equal([e.label for e in els],np.arange(1,len(els)+1))
  mat=set(e.type for e in els);assert len(mat)==1
  t=next(iter(mat));nip={'C3D8R':1,'C3D8I':8,'T3D2':1,'C3D8':8}[t]
  ns[k]=dict(instance=n,n=len(els),nnode=len(nds),element=t,nip=nip)
  g[k+'_x']=np.array([a.coordinates for a in nds],float)
  g[k+'_e']=np.array([e.connectivity for e in els],np.int32)-1
 assert len(ns)==37 and ns['F']['n']==13824 and ns['C31']['n']==1536 and ns['S01']['n']==192
 return ns,g
def rings(odb):
 asm=odb.rootAssembly;tags=sorted(k for k in asm.nodeSets.keys() if re.fullmatch(r'R46_\d\d_[LU]',k));assert len(tags)==72
 dom=[]
 for k in tags:
  st=asm.nodeSets[k];assert len(st.instanceNames)==1
  nodes=st.nodes[0]
  x=np.array([r.coordinates for r in nodes],float);ids=np.array([r.label for r in nodes],int)
  H=np.c_[np.ones(len(x)),-(x[:,2]-x[:,2].mean()),x[:,0]-x[:,0].mean()]
  dom.append((k,st.instanceNames[0],ids,x,H))
 return dom
def extract(code):
 assert P.cwd().drive.upper()=='D:' and __debug__ and code in ['RA9','IA9','RB9','IB9']
 f=P(code)/'run.odb'; d=P(code+'_extract');d.mkdir(exist_ok=True)
 inputs=js(P(code+'_input.json'))
 if code=='A90':
  inc={k:inputs['increments'][k]for k in ('PX','PZ','ER02')};assert f.stat().st_size==775946240
  assert 'W11 0' in P('probe_A90.log').read_text(encoding='utf-8-sig')
 else:
  assert js(P(code+'_run.json'))['passed'] and not f.with_suffix('.lck').exists()
  inc=inputs['increments']
 if (d/'receipt.json').exists():
  rec=js(d/'receipt.json');assert rec['odb_sha256']==sha(f) and all(sha(d/k)==v for k,v in rec['artifacts'].items())
  print(code,'already verified');return
 t0=time.time();st=f.stat()
 assert sha(P(code)/'run.inp')==inputs['new_sha256']
 ledger=dict(code=code,status='complete native job' if code!='A90'else 'interrupted, retained complete steps only',deck=inputs['new_sha256'],odb_bytes=st.st_size,steps={},read_only=True)
 odb=openOdb(path=str(f.resolve()),readOnly=True)
 try:
  ns,geom=geometry(odb);assert ns['C31']['element']==inputs['C31_element'] and ns['C31']['nnode']==2160;ledger['regions']=ns
  ix=0
  for k in sorted(ns):
   v=ns[k];v['start']=ix;ix+=v['n']*v['nip'];v['stop']=ix
  n=ix
  def flatten(stress):
   v=np.zeros((n,6),np.float32)
   for k,q in ns.items():v[q['start']:q['stop'],:stress[k].shape[1]]=stress[k]
   return v
  modes=odb.steps['MODAL_90'];assert len(modes.frames)==91
  for phase in ['PT_BALANCE','Gravity']:
   step=odb.steps[phase];fr=step.frames[-1]
   assert abs(fr.frameValue-1)<1e-6
   geom[phase]=flatten(get_s(fr,ns));ledger[phase]=dict(increment=fr.incrementNumber,last_s=fr.frameValue)
   if 'PEEQ' in fr.fieldOutputs:
    for b in fr.fieldOutputs['PEEQ'].bulkDataBlocks:
     if not used(b.instance) or b.position!=INTEGRATION_POINT:continue
     k=tag(b.instance.name);idx=np.lexsort((b.integrationPoints,b.elementLabels))
     geom[phase+'_PEEQ_'+k]=np.asarray(b.data,dtype=np.float32).reshape(-1)[idx]
  for key in ('EIGFREQ','EIGVAL','GM','PF1','PF3','EM1','EM3','CD'):
   a=np.asarray(modes.historyRegions['Assembly ASSEMBLY'].historyOutputs[key].data,float)
   assert np.array_equal(a[:,0],np.arange(1,91));geom[key]=a[:,1]
  dom=rings(odb);geom['ring_tags']=np.array([q[0] for q in dom])
  geom['ring_h']=np.array([q[3][:,1].mean()for q in dom])
  U=np.zeros((90,73,3));R=np.zeros((90,72,2))
  assert geom['EIGFREQ'][0]>.10 and geom['EIGFREQ'][0]<.21
  print(code,'n',n,'frequency',geom['EIGFREQ'][:2],flush=True)
  with (d/'modal_S.npy').open('wb')as fp:
   np.lib.format.write_array_header_1_0(fp,dict(descr='<f4',fortran_order=False,shape=(90,n,6)))
   for j in range(90):
    fr=modes.frames[j+1];assert fr.mode==j+1
    flat=flatten(get_s(fr,ns));fp.write(flat.tobytes())
    data={}
    for b in fr.fieldOutputs['U'].bulkDataBlocks:
     k=b.instance.name if b.instance else 'RNA'
     assert k not in data
     data[k]=(np.array(b.nodeLabels),np.array(b.data,float))
    assert len(data['RNA'][0])==1
    U[j,0]=data['RNA'][1][0]
    for ri,(tag0,inst,ids,pos,H)in enumerate(dom):
     labels,values=data[inst];ind=np.searchsorted(labels,ids);assert np.array_equal(labels[ind],ids)
     q=values[ind];U[j,ri+1]=q.mean(0);R[j,ri]=np.linalg.lstsq(H,q[:,1],rcond=None)[0][1:]
    if (j+1)%30==0:print('modal',j+1,flush=True)
  geom.update(U=U,R=R)
  np.savez_compressed(str(d/'geom.npz'),**geom)
  for name,cnt in inc.items():
   print(code,name,'reading',flush=True)
   s=odb.steps[name];fr=s.frames[-1]
   assert fr.incrementNumber==cnt and abs(fr.frameValue-.005*cnt)<5e-5
   assert abs(s.frames[0].frameValue)<1e-6
   ledger['steps'][name]=dict(increments=cnt,field_frames=len(s.frames),t_end=fr.frameValue)
   hm=s.historyRegions['Assembly ASSEMBLY'].historyOutputs
   RNA=s.historyRegions['Node ASSEMBLY.1'].historyOutputs
   pk={}
   def vec(h,nct):
    z=np.asarray(h.data,dtype=float)
    assert z.shape==(nct+1,2) and np.isfinite(z).all() and np.max(abs(z[:,0]-np.arange(nct+1)*.005))<5e-5
    return z[:,1].astype('float32')
   for key in ('GU','GA'):
    vals=np.empty((90,cnt+1),np.float32)
    for j in range(90):vals[j]=vec(hm[key+str(j+1)],cnt)
    assert np.all(vals[:,0]==0) and np.any(vals)
    np.save(str(d/(name+'_'+key+'.npy')),vals,allow_pickle=False)
    del vals
   pk['RNA']=np.array([vec(RNA[z],cnt)for z in ['U1','U3','A1','A3']])
   monitor=[];loc=[]
   for key,v in s.historyRegions.items():
    if not key.startswith('Element '):continue
    q=re.fullmatch(r'Element (.*)\.(\d+) Int Point (\d+)',key);assert q
    part=tag(q.group(1));e=int(q.group(2));ip=int(q.group(3))
    ix=ns[part]['start']+(e-1)*ns[part]['nip']+ip-1
    assert ix<ns[part]['stop']
    loc.append(ix)
    ar=[]
    for v1 in ['S11','S22','S33','S12','S13','S23']:
     y=np.asarray(v.historyOutputs[v1].data,dtype=float)
     jt=np.rint(y[:,0]/.005).astype(int)
     assert np.max(abs(y[:,0]-.005*jt))<5e-5 and np.array_equal(jt,np.unique(np.r_[np.arange(0,cnt,10),cnt]))
     ar.append(y[:,1])
    monitor.append(np.stack(ar,axis=1))
   if monitor:
    expected=72+4*ns['C31']['nip'];assert len(loc)==expected and len(set(loc))==expected
    pk.update(tags=np.asarray(loc,int),at=jt,history=np.asarray(monitor,np.float32))
   if name not in ['PX','PZ']:
    fieldticks=[fr.incrementNumber for fr in s.frames]
    pk['fieldticks']=np.array(fieldticks,dtype=int)
    with (d/(name+'_field.npy')).open('wb')as o:
     np.lib.format.write_array_header_1_0(o,dict(descr='<f4',fortran_order=False,shape=(len(s.frames),n,6)))
     for fr in s.frames:
      v=flatten(get_s(fr,ns));o.write(v.tobytes())
   np.savez_compressed(str(d/(name+'_qa.npz')),**pk)
   print(name,cnt,'done',round(time.time()-t0,1),flush=True)
 finally:odb.close()
 assert f.stat().st_mtime_ns==st.st_mtime_ns and f.stat().st_size==st.st_size
 ledger['odb_sha256']=sha(f)
 ledger['artifacts']={p.name:sha(p)for p in sorted(d.glob('*.np*'))}
 out(d/'receipt.json',ledger)
 print('complete',code,len(inc),round(time.time()-t0,1),flush=True)
for code in sys.argv[1:]:extract(code)
