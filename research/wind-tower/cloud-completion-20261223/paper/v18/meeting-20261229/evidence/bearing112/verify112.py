from pathlib import Path as P
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,csv,json,re,sys,io,collections,tempfile
b=P(sys.argv[1]) if len(sys.argv)>1 else P('D:/WT52/Bearing112_Review_20261229')
src=next(b.glob('112m_*.zip'))
sha=lambda t:hashlib.sha256(t).hexdigest()
def sha_file(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def rows(n):
 return list(csv.DictReader(io.StringIO(z.read('results/'+n+'.csv').decode('utf-8-sig'))))
d=P('archive20261229');d.mkdir(exist_ok=True)
with ZipFile(src) as z:
 assert z.testzip()==None
 manifest={line[66:]:line[:64] for line in z.read('sha256.txt').decode('utf8').splitlines() if line}
 assert all(x in z.namelist() and sha(z.read(x))==m for x,m in manifest.items())
 assert len(manifest)==len(z.namelist())-1
 native=[x for x in z.namelist() if x.startswith('native/') and x.endswith('.png')]
 assert len(native)==75
 for x in native:assert (b/x).read_bytes()==z.read(x)
 for k in ('original','elastic','finite','finite_elastic'):
  assert json.loads(z.read('native/'+k+'/section.json'))['deformed_scale']==1
 ini=rows('initial');initial=collections.defaultdict(dict)
 for v in ini:initial[v['case'],v['file']][int(v['node'])]=float(v['COPEN_mm'])
 assert len(initial)==8 and all(len(v)==1296 and all(l==0 for l in v.values()) for v in initial.values())
 h={(r['case'],int(r['frame'])):r for r in rows('history')};assert len(h)==80
 vals=collections.defaultdict(dict)
 for line in rows('nodes'):
  key=(line['case'],int(line['frame']));idx=int(line['node']);assert idx not in vals[key];vals[key][idx]=float(line['COPEN_mm'])
 assert len(vals)==80 and set(vals)==set(h)
 for key,nm in vals.items():
  assert len(nm)==1296
  assert abs(max(nm.values())-float(h[key]['max_mm']))<1e-5
  assert abs(nm[int(h[key]['node'])]-max(nm.values()))<1e-6
 s={t['case']:t for t in rows('summary')}
 assert len(s)==4
 report=dict(source_zip_sha256=sha_file(src),zip_entries=len(manifest)+1,all_source_hashes_match=True,native_images=len(native),frames=len(h),contact_rows=sum(len(i) for i in vals.values()),initial_runs_and_dc=len(initial),initial_max_mm=0,case_info={})
 cfg=json.loads(z.read('inputs.json'))
 assert cfg['sources']['BEAR56']['pt_sha']==cfg['sources']['BEAR70']['pt_sha']
 for k,x in s.items():
  it=report['case_info'][k]=dict(copen_mm=max(vals[k,20].values()),max_node=int(x['node']),contact_mean_radius_m=float(x['force_weighted_radius_m']),in_common_domain_mm=float(x['common_max_copen_mm']),max_projection_mm=float(x['normal_max_mm']),first_frame_mm=max(vals[k,1].values()))
  assert abs(it['copen_mm']-float(x['max_mm']))<1e-5 and it['max_node']==2399
  if k=='original':continue
  inp=z.read(k+'/trial.inp')
  assert sha(inp)==cfg['cases'][k]['sha256']
  txt=inp.decode('ascii')
  assert txt.count('*Step,')==1
  assert ('nlgeom=YES' in txt)==('finite' in k)
  assert ('*Plastic\n 3.15e+08,0.\n*Material, name=Q355_TOWER_T16_40' in txt)==('elastic' not in k)
  dat=z.read(k+'/run.dat').decode(errors='ignore');msg=z.read(k+'/run.msg').decode(errors='ignore')
  assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in z.read(k+'/run.sta').decode() and 'THE ANALYSIS HAS BEEN COMPLETED' in dat and 'THE ANALYSIS HAS BEEN COMPLETED' in msg
  for name,rx in [('increments',r'TOTAL OF\s+(\d+)\s+INCREMENTS'),('warnings_input',r'(\d+)\s+WARNING MESSAGES DURING USER INPUT PROCESSING'),('warnings_solver',r'(\d+)\s+WARNING MESSAGES DURING ANALYSIS'),('errors',r'(\d+)\s+ERROR MESSAGES')]:
   it[name]=int(re.search(rx,msg).group(1))
  assert it['increments']==20 and it['errors']==0 and it['warnings_solver']==0
 original,elastic,finite,fe=[report['case_info'][k]['copen_mm'] for k in ['original','elastic','finite','finite_elastic']]
 report['matched_differences_mm']=dict(plastic_minus_elastic_small=original-elastic,plastic_minus_elastic_large=finite-fe,large_minus_small_plastic=finite-original,large_minus_small_elastic=fe-elastic)
 red={}
 with ZipFile(d/'112m_bearing_evidence.zip','w',ZIP_DEFLATED,compresslevel=6) as w:
  sm=[]
  for n in z.namelist():
   if n=='sha256.txt':continue
   s0=z.read(n)
   t=re.sub(rb'(?i)\bDESKTOP-[0-9A-Z]+\b',b'[HOST]',s0) if n.endswith(('.dat','.log','.msg')) else s0
   if t!=s0:red[n]={'source':sha(s0),'archived':sha(t)}
   sm.append(sha(t)+'  '+n)
   w.writestr(n,t)
  w.writestr('sha256.txt','\n'.join(sm)+'\n')
  w.writestr('source-hashes.txt',z.read('sha256.txt'))
  w.writestr('archive_changes.json',json.dumps(dict(note='Host name removed only from copies of job logs. Original input and results retained locally. All supplied native images and tabular values unchanged.',changed=red),indent=2))
 with ZipFile(d/'112m_bearing_evidence.zip') as w:assert w.testzip()==None
 report['log_copies_redacted']=len(red)
 report['evidence_sha256']=sha_file(d/'112m_bearing_evidence.zip')
 (d/'verified112.json').write_text(json.dumps(report,indent=2),encoding='utf8')
 print(json.dumps(report))
 if '--check-odb' in sys.argv:
  digest=json.loads(z.read('odb_integrity.json'));passed=[]
  for q,hs in digest.items():
   p=b/P(q)
   assert p.is_file() and sha_file(p)==hs,q
   passed.append(dict(name=p.parent.name+'/'+p.name,sha256=hs,bytes=p.stat().st_size))
  (d/'verified112_odb.json').write_text(json.dumps(passed,indent=2),encoding='utf8')
  print('input and ODB verified',len(passed))
