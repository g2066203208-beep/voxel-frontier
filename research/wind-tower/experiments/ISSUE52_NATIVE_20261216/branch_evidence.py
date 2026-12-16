"""Append new evidence to the existing research branch using GitHub's Git database API."""
import subprocess,json,base64,tempfile,os,sys,hashlib
from pathlib import Path
repo='repos/g2066203208-beep/voxel-frontier/'; branch='research/advisor-highwind-prep-20261215'; prefix='research/wind-tower/experiments/ISSUE52_NATIVE_20261216'; stage=Path(sys.argv[1]); title=sys.argv[2]
def api(path,data=None,method=None):
    args=['gh','api',repo+path]; raw=None
    if data is not None:
        args+=['-X',method or 'POST','--input','-'];raw=json.dumps(data).encode()
    p=subprocess.run(args,input=raw,stdout=subprocess.PIPE,check=True);return json.loads(p.stdout)
head=api('git/ref/heads/'+branch)['object']['sha']; tree=api('git/commits/'+head)['tree']['sha']; entries=[]
for f in sorted(p for p in stage.rglob('*') if p.is_file()):
    b=f.read_bytes();path=prefix+'/'+f.relative_to(stage).as_posix();sha=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
    if f.suffix in ['.png','.zip','.gz']:
        r=api('git/blobs',{'encoding':'base64','content':base64.b64encode(b).decode()});assert r['sha']==sha;entry={'sha':sha}
    else: entry={'content':b.decode('utf-8')}
    entries.append(dict(path=path,mode='100644',type='blob',**entry))
t=api('git/trees',{'base_tree':tree,'tree':entries})['sha'];commit=api('git/commits',{'message':title,'tree':t,'parents':[head]})['sha'];api('git/refs/heads/'+branch,{'sha':commit,'force':False},'PATCH');assert api('git/ref/heads/'+branch)['object']['sha']==commit
print(commit)
