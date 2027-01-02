"""Audit the published zip files without access to Abaqus or the original computer.
Run in this directory. Python 3 + numpy. Optional --live compares each new ODB on disk.
"""
import csv,io,gzip,sys,re,zipfile,hashlib,json
from pathlib import Path as P
import numpy as np
def digest(data):return hashlib.sha256(data).hexdigest()
def hashfile(path):
 h=hashlib.sha256()
 with path.open('rb')as f:
  for data in iter(lambda:f.read(1024*1024),b''):h.update(data)
 return h.hexdigest()
sets={'four':['REF','R60','B60','RB60'],'matched':['REF6','R606','M4','M6'],'grid':['G0','GR','GB','GM'],'tangent':['ZR','ZB']}
def main():
 extra='--include-interior'in sys.argv
 geom=json.loads(P('geometry_tangent.json').read_text())
 if extra:
  sets['interior']=['IR','IB'];geom.update(json.loads(P('geometry_interior.json').read_text()))
 rows=[];alln=0
 for lab,tags in sets.items():
  dest=P('records')
  with zipfile.ZipFile(dest/(lab+'_fields.zip'))as z,zipfile.ZipFile(dest/(lab+'_logs.zip'))as y:
   assert y.testzip()is None and z.testzip()is None
   rr=json.loads(y.read('hashes.json'))
   for m in rr:assert digest(y.read(m['model']+'/'+m['log']))==m['distributed_sha256']
   ct={t:0 for t in tags};last={t:[]for t in tags};seen=set()
   with gzip.open(dest/(lab+'_contact.csv.gz'),'rt')as f:
    for r in csv.reader(f):
     if r[0]=='model':continue
     t,k,n=r[:3];idx=(t,int(k),int(n))
     assert t in tags and 1<=idx[1] and 1297<=idx[2]<=2592 and idx not in seen
     seen.add(idx);ct[t]+=1
     if idx[2]==1297:last[t]=[]
     last[t].append([float(i)for i in r[3:]])
   for t in tags:
    pre=t+'/';new=t not in ('REF','REF6')
    get=lambda q:y.read(pre+q)
    read=lambda q:z.read(pre+q)
    cr=json.loads(read('check.json'));n=cr['frames_after_zero'];h=cr['input_sha256']
    assert cr['tag']==t and geom[t]['sha256']==h and cr['initial_max_abs_gap_m']==0
    assert get('extract/check.json')==read('check.json')and get('extract/history.csv')==read('history.csv')
    assert n*1296==ct[t] and len(last[t])==1296
    assert sorted(set(k for q,k,i in seen if q==t))==list(range(1,n+1))
    for file in ('mesh.npz','history.csv','f%03d.npz'%n):
     assert digest(read(file))==cr['data'][file]
    with np.load(io.BytesIO(read('f%03d.npz'%n)))as a:
     ids=a['contact_ids']-1
     series=np.column_stack((a['COPEN'],a['CPRESS'],a['CNORMF'][:,1],a['CSHEARF'][:,1],a['F_U'][ids,1]))
     assert np.array_equal(series,np.array(last[t],dtype=np.float32))
     gap=float(a['COPEN'].max())*1.e3
     mismatch=a['CNORMF'][:,1].astype(float).sum()+a['CSHEARF'][:,1].astype(float).sum()+a['T_RF'][::2,1].astype(float).sum()
     assert abs(mismatch)<1
    hist=list(csv.DictReader(io.StringIO(read('history.csv').decode())))
    assert len(hist)==n and abs(float(hist[-1]['step_time'])-1)<1.e-7 and abs(float(hist[-1]['max_gap_mm'])-gap)<.00001
    log=get('run.log');msg=get('run.msg');dat=get('run.dat');sta=get('run.sta')
    assert b'Abaqus JOB run COMPLETED'in log and b'THE ANALYSIS HAS COMPLETED SUCCESSFULLY'in sta
    assert b'THE ANALYSIS HAS BEEN COMPLETED'in dat and b'THE ANALYSIS HAS BEEN COMPLETED'in msg
    assert re.search(rb'\n\s*0\s+WARNING MESSAGES DURING ANALYSIS',msg)and re.search(rb'\n\s*0\s+ERROR MESSAGES',msg)
    assert re.search(rb'\s8\s+WARNING MESSAGES ON THE DAT FILE',dat)
    a=b={}
    if new:
     a=json.loads(get('approved.json'));b=json.loads(get('solver.json'))
     assert a['approved']and b['completed']and h==a['hash']==b['hash']and cr['odb']==b['odb']
     assert b'ANALYSIS DATACHECK COMPLETE'in get('check.dat') and b'Abaqus JOB check COMPLETED'in get('check.log')
     assert a['errors']==b['errors']==b['analysis_warnings']==0 and a['pre_warnings']==b['pre_warnings']==8
     if '--live'in sys.argv:
      assert hashfile(P(t)/'trial.inp')==h and hashfile(P(t)/'run.odb')==cr['odb']
    rows.append(dict(case=t,source='new'if new else 'inherited',archive=lab,version=b.get('version','inherited'),sha256=h,odb_sha256=cr['odb'],datacheck='pass'if new else 'inherited',seconds_check=a.get('seconds',''),seconds_run=b.get('seconds',''),input_warnings=8,analysis_warnings=0,errors=0,step_end=1,accepted=n,contact_rows=ct[t],max_open_mm=gap,vertical_imbalance_N=mismatch,use_end_state='yes',check_command=a.get('command',''),run_command=b.get('command','')))
    alln+=n
 with zipfile.ZipFile(P('records/diagnostic_logs.zip'))as z:
  r=json.loads(P('diagnostics/receipt.json').read_text())
  assert z.testzip()is None and not r['full_step_complete']and r['manual_stop']and not r['for_comparison']
  assert b'THE ANALYSIS HAS NOT BEEN COMPLETED'in z.read('run.sta')
  assert b'ANALYSIS DATACHECK COMPLETE'in z.read('check.dat') and b'Abaqus JOB check COMPLETED'in z.read('check.log')
  a=json.loads(z.read('approved.json'));b=json.loads(z.read('run.exec.json'))
  assert a['hash']==b['sha256']==geom['RB606']['sha256']==r['input_sha256']and a['approved']
  if '--live'in sys.argv:assert hashfile(P('RB606/run.odb'))==r['odb_sha256']
  rows.append(dict(case='RB606',source='diagnostic_stop',archive='diagnostic',version=a['version'],sha256=r['input_sha256'],odb_sha256=r['odb_sha256'],datacheck='pass',seconds_check=a['seconds'],seconds_run=b['seconds'],input_warnings=r['input_warnings'],analysis_warnings=r['analysis_warnings'],errors=r['errors'],step_end=r['step_time'],accepted=r['last_accepted'],contact_rows='',max_open_mm='',vertical_imbalance_N='',use_end_state='no',check_command=a['command'],run_command=b['command']))
 nall=17 if extra else 15
 assert len(rows)==nall and len({r['sha256']for r in rows})==nall and len({r['odb_sha256']for r in rows})==nall
 assert alln==282+sum(x['accepted']for x in rows if x['archive']=='interior')
 with P('all_cases.csv'if extra else 'case_register.csv').open('w',newline='',encoding='utf-8')as f:
  w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 print('Verified',len(rows),'distinct inputs,',sum(r['datacheck']=='pass'for r in rows),'new checks,',nall-3,'new + 2 inherited equilibria, 1 exclusion,',alln,'accepted increments in complete cases,',alln*1296,'contact rows')
if __name__=='__main__':main()