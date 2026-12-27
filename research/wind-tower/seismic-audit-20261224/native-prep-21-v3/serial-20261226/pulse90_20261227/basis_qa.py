from pathlib import Path as P
import hashlib,json,re,sys
def sha(p):
 h=hashlib.sha256()
 with P(p).open('rb') as f:
  for b in iter(lambda:f.read(4<<20),b''):h.update(b)
 return h.hexdigest()
def text(p):return P(p).read_text(encoding='utf8',errors='replace')
def warnings(p):
 t=text(p)
 return [' '.join(s.split()) for s in re.findall(r'(?m)^ *\*\*\*WARNING:.*(?:\n {5,}[^\n]+)*',t)]
assert __debug__ and P.cwd().drive.upper()=='D:' and not P('../PAUSE_EQ').exists()
dc=['dc.log','run_dc.dat','run_dc.msg','run.inp']
for p in dc[1:3]:assert not re.search(r'^\s*\*\*\*ERROR',text(p),re.M)
assert 'ANALYSIS DATACHECK COMPLETE' in text(dc[1]) and 'Abaqus JOB run_dc COMPLETED' in text(dc[0])
assert sha('run.inp')==json.loads(text('basis_input.json'))['new_sha256']
base=warnings('../stage1_20261226/run_dc.dat')
w=warnings('run_dc.dat')
assert len(w)==13 and w==base, [(a[:90],b[:90]) for a,b in zip(w,base) if a!=b]
review=['1 inertia orientation ODB representation only','2 generic thickness note, no 2D continuum case used','3-4 Tie density warning persists on C31/S01, restrict local stress conclusions','5-7 small tower-edge Tie adjustments, identical comparator','8-9 LE changed to E, use E where present','10-11 independent initial velocities for two modal steps, CONTINUE=NO intended','12-13 inherited beam curvature/twist, no change to rotor; check in modal review, not field validation']
out=dict(version='Abaqus 2025',purpose='numerical impulse transfer validation only, no acceptance of local convergence',warnings=w,review=review,identical_to_baseline=True,release=True,dc_errors=0,sha256={p:sha(p) for p in dc})
f='dc_review.json'
if '--solve' in sys.argv:
 assert not P('run.lck').exists() and 'Abaqus JOB run COMPLETED' in text('solve.log') and 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in text('run.sta')
 m=text('run.msg')
 assert 'Abaqus 2025' in m and warnings('run.dat')==w
 assert not re.search(r'^\s*\*\*\*ERROR',text('run.dat')+'\n'+m,re.M)
 assert all(re.search(r'^\s*0\s+'+q,m,re.M) for q in ('ERROR MESSAGES','WARNING MESSAGES DURING ANALYSIS'))
 out.update(solve_complete=True,seconds_standard=int(re.findall(r'WALLCLOCK TIME \(SEC\)\s*=\s*(\d+)',m)[-1]),errors=0,analysis_warnings=0)
 for n in ['run.dat','run.sta','run.odb','run.msg','solve.log']:out['sha256'][n]=sha(n)
 f='basis_review.json'
P(f).write_text(json.dumps(out,indent=2)+'\n')
print(f, len(w), 'same full warnings, no errors')
