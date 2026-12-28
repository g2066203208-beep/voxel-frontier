from pathlib import Path as P
import json,csv,zipfile,hashlib,re,datetime
wd=P.cwd().resolve()
assert __debug__ and wd.drive.upper()=='D:'
def digest(p):
 with p.open('rb')as f:
  s=hashlib.sha256()
  for b in iter(lambda:f.read(1024*1024),b''):s.update(b)
  return s.hexdigest()
def r(p):return p.read_text('utf-8-sig',errors='replace')
def js(p):return json.loads(r(p))
def grab(text):
 return [' '.join(re.sub('line [0-9]+:','line N:',x).split()) for x in re.findall(r'(?m)^ *\*\*\*WARNING:[^\r\n]*(?:\n {10,}(?! *\*)\S[^\n]*)*',text)]
base=wd.parents[1]/'stage1_synthesis_20261226'
u=js(wd/'inputs.json')
assert digest(base/'run.inp')==u['reference_sha256']
warn=grab(r(base/'run_dc.dat'));assert len(warn)==12
assert len(u['jobs'])==4
tab=[];files=[]
for row in u['jobs']:
 p=wd/row['job'];rec=js(p/'dc_receipt.json')
 assert row['sha256']==rec['input_sha256']==digest(p/'run.inp')
 assert not (p/'run_dc.lck').exists()and not (p/'run.sta').exists()
 a,b,c=map(lambda name:r(p/name),['run_dc.dat','run_dc.msg','dc.log'])
 assert all(t in a for t in ['ANALYSIS DATACHECK COMPLETE','12 WARNING MESSAGES ON THE DAT FILE'])
 assert 'Abaqus JOB run_dc COMPLETED'in c and 'Abaqus 2025'in c and 'A N A L Y S I S    D A T A C H E C K' in b
 assert not re.search(r'(?im)^\s*\*\*\*ERROR|FATAL ERRORS|exited with errors',a+b+c)
 assert warn==grab(a)and len(rec['warnings'])==12
 assert len([x for x in rec['warnings']if 'TIE PAIR'in x])==5
 t=[datetime.datetime.strptime(line,'%m/%d/%Y %I:%M:%S %p')for line in c.splitlines()if re.fullmatch(r'\d+/\d+/\d+ \d+:\d+:\d+ [AP]M',line)]
 tab.append(dict(case=p.name,E_GPa=row['E_Pa']/1e9,version=rec['abaqus'],sha256=row['sha256'],datacheck='ANALYSIS DATACHECK COMPLETE',console='Abaqus JOB run_dc COMPLETED',dat_s=rec['wall_seconds'],log_begin_to_end_s=(t[-1]-t[0]).total_seconds()if len(t)>=2 else '',errors=0,warnings=12,changed_warning_blocks=0,solution='NOT_RUN',command=rec['cmd']))
 files.extend([p/x for x in ['dc.log','run_dc.dat','run_dc.msg','dc_receipt.json']])
with open('native.csv','x',encoding='utf-8-sig',newline='')as f:
 w=csv.DictWriter(f,fieldnames=list(tab[0]));w.writeheader();w.writerows(tab)
with zipfile.ZipFile('logs.zip','x',compression=zipfile.ZIP_DEFLATED)as z:
 for x in files:z.write(x,x.relative_to(wd).as_posix())
with zipfile.ZipFile('logs.zip')as z:
 assert not z.testzip()
 for x in files:assert hashlib.sha256(z.read(x.relative_to(wd).as_posix())).hexdigest()==digest(x)
print([(d['case'],d['dat_s'],d['log_begin_to_end_s'])for d in tab],digest(P('logs.zip')))
