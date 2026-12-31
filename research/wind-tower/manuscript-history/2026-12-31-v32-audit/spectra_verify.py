"""Re-run original script using the original seven base-motion CSVs. No ground motions are published."""
from pathlib import Path
import zipfile,csv,sys,hashlib,subprocess,os,numpy as np
source=Path(sys.argv[1])/'I8R/NEW21_pilot_20261226'
original=Path(sys.argv[2] if len(sys.argv)>2 else 'source_v32')
expt=Path('external_checks');expt.mkdir(exist_ok=True)
out=Path('motion_only');out.mkdir(exist_ok=True)
with open('spectra_receipts.csv','w',encoding='utf-8',newline='')as fp:
 q=csv.writer(fp,lineterminator='\n');q.writerow('record zip_sha256 motion_sha256'.split())
 for n in range(1,8):
  key='NEW21_I8R_R%02d_A100'%n
  p=source/key/(key+'_pilot.zip')
  with zipfile.ZipFile(p) as z:data=z.read('base_motion.csv')
  assert data==(source/key/'base_motion.csv').read_bytes()
  with zipfile.ZipFile(out/p.name,'w',zipfile.ZIP_DEFLATED) as z:z.writestr('base_motion.csv',data)
  with p.open('rb')as f:q.writerow(['R%02d'%n,hashlib.file_digest(f,'sha256').hexdigest(),hashlib.sha256(data).hexdigest()])
env=dict(os.environ);env['PYTHONPATH']=os.pathsep.join([str(Path('spectra_lib').resolve()),env.get('PYTHONPATH','')])
subprocess.run([sys.executable,'-B',str(original/'src/spectra_open.py'),'--folder',str(out),'--result-dir',str(expt)],env=env,check=True)
new=list(csv.DictReader(open(expt/'spectra_open.csv')));old=list(csv.DictReader(open(original/'results/spectra_open.csv')))
assert len(new)==len(old)==70
for k in new[0]:
 if k=='record':assert all(i[k]==j[k]for i,j in zip(new,old))
 else:
  x=np.array([float(i[k]) for i in old]);y=np.array([float(i[k]) for i in new])
  print(k,len(y),max(abs(x-y)))
  np.testing.assert_allclose(x,y,rtol=2.e-7,atol=1.e-7)
print('verified 70 record-period pairs')
