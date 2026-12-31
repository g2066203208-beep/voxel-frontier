"""Native evidence gate. Never treats a return code as analysis evidence."""
import re,sys,json,hashlib
from pathlib import Path as P
def sha(f):
 h=hashlib.sha256()
 with f.open('rb') as s:
  for b in iter(lambda:s.read(4<<20),b''):h.update(b)
 return h.hexdigest()
def read(f):
 a=f.read_bytes()
 return a.decode('utf-16' if a.startswith(b'\xff\xfe') else 'utf-8-sig',errors='replace').replace('\r\n','\n')
def warnings(x):
 rows=[]
 for l in x.splitlines():
  if l.strip().startswith('***WARNING:'):
   rows.append(l.strip());more=True
  elif rows and more:
   if l.startswith('             ') and l.strip():rows[-1]+=' '+l.strip()
   else:more=False
 return [' '.join(v.split()) for v in rows]
def norm(rows):return [re.sub(r'line \d+:','line N:',v) for v in rows]
def validate(root,case,j):
 assert __debug__ and j in ['run_dc','run']
 p=P(case);info=json.loads(read(P(case+'_input.json')))
 d=root/'I8R'/'NEW21_pilot_20261226'/info['source']
 assert sha(d/'run.inp')==info['old_sha256']
 assert sha(p/'run.inp')==info['new_sha256']
 k=lambda i:p/(j+'.'+i)
 orig=read(d/(j+'.dat'));dat=read(k('dat'));msg=read(k('msg'));log=read(k('log'))
 except_log=(case=='G624' and j=='run_dc' and not k('exec.json').exists())
 if except_log:
  # Windows PowerShell 5 treated the licence checkout on stderr as a terminating error.
  # Allow only this documented deck and check independent native DAT and MSG end markers.
  assert info['new_sha256']=='f3377d2fdbdf318815686165aca04c88c762294c67db5e356d4248083a9d7cb3'
  assert 'ANALYSIS DATACHECK COMPLETE' in dat and 'JOB TIME SUMMARY' in msg and 'Abaqus JOB run_dc' in log
  assert k('odb').stat().st_size>0 and not k('lck').exists()
  rec=dict(case=case,job=j,input=info['new_sha256'],rc=None,seconds=None,wrapper_rc=1,console_truncated=True,reason='Windows PowerShell 5 NativeCommandError on licence checkout to stderr. No second Data Check.',command='abaqus job=run_dc input=run.inp cpus=4 memory=3200mb scratch=./scratch interactive datacheck')
 else:rec=json.loads(read(k('exec.json')))
 err=[l.strip() for s in [dat,msg,log] for l in s.splitlines() if '***ERROR' in l.upper() or 'EXITED WITH ERRORS' in l.upper()]
 src=warnings(orig);w=warnings(dat)
 passed=(except_log or rec['rc']==0) and rec['input']==info['new_sha256'] and not err and not warnings(msg) and (except_log or 'Abaqus JOB '+j+' COMPLETED' in log) and 'Abaqus 2025' in log
 ok=norm(w)==norm(src) and len(w)==int(re.findall(r'WITH\s+(\d+)\s+WARNING MESSAGES ON THE DAT FILE',dat)[-1])
 proof=dict(native=rec,version='Abaqus 2025',deck=info['new_sha256'],DAT_warnings=len(w),warning_text=w,matching_baseline=ok,MSG_warnings=warnings(msg),errors=err,dat_wall_seconds=int(re.findall(r'WALLCLOCK TIME \(SEC\)\s*=\s*(\d+)',dat)[-1]))
 files=['dat','msg','log']
 if j=='run_dc':
  flag='ANALYSIS DATACHECK COMPLETE' in dat
 else:
  sta=read(k('sta'));files.append('sta')
  flag='ANALYSIS COMPLETE' in dat and 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in sta and 'DATACHECK' not in dat[-300:]
  assert re.search(r'^\s*0\s+ERROR MESSAGES',msg,re.M) and re.search(r'^\s*0\s+WARNING MESSAGES DURING ANALYSIS',msg,re.M)
  inc={}
  for line in sta.splitlines():
   a=line.split()
   if len(a)>3 and a[0].isdigit() and a[1].isdigit() and int(a[0])>=4:inc[int(a[0])]=int(a[1])
  target={i:(20999 if n.startswith('E_') else 26999) for i,n in enumerate(info['steps'][3:],4)}
  assert inc==target,(inc,target)
  proof.update(dynamic_increments=inc,analysis_errors=0,analysis_warnings=0,odb_bytes=k('odb').stat().st_size)
 proof.update(dat_sta_markers=flag,log_marker='Abaqus JOB '+j+' COMPLETED' in log,sha256={i:sha(k(i)) for i in files},passed=bool(passed and flag and ok))
 f=P(case+'_'+j+'.json');out=json.dumps(proof,indent=2,ensure_ascii=False)+'\n'
 if f.exists():assert read(f)==out
 else:f.write_text(out,encoding='utf-8')
 print(case,j,'native markers',flag,'warnings',len(w),'match',ok,'errors',err,'seconds',rec['seconds'],'passed',proof['passed'])
 if not ok:print(set(norm(src))^set(norm(w)))
 assert proof['passed']
if __name__=='__main__':validate(P(sys.argv[1]).resolve(),sys.argv[2],sys.argv[3])
