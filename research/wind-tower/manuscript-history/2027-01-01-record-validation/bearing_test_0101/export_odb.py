"""Read Abaqus/Standard 2025 results in read-only mode. Centroid stress averaging is never used.
From this folder: abaqus python export_odb.py REF path/to/original or abaqus python export_odb.py R60 R60
"""
from odbAccess import openOdb
import numpy as np
import sys,os,json,hashlib,csv,io
from pathlib import Path as P
def H(file):
 h=hashlib.sha256()
 with file.open('rb') as f:
  for block in iter(lambda:f.read(1<<20),b''):h.update(block)
 return h.hexdigest()
def records(name,rs):
 with name.open('w',newline='')as f:
  w=csv.DictWriter(f,list(rs[0]),lineterminator='\n');w.writeheader();w.writerows(rs)
def main():
 tag=sys.argv[1];where=P(sys.argv[2]);original=tag in ('REF','REF6')
 dst=P('extract')/tag;dst.mkdir(exist_ok=True,parents=True)
 odb=where/'run.odb';assert not (where/'run.lck').exists()
 geom=json.loads(P('geometry_interior.json' if tag in ('IR','IB')else 'geometry_tangent.json' if tag in ('ZR','ZB')else 'geometry_grid.json' if tag in ('GR','GB','G0','GM','ZR','ZB','IR','IB')else 'geometry_matched.json' if tag in ('M4','M6')else 'geometry.json').read_text())[tag]
 assert geom['sha256']==H(where/'trial.inp')
 assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (where/'run.sta').read_text()
 assert 'Abaqus JOB run COMPLETED'in (where/'run.log').read_text()
 assert 'THE ANALYSIS HAS BEEN COMPLETED'in (where/'run.msg').read_text()
 h=H(odb)
 if not original:assert h==json.loads((where/'solver.json').read_text())['odb']
 if (dst/'check.json').exists():
  old=json.loads((dst/'check.json').read_text());assert old['odb']==h
  if all((dst/p).exists()and H(dst/p)==sha for p,sha in old['data'].items()):
   print('Existing checked extraction',tag);return
 db=openOdb(path=str(odb.resolve()),readOnly=True)
 ins=dict(F='FLANGE_SOLID-1',C='CSEG_31-1',S='SSEG_01-1',T='PT_36X15P2-1')
 data={};out={};hist=[];layout={}
 try:
  st=db.steps['PT_BALANCE'];assert len(db.steps)==1 and abs(st.frames[-1].frameValue-1)<1e-6
  geomdat={}
  for key,nm in ins.items():
   obj=db.rootAssembly.instances[nm]
   n=np.array([nd.label for nd in obj.nodes]);x=np.array([nd.coordinates for nd in obj.nodes],dtype=np.float64)
   e=np.array([el.label for el in obj.elements]);c=np.array([el.connectivity for el in obj.elements])
   assert np.array_equal(n,np.arange(len(n))+1)and np.array_equal(e,np.arange(len(e))+1)
   geomdat[key+'_x']=x;geomdat[key+'_el']=c
   layout[key]=dict(components=nm,nodes=len(n),elements=len(e),type=obj.elements[0].type)
  path=dst/'mesh.npz';np.savez_compressed(str(path),**geomdat);out[path.name]=H(path)
  htab={}
  for region in st.historyRegions.values():
   for lab,c in region.historyOutputs.items():
    k=lab.split()[0]
    if k in ('CAREA','CFN2','CFS2','ALLIE','ALLSD','ALLDMD','ALLPD','ALLSE','ALLAE','ALLFD','ALLWK','ETOTAL'):
     assert k not in htab;htab[k]=np.array(c.data,dtype=float)
  assert set(['CAREA','CFN2','CFS2','ALLIE','ALLSD','ALLPD','ALLAE']).issubset(htab)
  ids=np.unique(geomdat['F_el'][1224:2304,:4].ravel())
  assert len(ids)==1296 and np.array_equal(ids,np.arange(1297,2593))
  ordered=[];mxinitial=0.
  for i,fr in enumerate(st.frames):
   a={};t=float(fr.frameValue)
   def read(code,label,contact=False,cell=False):
    keys=[k for k in fr.fieldOutputs.keys()if k.split()[0]==label]
    assert len(keys)==1,(keys,label)
    vv=fr.fieldOutputs[keys[0]]
    bb=[b for b in vv.bulkDataBlocks if b.instance and b.instance.name==ins[code]]
    assert len(bb)==1,(i,code,label,len(bb))
    b=bb[0];raw=np.array(b.data,dtype=float,copy=True)
    if cell:
     el=np.array(b.elementLabels);ip=np.array(b.integrationPoints);n=len(geomdat[code+'_el']);nq=len(el)//n
     assert np.array_equal(el,np.repeat(np.arange(n)+1,nq))and np.array_equal(ip,np.tile(np.arange(nq)+1,n)),(code,label,n,nq)
     if i==1 and label=='S':
      layout[code]['ips']=nq;layout[code]['stress_index']=[str(o)for o in vv.componentLabels]
      try:layout[code]['local_axes']=bool(len(b.localCoordSystem))
      except Exception:layout[code]['local_axes']=False
    else:
     labels=np.asarray(b.nodeLabels)
     targets=ids if contact else np.arange(len(geomdat[code+'_x']))+1
     order=np.argsort(labels);ix=order[np.searchsorted(labels[order],targets)]
     assert np.array_equal(labels[ix],targets)
     raw=raw[ix]
    raw[np.abs(raw)>1e24]=np.nan
    return raw
   if not i:
    g=read('F','COPEN',True).ravel();assert np.all(np.isfinite(g))
    mxinitial=float(abs(g).max())
    print(tag,'initial max abs gap/m',mxinitial,flush=True)
    continue
   for name in ['COPEN','CPRESS','CNORMF','CSHEARF','CSLIP1','CSLIP2','CSTATUS']:
    a[name]=read('F',name,True).squeeze()
   for key in ins:
    a[key+'_U']=read(key,'U')
    a[key+'_S']=read(key,'S',cell=True)
    if key in ('F','S'):
     a[key+'_PEEQ']=read(key,'PEEQ',cell=True).ravel()
   a['T_RF']=read('T','RF');a['contact_ids']=ids
   rec=dict(case=tag,frame=i,step_time=t,increment=fr.incrementNumber)
   for k,q in sorted(htab.items()):
    j=np.argmin(abs(q[:,0]-t));assert abs(q[j,0]-t)<1e-5;rec[k]=q[j,1]
   rec['max_gap_mm']=float(np.nanmax(a['COPEN']))*1000
   rec['peak_PEEQ']=float(np.max(a['F_PEEQ']))
   path=dst/('f%03d.npz'%i)
   np.savez_compressed(str(path),**{key:arr if key=='contact_ids'else arr.astype(np.float32)for key,arr in a.items()})
   out[path.name]=H(path);hist.append(rec)
  records(dst/'history.csv',hist);out['history.csv']=H(dst/'history.csv')
  print(tag,len(hist),hist[-1]['max_gap_mm'],hist[-1]['peak_PEEQ'],layout,flush=True)
 finally:db.close()
 assert H(odb)==h
 (dst/'check.json').write_text(json.dumps(dict(tag=tag,input_sha256=geom['sha256'],odb=h,step='PT_BALANCE',frames_after_zero=len(hist),initial_max_abs_gap_m=mxinitial,layout=layout,data=out),indent=2)+'\n')
if __name__=='__main__':main()