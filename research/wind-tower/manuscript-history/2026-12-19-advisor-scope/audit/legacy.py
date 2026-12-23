from pathlib import Path as P
import zipfile,hashlib,csv,json
z=P('allhist.zip')
assert hashlib.sha256(z.read_bytes()).hexdigest()=='b3b87179cdfd2897c665442a714d552e19b58df6787e78951e71992dc8c09dc6'
data=zipfile.ZipFile(z); assert data.testzip() is None
print(data.read('text-corpus-index.json')[:340])
keys=['Abaqus','OpenFAST','TurbSim','预压','预应力','模态','振型','接缝','法兰','疲劳','地震','组合','未收敛','未完成','白皮书','导师']
with open('science/historical_text.csv','w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['archive_id','bytes','sha256','git_identity_matches',*keys])
 for p in sorted(v for v in data.namelist() if v.startswith('blobs/')):
  b=data.read(p);v=b.decode('utf8','replace').lower();w.writerow([P(p).stem,len(b),hashlib.sha256(b).hexdigest(),P(p).stem==hashlib.sha1(('blob %d\0'%len(b)).encode()+b).hexdigest(),*(v.count(k.lower()) for k in keys)])
  if '0.13717' in v and '0.1361' in v:
   a=v.index('0.13717');print(p,v[max(a-22,0):a+25])

