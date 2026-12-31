"""Create redacted log copies only. Original native files are never edited.
Keep hashes separately for unredacted sources and the copies included in the zip.
"""
from pathlib import Path as P
import hashlib,re,sys,json,zipfile,os
def sha(b):return hashlib.sha256(b).hexdigest()
def pack(code,job):
 d=P(code)
 dest=P(code+'_'+job+'_logs.zip')
 if dest.exists():
  with zipfile.ZipFile(dest)as z:assert not z.testzip()
  return
 rec={}
 with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=7) as z:
  for job in [job]:
   proof=json.loads(P(code+'_'+job+'.json').read_text())
   assert proof['passed']
   for ext,h in proof['sha256'].items():
    name=job+'.'+ext;raw=(d/name).read_bytes()
    assert sha(raw)==h
    if ext in ('dat','log','msg'):
     t=raw.decode('utf-16' if raw[:2]==b'\xff\xfe' else 'utf-8-sig')
     lines=[];redaction=0
     for line in t.splitlines(True):
      if len(line)>0 and re.search(r'(?i)on machine |^ *for use by |you are authorized to run|standard until|site id is|checked out \d+ tokens|licenses remain|\\Users\\|[A-Z]:\\|DESKTOP-|[A-Z]:/WT52',line):
       lines.append('[machine or license line omitted]\n');redaction+=1
      else:lines.append(line)
     r=''.join(lines).encode()
    else:r=raw;redaction=0
    assert not re.search(rb'(?i)\\Users\\|[A-Z]:\\|DESKTOP-|[A-Z]:/WT52|Supplied by|FLEXnet server',r)
    z.writestr(name,r);rec[name]=dict(original_sha256=h,archived_sha256=sha(r),machine_or_license_lines=redaction)
  z.writestr('contents.json',json.dumps(rec,indent=2)+'\n')
 with zipfile.ZipFile(dest)as z:assert z.testzip() is None
 print(dest,dest.stat().st_size,sha(dest.read_bytes()))
if __name__=='__main__':
 for code in sys.argv[2:]:pack(code,sys.argv[1])
