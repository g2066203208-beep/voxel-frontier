"""Compare the legacy N100 balance-only run against the paired operating input. Read-only on original jobs."""
import re,json,csv,hashlib
from pathlib import Path as P
assert __debug__ and P.cwd().drive.upper()=='D:' and P.cwd().name=='stage2_material_20261227'
root=P('../../../pt52');job=root/'N100';op=P('../operating_20261226')
def h(s):return hashlib.sha256(s).hexdigest()
def file(f):return h(f.read_bytes())
def read(f):return f.read_text(encoding='utf-8',errors='strict')
n,a=job/'run.inp',op/'run.inp'
meta=json.loads(read(job/'source.json'))
assert file(n)==meta['input_sha256']=='25b69aa64aba40c5776bae9052ee2880a5f683c34e9b5250792adc914e5afcbd'
assert file(a)=='5b650a41fc013712024e51d50e030fb96a6232293e33d6ffcb366c7e9cabebf7'
s=read(a);v=read(n)
assert re.findall(r'^\*Step, name=([^,]+)',v,re.M)==['PT_BALANCE','Gravity']
assert re.findall(r'^\*Step, name=([^,]+)',s,re.M)==['PT_BALANCE','Gravity','MODAL_30','E_D05','W_114','WE_114_D05']
x=re.sub(r'(?im)^\*Amplitude,.*\n[^*]*','',s.split('*Step, name=MODAL_30')[0])
monitor='*Elset, elset=PLATE_CHECK, instance=FLANGE_SOLID-1\n4849,4992,6082,6114,6546,6756\n'
for old,new,count in [(monitor,'',1),('Q355_FLANGE_PLATE_T100','Q420N_TEST_100',2),(' 3.15e+08,0.',' 3.60e+08,0.',1)]:
 assert x.count(old)==count
 x=x.replace(old,new)
assert x==v
for f,key in [('check.log','Abaqus JOB check COMPLETED'),('check.dat','ANALYSIS DATACHECK COMPLETE'),('run.sta','THE ANALYSIS HAS COMPLETED SUCCESSFULLY'),('run.log','Abaqus JOB run COMPLETED')]:
 assert key in (job/f).read_text(errors='replace')
msg=(job/'run.msg').read_text(errors='replace')
for k,val in [('WARNING MESSAGES DURING USER INPUT PROCESSING',11),('WARNING MESSAGES DURING ANALYSIS',0),('ERROR MESSAGES',0)]:
 assert re.search(r'(?m)^\s*'+str(val)+r'\s+'+k,msg)
fields='case step t PT_MN totalRF_MN all_mises_MPa all_PEEQ all_PEEQ_id outer_mises_MPa ALLPD'.split()
rows=[];files=[a,n,job/'source.json',root/'make_n.py']+[job/f for f in ('check.dat','check.log','run.sta','run.log','run.msg')]
for tag in ['K05','N100']:
 p=root/'results'/(tag+'_native.csv');files.append(p)
 r=[{f:d[f] for f in fields} for d in csv.DictReader(read(p).splitlines()) if float(d['t'])==1 and d['step'] in ('PT_BALANCE','Gravity')]
 assert [d['step'] for d in r]==['PT_BALANCE','Gravity']
 rows.extend(r)
with open('prior_equilibrium.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
report=dict(N100_DC='completed',N100_solve='completed',N100_input_warnings=11,N100_analysis_warnings=0,N100_errors=0,N100_derived_from_operating_after_normalization=True,monitor_set_removed=monitor,normalized_LF_sha256=h(x.encode()),archive_sha256={p.as_posix():file(p) for p in files})
P('prior_input_check.json').write_text(json.dumps(report,indent=2)+'\n')
print('OK',len(rows))
