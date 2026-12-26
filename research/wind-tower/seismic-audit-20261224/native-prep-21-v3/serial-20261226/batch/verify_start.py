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
assert 'Run standard.exe' in text('solve_console.log') and re.search(r'(?m)^\s*1\s+1\s+1\s+',text('run.sta'))
files=['job.json','run.inp','base_motion.csv','run_batch.ps1','RUN_DC_ONLY.ps1','datacheck_receipt.json','datacheck_console.log','run_dc.dat','run_dc.msg','geometry/geometry.json','geometry/geometry.npz','wind_read.py','verify_start.py']
rec=dict(phase='RESEARCH_SCREEN_STARTED',captured_at=datetime.datetime.now().astimezone().isoformat(),workflow='51583382256',artifact='17767700935',model='A100',case=case,formal_code_or_site_acceptance=False,source_record=r['source_record'],scale=float(r['scale']),samples=len(ground),dt_s=.005,duration_s=ground[-1,0],axis=['X east','Z south'],abs_component_peaks_mps2=np.abs(ground[:,1:]).max(0).tolist(),max_base_motion_difference=0,analysis='PT_BALANCE / Gravity / MODAL_30 / linear modal transient. No vertical base input.',native_dc_completed=True,dc_errors=0,dc_warning_count=len(warnings),dc_warnings=warnings,unavailable_outputs=dict(notes),Abaqus_release='2025',data_check_command='./RUN_DC_ONLY.ps1 -CPUs 4 -MemoryMB 3200 -ReviewedRelease',pilot_start=text('pilot.log').splitlines()[:2],native_start=text('solve_console.log').split('Run standard.exe')[0].split('Begin Analysis Input File Processor')[-1]+'Run standard.exe',first_increment=next(l.strip() for l in text('run.sta').splitlines() if re.match(r'^\s*1\s+1\s+1\s+',l)),sha256={f:sha(f) for f in files})
with open('pilot_start.json','x') as f:json.dump(rec,f,indent=2)
print(rec['phase'],rec['dc_warning_count'],rec['abs_component_peaks_mps2'])
