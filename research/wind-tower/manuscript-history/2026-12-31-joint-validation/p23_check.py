# -*- coding: utf-8 -*-
"""Run in an empty output folder: abaqus python p23_check.py path/to/FE21.
Opens a verified temporary copy of one archived ODB at a time, read only.
Gravity tensor order and unit are taken from the archived extraction and
checked against the whole and outer reference envelope at EACH retained frame.
No analysis job, temporary copies never replace the originals.
"""
import os,sys,hashlib,zipfile,tempfile,csv,json,shutil,math,time
from pathlib import Path
import numpy as np
from odbAccess import openOdb
root=Path(sys.argv[1]).resolve()
arc=root/'ODB_Archive_20261226'
out=Path.cwd()
receipts={r['case']:r for r in map(json.loads,(arc/'receipts.jsonl').read_text(encoding='utf-8-sig').splitlines())}
steps={'A':['C19','W19','C09','W09','E07'],'B':['C24','C15','W24','W15'],'R':['C11']}
names=['S11','S22','S33','S12','S13','S23']
name='FLANGE_SOLID-1'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for q in iter(lambda:f.read(4194304),b''):h.update(q)
 return h.hexdigest()
def save(p,data):
 with p.open('w',newline='',encoding='utf8') as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
def ref(k,c):
 p=root/k/'post'/(c+'_frames.csv')
 with p.open(encoding='utf-8-sig')as f: a=[i for i in csv.DictReader(f) if float(i['t_s']) >= (0 if c=='E07'else 30)]
 assert len(a)==250 and abs(float(a[-1]['t_s'])-float(a[0]['t_s'])-248.995)<.00001
 return {int(i['frame']):i for i in a}
def code(s):
 i,j=s.split('/IP');return (int(i)-1)*8+int(j)-1
def vm(x):
 a,b,c,d,e,f=x.T
 return np.sqrt(((a-b)**2+(b-c)**2+(a-c)**2)*.5+3*(d*d+e*e+f*f))
def pair_jobs(a):
 for ext in ('','120'):
  k=a+ext
  rec=receipts[k]
  if (out/('p23_'+k+'.json')).exists():
   meta=json.loads((out/('p23_'+k+'.json')).read_text(encoding='utf8'))
   assert rec['sha256']==meta['odb_sha256'] and all(sha(out/n)==h for n,h in meta['outputs'].items())
   print(k,'retained verified output',flush=True);continue
  p=root/k/'post';job=root/k
  assert b'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (job/'cont.sta').read_bytes()
  d=np.load(str(p/'gravity.npz'),allow_pickle=False)
  xyz=d['xyz'].astype(float);G=d[name].astype(float)
  assert G.shape==(55296,6)and xyz.shape==(55296,3)
  rad=np.hypot(xyz[:,0],xyz[:,2])
  outer=np.nonzero(rad>=2.35)[0];assert len(outer)==10368
  angles=np.degrees(np.arctan2(xyz[:,2],xyz[:,0]))%360
  allrows=[];tensors=[];ee=[];maxdist=[];src={}
  print('open',k,time.ctime(),flush=True)
  path=arc/('FE21_'+k+'_cont.zip')
  assert path.name==Path(rec['zip'].replace('\\','/')).name and rec['member']==k+'/cont.odb'
  assert shutil.disk_usage(out).free>rec['bytes']+1300000000
  with tempfile.TemporaryDirectory(prefix='p23_',dir=str(out))as tmp:
   odb=Path(tmp)/'working.odb'
   with zipfile.ZipFile(path)as z:
    assert z.getinfo(rec['member']).file_size==rec['bytes']
    with z.open(rec['member'])as srcfp,odb.open('xb')as dst:
     shutil.copyfileobj(srcfp,dst,4194304)
   assert sha(odb)==rec['sha256']==rec['member_sha256']
   db=openOdb(path=str(odb),readOnly=True)
   try:
    region=db.rootAssembly.instances[name];assert len(region.elements)==6912
    for c in steps[a]:
     print('step',k,c,flush=True)
     src[c]=sha(p/(c+'_frames.csv'))
     ab={b:ref(a+b,c)for b in ('','120')}
     tab=ab[ext]
     # Read response for both designs at the original as well as modified controlling frame/site.
     hot=set()
     for b in ab:
      for zone in ['plate','outer']:
       j=max(ab[b],key=lambda i:float(ab[b][i][zone+'_MPa']))
       hot.add((j,zone,code(ab[b][j][zone+'_site'])))
     count=0
     for frame in db.steps[c].frames:
      inc=frame.incrementNumber
      if inc not in tab:continue
      r=tab[inc]
      tt=float(frame.frameValue)
      assert abs(tt-float(r['t_s']))<.00001 and list(frame.fieldOutputs['S'].componentLabels)==names
      field=frame.fieldOutputs['S'].getSubset(region=region)
      assert len(field.bulkDataBlocks)==1
      bulk=field.bulkDataBlocks[0]
      assert np.array_equal(np.asarray(bulk.elementLabels,dtype=int),np.repeat(np.arange(1,6913),8))
      assert np.array_equal(np.asarray(bulk.integrationPoints,dtype=int),np.tile(np.arange(1,9),6912))
      ds=np.asarray(bulk.data,dtype=float)*1e-6
      assert ds.shape==G.shape
      st=vm(G+ds)
      assert np.all(np.isfinite(st))
      x={'model':k,'case':c,'step_inc':inc,'time_s':tt}
      for z,j in [('plate',int(st.argmax())),('outer',int(outer[st[outer].argmax()]))]:
       assert j==code(r[z+'_site']),(k,c,inc,z,j,r[z+'_site'])
       err=abs(st[j]-float(r[z+'_MPa']));ee.append(err)
       de=abs(rad[j]-float(r[z+'_r_m']));maxdist.append(de)
       assert err<.0003 and de<1.e-5,(k,c,inc,err,de)
       x[z+'_site']=r[z+'_site'];x[z+'_MPa']=float(st[j])
      allrows.append(x); count+=1
      for step,z,j in sorted(hot):
       if step!=inc:continue
       y=dict(model=k,case=c,zone=z,step_inc=inc,time_s=tt,element=j//8+1,ip=j%8+1,
         x_m=float(xyz[j,0]),y_m=float(xyz[j,1]),z_m=float(xyz[j,2]),r_m=float(rad[j]),
         atan2_zx_deg=float(angles[j]),total_MPa=float(st[j]))
       for i,key in enumerate(names):
        y['G_'+key]=float(G[j,i]);y['D_'+key]=float(ds[j,i])
       tensors.append(y)
     assert count==250,(k,c,count)
   finally:db.close()
   assert sha(odb)==rec['sha256']
  assert len(allrows)==250*len(steps[a])
  outputs={}
  for desc,rows in [('frames',allrows),('points',tensors)]:
   target=out/('p23_'+k+'_'+desc+'.csv')
   save(target,rows);outputs[target.name]=sha(target)
  record=dict(model=k,odb_sha256=rec['sha256'],source_archive=path.name,source_member=rec['member'],
      odb_bytes=rec['bytes'],read_only=True,copy_hash_after_close_verified=True,
      gravity_sha256=sha(p/'gravity.npz'),archive_frame_csv_sha256=src,outputs=outputs,
      frame_count=len(allrows),control_rows=len(tensors),ip_count_per_frame=55296,
      outer_ip_count=10368,max_abs_error_MPa=max(ee),max_abs_r_error_m=max(maxdist))
  (out/('p23_'+k+'.json')).write_text(json.dumps(record,indent=2)+'\n',encoding='utf8')
  print('verified',k,len(allrows),len(tensors),max(ee),max(maxdist),time.ctime(),flush=True)
for a in ['A','B','R']:pair_jobs(a)
