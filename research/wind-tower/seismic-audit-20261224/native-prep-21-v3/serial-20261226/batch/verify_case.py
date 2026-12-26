"""Read-only evidence capture, NEW21_I8R_A100 serial research screening."""
import pathlib, numpy as np, re, hashlib, json, csv, io, datetime, collections
P=pathlib.Path
text=lambda f:P(f).read_text(encoding='utf-8-sig')
sha=lambda f:hashlib.sha256(P(f).read_bytes()).hexdigest()
def readrows(f):
    return list(csv.DictReader(text(f).splitlines()))
job=json.loads(text("job.json"))
case=job['case_id']
assert job['kind']=='eq' and re.fullmatch('NEW21_I8R_R0[123467]',case) and job['model']=='A100'
r=next(t for t in readrows('../package/input_manifest63.csv') if t['case_id']==case)
s=next(t for t in readrows('../package/screen_receipts.csv') if t['case_id']==case and t['model']=='A100')
assert sha('run.inp')==s['deck_sha256']==job['deck_sha256']==sha('../package/priority/'+case+'_A100.inp')
assert sha('../package/'+r['input_file'])==r['input_sha256']==s['source_input_sha256']
ground=np.loadtxt('base_motion.csv',delimiter=',',skiprows=1)
assert ground.shape==(int(r['npts']),3) and np.isfinite(ground).all()
inp=P('run.inp').read_text(encoding='ascii')
for i,axis in [(1,'X'),(2,'Z')]:
    a=re.search(r'(?m)^\*Amplitude, name=PE_'+axis+r', time=STEP TIME\s*\n([^*]+)',inp)
    assert a and np.array_equal(np.loadtxt(io.StringIO(a[1]),delimiter=','),ground[:,[0,i]])
    assert '*Base Motion, dof=%d, type=ACCELERATION, amplitude=PE_%s'%(2*i-1,axis) in inp
assert np.allclose(ground[:,0],np.arange(len(ground))*.005,rtol=0,atol=1e-8)
assert inp.count('*Base Motion')==2 and '*Modal Dynamic, CONTINUE=NO\n0.005,'+r['end_s'] in inp
dc=text('run_dc.dat')
log=text('datacheck_console.log')
assert 'Abaqus JOB run_dc COMPLETED' in log and 'ANALYSIS DATACHECK COMPLETE' in dc
assert not re.search(r'(?im)^\s*\*\*\*ERROR|Abaqus Error:',dc+text('run_dc.msg')+log)
warnings=re.findall(r'(?m)^ *\*\*\*WARNING:[^\n]*(?:\n {10,}\S[^\n]*)*',dc)
assert len(warnings)==12
notes=collections.Counter(re.findall(r'(?m)\*\*\*NOTE: (OUTPUT REQUEST [^\n]*)',dc))

assert __debug__ and job['step']=='E_'+case and P.cwd().name==case+'_A100'
assert job['profile']=='screen' and job['expected_max_frames']==int(s['expected_max_frames']) and job['duration_s']==float(r['end_s'])
assert job['source_input_sha256']==r['input_sha256'] and job['field_interval_s']==.25
assert np.allclose(np.abs(ground[:,1:]).max(axis=0),[float(r['PGA_X_mps2']),float(r['PGA_Z_mps2'])],atol=1e-7)
ref=P('../NEW21_I8R_R05_A100')
refdat=(ref/'run_dc.dat').read_text(encoding='utf-8-sig')
warnpat=r'(?m)^ *\*\*\*WARNING:[^\n]*(?:\n {10,}\S[^\n]*)*'
def normalize(seq):
    return [re.sub(' +',' ',x).strip() for x in seq]
assert normalize(warnings)==normalize(re.findall(warnpat,refdat)),warnings
assert notes==collections.Counter(re.findall(r'(?m)\*\*\*NOTE: (OUTPUT REQUEST [^\n]*)',refdat))
assert json.loads(text('datacheck_receipt.json'))['deck_sha256']==job['deck_sha256']
assert sha('wind_read.py')==sha(ref/'wind_read.py')
for f in ['geometry/geometry.json','geometry/geometry.npz']:
    assert sha(f)==sha(ref/f)
data=dict(case=case,deck=job['deck_sha256'],ground=sha('base_motion.csv'),samples=len(ground),duration_s=job['duration_s'],warnings_identical_to_R05=True,formal_code_acceptance=False)
print(json.dumps(data))
if P('precheck.json').is_file(): assert json.loads(text('precheck.json'))==data
else:P('precheck.json').open('x').write(json.dumps(data,indent=2)+'\n')

