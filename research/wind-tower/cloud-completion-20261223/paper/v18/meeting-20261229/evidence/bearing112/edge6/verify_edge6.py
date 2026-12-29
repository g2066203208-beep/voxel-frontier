from pathlib import Path as P
from zipfile import ZipFile, ZIP_DEFLATED
import json,csv,re,sys,io,hashlib
b=P(sys.argv[1]) if len(sys.argv)>1 else P('D:/WT52/Bearing112_Review_20261229/edge6')
d=P('archive20261229');d.mkdir(exist_ok=True)
src=next(b.glob('112m_*.zip'))
sha=lambda v:hashlib.sha256(v).hexdigest()
def rows(n):return list(csv.DictReader(io.StringIO(z.read(n+'.csv').decode('utf-8-sig'))))
def res(n):return json.loads(z.read(n+'.json'))
with ZipFile(src)as z:
 assert z.testzip() is None
 listed={l[66:]:l[:64] for l in z.read('sha256.txt').decode('utf8').splitlines() if l}
 assert len(listed)==len(z.namelist())-1
 assert all(sha(z.read(n))==h for n,h in listed.items())
 cfg=res('inputs')
 assert sha(z.read('finite/trial.inp'))==cfg['parent_sha256']
 assert sha(z.read('six/trial.inp'))==cfg['cases']['six']['sha256']
 for p,h in res('result_sources').items():
  with P(p).open('rb')as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h
 def extract(k):
  q=rows('transfer_'+k);assert len(q)==20
  v=q[-1]
  assert (int(v['adjacent_top_elements']),int(v['adjacent_ips']),int(v['local_peak_el']),int(v['local_peak_ip']))==(360,2880,4860,8)
  return v
 r,s=extract('finite'),extract('six')
 u=rows('paired_nodes')
 assert len(u)==20*1296 and len({(x['frame'],x['node'])for x in u})==len(u)
 a=[max([x for x in u if x['frame']=='20'],key=lambda v:float(v[k])) for k in ['four_mm','six_mm']]
 assert a[0]['node']==a[1]['node']=='2399'
 for t in u:assert abs(float(t['delta_mm'])-float(t['six_mm'])+float(t['four_mm']))<1e-8
 weights=rows('weights')
 assert len(weights)==36 and all(abs(sum(map(float,a['six_weights'].split()))-1)<1e-9 for a in weights)
 hist=[x for x in rows('both_histories') if x['frame']=='20']; assert len(hist)==2
 h0=next(v for v in hist if v['case']=='finite');h1=next(v for v in hist if v['case']=='six')
 assert h0['flange_peeq_el']==h1['flange_peeq_el']=='6714'
 for k in ['finite','six']:
  dat=z.read(k+'/run.dat').decode(errors='ignore');msg=z.read(k+'/run.msg').decode(errors='ignore')
  assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in z.read(k+'/run.sta').decode()
  assert 'THE ANALYSIS HAS BEEN COMPLETED' in dat and 'THE ANALYSIS HAS BEEN COMPLETED' in msg
  assert re.search(r'\b0\s+ERROR MESSAGES',msg) and re.search(r'\b0\s+WARNING MESSAGES DURING ANALYSIS',msg)
 out=dict(source_sha256=sha(src.read_bytes()),zip_checked=len(listed),changes=36,paired=len(u),copen_mm=[float(a[0]['four_mm']),float(a[1]['six_mm'])],maximum_paired_delta_mm=max(abs(float(x['delta_mm'])) for x in u),location='4860/IP8',edge_local_peeq=[float(t['local_peeq_peak']) for t in (r,s)],peak_change_pct=100*(float(s['local_peeq_peak'])/float(r['local_peeq_peak'])-1),mean_change_pct=100*(float(s['local_peeq_avg'])/float(r['local_peeq_avg'])-1),whole_change_pct=100*(float(h1['flange_peeq'])/float(h0['flange_peeq'])-1),contact_reaction_balance_abs_N=[abs(float(t['vertical_sum_N'])) for t in (r,s)],peak_center_shift_um=max(abs(float(i['centroid_change_um'])) for i in weights))
 with ZipFile(d/'bearing112_load_transfer.zip','w',ZIP_DEFLATED,compresslevel=6)as w:
  new=[]
  for n in z.namelist():
   if n=='sha256.txt':continue
   bs=z.read(n)
   if n.endswith(('.log','.dat','.msg')):bs=re.sub(rb'(?i)\bDESKTOP-[A-Z0-9]+\b',b'[HOST]',bs)
   w.writestr(n,bs);new.append(sha(bs)+'  '+n)
  w.writestr('sha256.txt','\n'.join(new)+'\n')
  w.writestr('source-hashes.txt',z.read('sha256.txt'))
  w.writestr('archive_note.txt','Host name removed from job log copies. Original SHA-256 checksums provided alongside archive checksums.')
 with ZipFile(d/'bearing112_load_transfer.zip')as w:assert w.testzip() is None
 out['archived_sha256']=sha((d/'bearing112_load_transfer.zip').read_bytes())
 (d/'verified_edge6.json').write_text(json.dumps(out,indent=2),encoding='utf8')
 print(json.dumps(out))