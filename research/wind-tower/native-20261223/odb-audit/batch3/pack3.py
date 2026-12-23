from pathlib import Path
import sys,hashlib,json,zipfile,shutil
sys.path.insert(0,'D:/WT52/Pair20261220/runtime/packages')
from PIL import Image
p=Path(sys.argv[1]).resolve()
d=p.parent
o=d/'audit_v1'
report=json.loads((o/'verified.json').read_bytes())
def check(x):
 if not x:raise RuntimeError('Archive check failed')
def sha(p):
 with p.open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
check(report['sha256']==sha(p))
for n in ['concrete_tension_linear_total_Pa','steel_linear_total_Pa','gravity_PEEQ','gravity_VM_Pa','flange_increment_VM_Pa','outer_increment_VM_Pa','flange_linear_total_VM_Pa','outer_linear_total_VM_Pa']:
 with Image.open(o/(n+'.png')) as im:
  check(im.width>1000 and im.convert('L').getextrema()[0]<150)
  im.load()
(o/'README.txt').write_text("""Abaqus 2025. This archive is NOT a replacement for the ODB.
Use verified.json for the event times. The nearest saved field frame is used for RNA peaks.
For reporting use integration-point values in flange_envelope.csv, not extrapolated
contour legend extrema. Increment is modal perturbation. Linear total adds the end
of Gravity to the perturbation tensor before computing invariants. All contour
stress units are Pa. PEEQ is dimensionless and only shown for Gravity.
Outer views show the full flange from the front at the outer-region peak time.
The concrete view displays maximum principal stress and steel displays Mises.
stress_NNNN.npz uses mesh_and_gravity.npz ids (element, integration point).
Tensor component order 11,22,33,12,13,23. plate_delta_Pa.npz stores N x 6 per
history location. rings.csv uses saved sectional mean horizontal motions.
Tendon S11 in MPa. Section resultants and incremental plasticity are not inferred.
Source removal requested after local validation. No off-device backup.
""",encoding='ascii')
files=[x for x in o.iterdir() if x.is_file() and x.suffix in ('.csv','.npz','.png','.json','.txt')]+[x for x in (d/'extracted').iterdir() if x.is_file()]
files.extend([p.with_suffix(e) for e in ('.inp','.sta','.msg','.dat')])
files.extend(d/x for x in ['base_motion_mps2.csv','preflight.json','plate_peaks_MPa_s_el_ip.json','audit.log','audit_fig.log','extract.py','plate.py'])
files.extend(Path(__file__).parent/x for x in ['audit3.py','fig3.py','pack3.py','modes3.py','calc3.py'])
files.extend(x for x in (d/'audit_v2').iterdir() if x.is_file())
for item in ['report.json','PT36.csv','height.csv','frequency.csv','radial.csv','circumference.csv','thickness.csv','C_envelope.csv','S_envelope.csv']:
 check((d/'audit_v2'/item).stat().st_size>20)
check(len(list((d/'audit_v2').glob('mode*.png')))==8)
check(len(json.loads((d/'plate_peaks_MPa_s_el_ip.json').read_bytes()))==48)
def name(f):return 'tool/'+f.name if f.parent==Path(__file__).parent else f.relative_to(d).as_posix()
check(shutil.disk_usage(d).free>sum(f.stat().st_size for f in files)+512*1024**2)
dest=d/(p.stem+'_audit.zip')
with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as z:
 for f in files:z.write(f,name(f))
 z.writestr('manifest.json',json.dumps({name(f):sha(f) for f in files},indent=2))
with zipfile.ZipFile(dest) as z:
 check(z.testzip() is None)
 for n,h in json.loads(z.read('manifest.json')).items():check(hashlib.sha256(z.read(n)).hexdigest()==h)
json.dump(dict(archive_sha256=sha(dest),source_sha256=report['sha256'],size=dest.stat().st_size,files=len(files),verified=True),open(d/'receipt3.json','w'))

