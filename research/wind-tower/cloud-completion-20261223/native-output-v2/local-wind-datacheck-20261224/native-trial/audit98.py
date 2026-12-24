import csv,hashlib,json,re,zipfile
from pathlib import Path
rows=[]
with zipfile.ZipFile('dc98.zip','w',8) as z:
 for q in csv.DictReader(open('queue98.csv',encoding='utf-8-sig')):
  m=q['model'];k=q['case_id']+'_'+m;stat=q['kind']=='static'
  p=Path('static/inputs/'+m+'_DC' if stat else 'jobs/'+k)
  j=m+'_CHECK' if stat else 'run_dc'
  inp=m+'_EWM_STATIC.inp' if stat else 'run.inp'
  receipt='DATA_CHECK_RECEIPT.json' if stat else 'native.json'
  if not (p/receipt).exists():continue
  r=json.loads((p/receipt).read_text(encoding='utf-8-sig'))
  sha=r.get('input_sha256',r.get('sha'))
  assert sha==q['expected_deck_sha256']
  logs=[]
  for f in [j+'.dat',j+'.msg','console.log' if stat else 'datacheck_console.log',receipt]+([] if stat else ['warnings.txt','datacheck_receipt.json']):
   z.write(p/f,k+'/'+f)
   if f.endswith(('.dat','.msg','.log')):
    b=(p/f).read_bytes();logs.append(b.decode('utf-16' if b.startswith(b'\xff\xfe') else 'utf8','replace'))
  s='\n'.join(logs)
  assert 'Abaqus JOB '+j+' COMPLETED' in s and 'Abaqus 2025' in s
  nw=len(re.findall(r'(?im)^\s*\*\*\*WARNING',s));ne=len(re.findall(r'(?im)^\s*\*\*ERROR|Abaqus Error:',s))
  rows.append([k,q['analysis_cases'],2025,inp,sha,j,r.get('seconds','NA'),ne,nw,'DC_COMPLETED_REVIEW_REQUIRED'])
with open('dc98.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow('case,count,abaqus,input,sha256,job,dc_workflow_seconds,errors,warnings,state'.split(','));w.writerows(rows)
print(len(rows),sum(int(r[1]) for r in rows),set(tuple(r[-3:-1]) for r in rows),Path('dc98.zip').stat().st_size)

