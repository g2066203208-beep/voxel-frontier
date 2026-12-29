from pathlib import Path as P
import re,hashlib,zipfile,json,shutil
H=P(__file__).resolve().parent
m={}
for k in ('R4','I4','I2','E7','WE7'):
 s=['extraction.json'] if k in ('E7','WE7') else ['case.json','dc.json','cont.json','dc_review.json','cont_review.json','restart.inp','dc.dat','cont.dat','dc.msg','cont.msg','dc.log','cont.log','cont.sta','extraction.json']
 with zipfile.ZipFile(H/(k+'_native.zip'),'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for f in s:
   p=H/k/f
   raw=p.read_bytes()
   clean=re.sub(br'(?im)^.*(?:DESKTOP-|For use by |licenses remain|FLEXNET SERVER|COMPUTER NAME|MACHINE NAME).*(?=\n|$)',b'[Host or licensing metadata omitted]',raw)
   clean=re.sub(br'(?i)([A-Z]:\\Users\\)[^\\\r\n]+',br'\1[local]',clean)
   if clean!=raw and f.endswith('.inp'):raise ValueError(f)
   z.writestr(k+'/'+f,clean)
   m[k+'/'+f]=dict(local_sha256=hashlib.sha256(raw).hexdigest(),archive_sha256=hashlib.sha256(clean).hexdigest(),metadata_redacted=raw!=clean)
  z.writestr(k+'/hashes.json',json.dumps({p:r for p,r in m.items() if p.startswith(k+'/')},indent=2))
 print(k,(H/(k+'_native.zip')).stat().st_size)
 with zipfile.ZipFile(H/(k+'_native.zip')) as zp:assert zp.testzip() is None
shutil.copyfile(H.parent/'phase1_final_20261227/finish_20261228/speed_check/joint.csv',H/'wind5.csv')
