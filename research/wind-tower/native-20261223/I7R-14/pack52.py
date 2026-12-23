import csv,zipfile,hashlib,pathlib,json
P=pathlib.Path
out=P('frames52');out.mkdir(exist_ok=True)
with (out/'manifest.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['case','frames','history_samples','file','bytes','sha256'])
 for x in csv.DictReader(open('verified.csv')):
  r,m=x['record'],x['model'];n=r+'_'+m
  d=P(n) if r!='TCU068' else P('../'+('A100_OneClick' if m=='A100' else 'IR120_TCU068'))
  e=d/'extracted';a=out/(n+'.zip')
  assert (d/'odb.sha256').read_text().strip()==x['odb_sha256']
  assert zipfile.ZipFile(e/'section_fields.npz').testzip() is None
  for k,l in [('joint_frames',1),('ring_outputs',36),('RNA_reference',1)]:
   assert sum(1 for _ in open(e/(k+'.csv'),'rb'))-1==l*int(x['points' if k=='RNA_reference' else 'frames']), (n,k)
  with zipfile.ZipFile(a,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
   for p in [*e.glob('*.*'),d/'plate_peaks_MPa_s_el_ip.json',d/'odb.sha256',d/'preflight.json']:z.write(p,p.relative_to(d),compress_type=0 if p.suffix=='.npz' else 8)
  assert zipfile.ZipFile(a).testzip() is None
  w.writerow([n,x['frames'],x['points'],a.name,a.stat().st_size,hashlib.file_digest(a.open('rb'),'sha256').hexdigest()]);f.flush()

