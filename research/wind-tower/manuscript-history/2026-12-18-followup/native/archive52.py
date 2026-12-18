from pathlib import Path as P
import zipfile,subprocess,requests,json,hashlib,sys,time,os
repo="g2066203208-beep/voxel-frontier"
api="https://api.github.com/repos/"+repo+"/releases/"
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def auth():
 if os.getenv("GH_TOKEN"):return os.environ["GH_TOKEN"]
 v=subprocess.check_output(['git','credential','fill'],input=b'protocol=https\nhost=github.com\n\n',env=dict(os.environ,GCM_INTERACTIVE='Never',GIT_TERMINAL_PROMPT='0'))
 return next(x.split(b'=',1)[1].decode() for x in v.splitlines() if x.startswith(b'password='))
def archive(tag,dirs):
 name='A52_followup_'+tag+'_20261218.zip';p=P(name);r=P('results')/(tag+'_release.json')
 if not p.exists():
  ff=sorted(f for d in dirs for f in P(d).iterdir() if f.suffix in ['.inp','.dat','.msg','.log','.sta','.json','.odb'] and f.name!='check.odb')
  assert all((P(d)/'run.inp') in ff and (P(d)/'run.odb') in ff and not (P(d)/'run.lck').exists() for d in dirs)
  with zipfile.ZipFile(p,'x',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
   for f in ff:z.write(f,f.as_posix())
   z.writestr('SHA256.txt',''.join(sha(f)+'  '+f.as_posix()+'\n' for f in ff))
 assert zipfile.ZipFile(p).testzip() is None
 h=sha(p);print(p,p.stat().st_size,h,flush=True)
 headers={'Authorization':'Bearer '+auth()}
 for t in range(6):
  try:
   a=requests.get(api+'484239687',headers=headers,timeout=40);a.raise_for_status();d=a.json();assert d['draft'] and d['tag_name']=='windtower-advisor-native-20261216'
   asset=next((x for x in d['assets'] if x['name']==name),None)
   if not asset:
    with p.open('rb') as f:
     post=requests.post(d['upload_url'].split('{')[0],params={'name':name},headers={**headers,'Content-Type':'application/zip'},data=f,timeout=220)
     print('upload',post.status_code,flush=True);post.raise_for_status();asset=post.json()
   assert asset['size']==p.stat().st_size and asset['state']=='uploaded' and asset['digest']=='sha256:'+h
   print('asset',asset['id'],flush=True)
   meta=dict(id=asset['id'],name=name,size=asset['size'],sha256=h,cases=dirs,release=d['id'],verified_download=False)
   r.write_text(json.dumps(meta,indent=2))
   tmp=p.with_suffix('.read')
   with requests.get(api+'assets/'+str(asset['id']),headers={**headers,'Accept':'application/octet-stream'},stream=True,timeout=95) as q:
    q.raise_for_status()
    with tmp.open('wb') as f:
     for block in q.iter_content(1<<18):f.write(block)
   assert sha(tmp)==h
   with zipfile.ZipFile(tmp) as z:
    assert z.testzip() is None
    members={}
    for line in z.read('SHA256.txt').decode().splitlines():
     digest,file=line.split('  ',1)
     assert sha(file)==digest==hashlib.sha256(z.read(file)).hexdigest()
     members[file]=digest
   meta.update(verified_download=True,member_sha256=members)
   r.write_text(json.dumps(meta,indent=2));print('verified',len(members));return
  except requests.RequestException as exc:print('retry',type(exc).__name__,flush=True);time.sleep(t*2+2)
 raise RuntimeError('failed to verify asset')
if __name__=='__main__':archive(sys.argv[1],sys.argv[2:])
