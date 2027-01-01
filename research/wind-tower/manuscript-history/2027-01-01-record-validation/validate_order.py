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
 assert case in ('UA9','UB9')
 d=P('RA9'if case=='UA9'else 'RB9')
 assert sha(P(info['source'])/'run.inp')==info['parent_sha256']
 assert info['max_distance_m']<=info['tolerance_m'] and info['restored_header']==info['original_header']
 assert sha(p/'run.inp')==info['new_sha256']
 k=lambda i:p/(j+'.'+i)
 orig=read(d/(j+'.dat'));dat=read(k('dat'));msg=read(k('msg'));log=read(k('log'))
 rec=json.loads(read(k('exec.json')))
 err=[l.strip() for s in [dat,msg,log] for l in s.splitlines() if '***ERROR' in l.upper() or 'EXITED WITH ERRORS' in l.upper()]
 src=warnings(orig);w=warnings(dat)
 passed=rec['rc']==0 and rec['input']==info['new_sha256'] and not err and not warnings(msg) and ('Abaqus JOB '+j+' COMPLETED' in log) and 'Abaqus 2025' in log
 modal=[l for l in src if 'modal dynamics step 4 is taking its velocity' in l];assert len(modal)==1
 expected=[x for x in src if 'modal dynamics step 5 is taking its velocity'not in x and 'modal dynamics step 6 is taking its velocity' not in x and not ('ASSEMBLY_CSEG_31-1_SURF_TOP' in x and 'MESH DENSITY' in x)]
 assert len(expected)==11
 assert not any(s0 in dat.upper() for s0 in ['WARNNODEMISSM','NOT BEEN TIED','UNCONNECTED REGIONS','WILL NOT BE TIED','ZERO PIVOT','NUMERICAL SINGULARITY'])
 ok=norm(w)==norm(expected) and len(w)==int(re.findall(r'WITH\s+(\d+)\s+WARNING MESSAGES ON THE DAT FILE',dat)[-1])
 proof=dict(native=rec,version='Abaqus 2025',deck=info['new_sha256'],DAT_warnings=len(w),warning_text=w,expected_remaining_warnings=ok,MSG_warnings=warnings(msg),errors=err,dat_wall_seconds=int(re.findall(r'WALLCLOCK TIME \(SEC\)\s*=\s*(\d+)',dat)[-1]))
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
  target={i:n for i,n in enumerate(info['increments'].values(),4)}
  assert inc==target,(inc,target)
  proof.update(dynamic_increments=inc,analysis_errors=0,analysis_warnings=0,odb_bytes=k('odb').stat().st_size)
 proof.update(dat_sta_markers=flag,log_marker='Abaqus JOB '+j+' COMPLETED' in log,sha256={i:sha(k(i)) for i in files},passed=bool(passed and flag and ok and not k('lck').exists() and k('odb').stat().st_size>0))
 f=P(case+'_'+j+'.json');out=json.dumps(proof,indent=2,ensure_ascii=False)+'\n'
 if f.exists():assert read(f)==out
 elif proof['passed']:f.write_text(out,encoding='utf-8')
 print(case,j,'native markers',flag,'warnings',len(w),'match',ok,'errors',err,'seconds',rec['seconds'],'passed',proof['passed'])
 if not ok:print(set(norm(expected))^set(norm(w)))
 assert proof['passed']
if __name__=='__main__':validate(P(sys.argv[1]).resolve(),sys.argv[2],sys.argv[3])
