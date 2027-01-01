"""Create small portable research records. No submission. Original files stay untouched.
python bundle.py four REF R60 B60 RB60
python bundle.py matched REF6 R606 M4 M6
python bundle.py grid GR GB G0 GM
Set REFERENCE4 and REFERENCE6 to the two previous job folders to include their redacted logs.
"""
import json,zipfile,os,gzip,io,csv,sys,re,hashlib
from pathlib import Path as P
import numpy as np
import audit
def H(d):return hashlib.sha256(d).hexdigest()
def clean(d):
 enc='utf-16'if d[:2]==b'\xff\xfe' else 'utf-8'
 s=d.decode(enc,errors='replace')
 s=re.sub('(?im)^.*(For use by .*under license|Flexnet server|licenses remain available|^.*On machine |^.*Your site id is|Abaqus/Standard until|license manager checked out).*$', '[site or license information omitted]',s)
 s=re.sub(r'(?i)DESKTOP-[\w-]+|(?:[CD]:[\\/](?:Users|WT52|temp)[\\/][^\r\n]*)','[local machine or path]',s)
 assert not re.search(r'(?i)(DESKTOP-|TEAM-|[\\/]profiles[\\/]|[\\/]home[\\/]|[\\/]Users[\\/])',s)
 assert audit.warns(s)==audit.warns(d.decode(enc,errors='replace'))
 return s.encode('utf8')
def put(z,name,d):
 k=zipfile.ZipInfo(name,(2027,1,1,0,0,0));k.compress_type=zipfile.ZIP_DEFLATED;z.writestr(k,d,compresslevel=7)
def archive(lab,tags):
 dest=P('records');dest.mkdir(exist_ok=True)
 logs=dest/(lab+'_logs.zip');dset=dest/(lab+'_fields.zip');index=[];tables=dest/(lab+'_contact.csv.gz')
 with zipfile.ZipFile(logs,'w')as z,zipfile.ZipFile(dset,'w')as fields,tables.open('wb')as tf,gzip.GzipFile(filename='',mode='wb',fileobj=tf,mtime=0,compresslevel=7)as gz,io.TextIOWrapper(gz,encoding='ascii',newline='')as strm:
  cw=csv.writer(strm,lineterminator='\n');cw.writerow(['model','increment','node','COPEN_m','CPRESS_Pa','CNORMF2_N','CSHEARF2_N','U2_m'])
  total=0
  for tag in tags:
   x=P('extract')/tag;cr=audit.J(x/'check.json')
   where=P(os.getenv({'REF':'REFERENCE4','REF6':'REFERENCE6'}.get(tag,'WT_NATIVE_ABAQUS_DIR_'+tag),tag))
   assert audit.H(where/'trial.inp')==cr['input_sha256']
   n=int(cr['frames_after_zero']);total+=n
   hr=list(csv.DictReader((x/'history.csv').open()))
   assert n==len(hr)and n>0 and abs(float(hr[-1]['step_time'])-1)<1e-7
   for src in ['check.json','history.csv','mesh.npz','f%03d.npz'%n]:
    d=(x/src).read_bytes()
    if src!='check.json':assert H(d)==cr['data'][src]
    put(fields,tag+'/'+src,d)
   for src in ['check.json','history.csv']:put(z,tag+'/extract/'+src,(x/src).read_bytes())
   if tag not in ('REF','REF6'):
    for src in ['approved.json','solver.json','check.exec.json','run.exec.json']:
     d=(where/src).read_bytes()
     js=json.loads(d.decode('utf-8-sig'))
     assert js.get('hash',js.get('sha256'))==cr['input_sha256']
     put(z,tag+'/'+src,json.dumps(js,indent=2).encode('utf8'))
   for pat in ['check.dat','check.msg','check.log','run.dat','run.msg','run.log','run.sta']:
    f=where/pat
    if not f.exists()and tag in ('REF','REF6')and pat.startswith('check.'):continue
    d=f.read_bytes();s=clean(d);put(z,tag+'/'+pat,s)
    index.append(dict(model=tag,log=pat,source_sha256=H(d),distributed_sha256=H(s),bytes_original=len(d),bytes_upload=len(s)))
   for j in range(1,n+1):
    f=x/('f%03d.npz'%j);assert audit.H(f)==cr['data'][f.name]
    with np.load(f)as q:
     ii=q['contact_ids'];arr=np.column_stack((q['COPEN'],q['CPRESS'],q['CNORMF'][:,1],q['CSHEARF'][:,1],q['F_U'][ii-1,1]))
     assert arr.shape==(1296,5)and np.isfinite(arr).all()
     for i,a in zip(ii,arr):cw.writerow([tag,j,int(i),*['%.9g'%v for v in a]])
  put(z,'hashes.json',json.dumps(index,indent=2).encode())
 for path in [logs,dset]:
  with zipfile.ZipFile(path)as a:assert a.testzip()is None
 with gzip.open(tables)as f:assert sum(1 for _ in f)==total*1296+1
 for p in [logs,dset,tables]:print(p,p.stat().st_size,audit.H(p)[:12])
if __name__=='__main__':archive(sys.argv[1],sys.argv[2:])