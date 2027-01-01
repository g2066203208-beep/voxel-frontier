"""Keep the actual stop reason and complete warning text, masking local identifiers only."""
from pathlib import Path as P
import bundle as z,zipfile,csv,hashlib,re,json
p=P('RB606')
with zipfile.ZipFile('records/diagnostic_logs.zip','w')as pack:
 refs={}
 for k in ('check.log','check.dat','check.msg','run.dat','run.msg','run.sta','run.log','run.exec.json','approved.json','diagnostic_stop.txt','stop_cmd.log'):
  d=(p/k).read_bytes();s=z.clean(d)
  s=re.sub(rb'(?i)(Terminate request received from ).+? on ',rb'\1[operator] on ',s)
  s=re.sub(rb'(?i)\[local machine or path\].*?([^\n]*)',b'[local machine or path]',s)if k!='run.exec.json'else s
  if k=='run.exec.json':
   j=json.loads(d.decode('utf-8-sig'));s=json.dumps(j,indent=2).encode('utf8')
  assert not re.search(rb'(?i)\bdesktop-[a-z0-9]{4,}|\bteam-\w+|\bRE[M]E\b|[\\/]Users[\\/]',s)
  if k=='run.msg':
   assert b'Process terminated by external request' in s
   assert b'337  WARNING MESSAGES DURING ANALYSIS'in s and b'151  ANALYSIS WARNINGS ARE NEGATIVE EIGENVALUE MESSAGES'in s
  z.put(pack,k,s)
  refs[k]={'original':z.H(d),'published':z.H(s)}
 dig=hashlib.sha256()
 with (p/'run.odb').open('rb')as stream:
  for blk in iter(lambda:stream.read(1<<20),b''):dig.update(blk)
 pth=P('distortion/RB606_accepted_229.csv')
 d=list(csv.DictReader(pth.open()));r=d[-1]
 assert int(r['accepted'])==229 and int(r['inverted_planview'])==36
 rpt=dict(case='RB606',input_sha256=z.audit.H(p/'trial.inp'),odb_sha256=dig.hexdigest(),logs=refs,driver_returned_zero=z.audit.J(p/'run.exec.json')['exit_code']==0,
         full_step_complete=False,first_unaccepted_attempt=15,last_accepted=229,step_time=float(r['step_time']),last_attempt=230,cutbacks=48,
         input_warnings=8,analysis_warnings=337,negative_eigenvalue_messages=151,errors=1,manual_stop=True,for_comparison=False)
 z.put(pack,'audit.json',json.dumps(rpt,indent=2).encode('utf-8'))
 P('diagnostics/receipt.json').write_text(json.dumps(rpt,indent=2)+'\n')
with zipfile.ZipFile('records/diagnostic_logs.zip')as a:assert a.testzip()==None
print('Unfinished diagnostic retained',rpt['odb_sha256'][:10],rpt['step_time'])
with zipfile.ZipFile('records/native_views.zip','w')as zf:
 for prefix,tags in [('native',['REF','R60','B60','RB60','M4','REF6','R606','M6']),('detail',['RB606','R606','RB60','M4','M6'])]:
  for tag in tags:
   d=P(prefix)/tag
   assert len(list(d.glob('*.png')))==(8 if prefix=='native'else 5 if tag=='RB606'else 2)
   for f in sorted(d.iterdir()):
    if f.suffix not in ('.json','.png'):continue
    if f.suffix=='.png':assert f.read_bytes().startswith(b'\x89PNG')
    z.put(zf,f.as_posix(),f.read_bytes())
with zipfile.ZipFile('records/native_views.zip')as a:assert not a.testzip();print(len([k for k in a.namelist()if k.endswith('.png')]),'original PNGs')
