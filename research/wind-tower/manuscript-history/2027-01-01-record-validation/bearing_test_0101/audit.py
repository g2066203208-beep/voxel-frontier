"""Require solver markers and an exact warning transcript match for the controlled cases."""
from pathlib import Path as P
import re,json,sys,hashlib
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def J(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def text(p):
 b=p.read_bytes()
 return b.decode('utf16'if b.startswith(b'\xff\xfe')else 'utf8',errors='replace')
def warns(s):
 lines=s.splitlines();out=[]
 for j,l in enumerate(lines):
  if '***WARNING:'in l:
   acc=[l.strip()]
   for a in lines[j+1:]:
    if not a.startswith('            ')or not a.strip():break
    acc.append(a.strip())
   out.append(' '.join(acc))
 return out
def audit(tag,job):
 p=P(tag)
 data=J(p/(job+'.exec.json'))
 assert data['case']==tag and data['phase']==job and data['exit_code']==0
 assert not (p/(job+'.lck')).exists()
 get=lambda k:text(p/(job+'.'+k))
 dat=get('dat');msg=get('msg');log=get('log')
 assert data['sha256']==H(p/'trial.inp')==J(P('geometry_interior.json' if tag in ('IR','IB')else 'geometry_tangent.json' if tag in ('ZR','ZB')else 'geometry_grid.json' if tag in ('GR','GB','G0','GM','ZR','ZB','IR','IB')else 'geometry_matched.json' if tag in ('M4','M6') else 'geometry.json'))[tag]['sha256']
 assert ('Abaqus JOB '+job+' COMPLETED')in log and 'Abaqus 2025' in log
 assert 'End Analysis Input File Processor'in log and 'End Abaqus/Standard Analysis' in log
 assert 'JOB TIME SUMMARY'in msg and 'JOB TIME SUMMARY' in dat
 assert all('***ERROR'not in a and '***FATAL'not in a for a in (log,dat,msg))
 ws=warns(dat);orig=J(P('original_warnings.json'))
 if tag in ('GR','GB','G0','GM','ZR','ZB','IR','IB'):
  # Compare warning text with the original input, allowing only the renumbered input line for *ROTARYINERTIA.
  def clean(q):return [re.sub(r'(?<=trial.inp", line )\d+', 'LINENO',x)for x in q]
  assert clean(ws)==clean(orig),(ws,orig)
  (p/'warnings.json').write_text(json.dumps(ws,indent=2)+'\n')
  orig=ws
 assert len(ws)==8 and ws==orig and '8 WARNING MESSAGES ON THE DAT FILE'in dat,(ws,orig)
 assert not warns(msg)
 report=dict(case=tag,phase=job,hash=data['sha256'],dat=H(p/(job+'.dat')),msg=H(p/(job+'.msg')),console=H(p/(job+'.log')),version='Abaqus 2025',pre_warnings=len(ws),warning_transcript=tag+'/warnings.json' if tag in ('GR','GB','G0','GM','ZR','ZB','IR','IB')else 'original_warnings.json',errors=0,seconds=data['seconds'],end=data['end'],start=data['start'],command=data['command'],completed=True)
 if job=='check':
  assert 'ANALYSIS DATACHECK COMPLETE' in dat and 'Begin Abaqus/Standard Datacheck'in log
  report.update(approved=True,scope='prestress diagnostic only, upper tie density retained for comparison')
  name='approved.json'
 else:
  assert 'THE ANALYSIS HAS BEEN COMPLETED'in dat and 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY'in get('sta')
  n=int(re.search(r'TOTAL OF\s+(\d+)\s+INCREMENTS',msg)[1])
  for s in ['WARNING MESSAGES DURING ANALYSIS','ERROR MESSAGES','ANALYSIS WARNINGS ARE NEGATIVE EIGENVALUE MESSAGES']:
   assert int(re.search(r'(\d+)\s+'+s,msg)[1])==0
  assert (p/'run.odb').stat().st_size>1000000
  report.update(increments=n,analysis_warnings=0,sta=H(p/'run.sta'),odb=H(p/'run.odb'),odb_bytes=(p/'run.odb').stat().st_size)
  name='solver.json'
 (p/name).write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
 print(tag,job,report['pre_warnings'],'recorded input warnings, zero errors;',round(report['seconds'],2),'seconds')
if __name__=='__main__':audit(*sys.argv[1:])
