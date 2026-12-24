import csv,sys,zipfile,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path('17735565958').resolve()))
from extract_full_v2 import vm,principal_extrema
rows=[];files=[]
for model in ['A100','IR120']:
 p=Path('static/strain/DMP')/(model+'_SOLVE')
 z=np.load(p/'verified/stress_base_and_increment.npz')
 g=np.load('17735565958/geometry/'+model+'/geometry.npz')
 r=g['FLANGE_IP_RADIUS'].ravel();ids=z['FLANGE_SOLID-1_element_ip']
 assert np.array_equal(ids[:,0],np.repeat(g['FLANGE_SOLID_elements'],8)) and np.array_equal(ids[:,1],np.tile(np.arange(1,9),len(r)//8))
 for c in csv.DictReader(open(p/'verified/case_summary.csv')):
  step=c['step'];s=z['FLANGE_SOLID-1_base_S_MPa']+z[step+'_FLANGE_SOLID-1_delta_S_MPa']
  v=vm(s);hi,lo=principal_extrema(s)
  assert abs(v.max()-float(c['flange_VM_total_MPa']))<1e-4 and abs(v[r>=2.35].max()-float(c['outer_VM_total_MPa']))<1e-4
  for zone,ix in [('inner',np.where(r<2.35)[0]),('outer',np.where(r>=2.35)[0])]:
   for metric,x,fn in [('VM',v,np.argmax),('S1',hi,np.argmax),('S3',lo,np.argmin)]:
    j=ix[fn(x[ix])];rows.append([model,step,zone,metric,x[j],*ids[j],r[j]])
 files.extend((p/'wind_figures').glob('*.png'))
assert len(files)==32
with open('flange48.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow('model,step,zone,metric,MPa,element,ip,r_m'.split(','));w.writerows(rows)
Path('contours.txt').write_text('Abaqus CAE scratch field STOTAL in MPa = Gravity + linear perturbation tensor. Contour legends are extrapolated, averaging off. Use integration-point extrema in flange48.csv for quantitative results. Inner r < 2.35 m, outer r >= 2.35 m. No plastic evolution inferred.')
with zipfile.ZipFile('steady_joint.zip','w',zipfile.ZIP_DEFLATED) as a:
 for f in files+list(map(Path,['contours.txt','flange48.csv','figwind.py','zones.py'])):a.write(f)
print(hashlib.sha256(Path('steady_joint.zip').read_bytes()).hexdigest())

