"""Read-only audit of handoff after checkout, no solver or network."""
import json,hashlib,csv,re,subprocess,math
from pathlib import Path
D=Path(__file__).resolve().parent
R=D.parents[3]
M=R/'public/thesis-studio/editor-data/manuscript-advisor-v31.json'
N=D/'native/results'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def fmt(p):return json.loads(p.read_bytes())
def rows(p):return list(csv.DictReader(p.open(encoding='utf8')))
def check():
 a=fmt(D/'document/verification.json')
 for file,v in a['files'].items():
  path=M if file==M.name else D/'deliver'/file
  assert sha(path)==v['sha256'] and path.stat().st_size==v['size'] and not v['missing_display_values'],file
 for line in (D/'mat/sha256.txt').read_text().splitlines():
  h,file=line.split('  ');assert sha(D/'mat'/file)==h,file
 assert sha(D/'spec/scenario.py')==fmt(D/'spec/verification.json')['script_sha256']
 assert sha(D/'spec/levels/levels.py')==fmt(D/'spec/levels/readback.json')['script_sha256']
 raw=fmt(M);blocks=[b for c in raw['chapters'] for b in c['blocks']]
 assert len(blocks)==len(set(b['id'] for b in blocks))==a['blocks']
 files=set(subprocess.check_output(['git','-C',str(R),'-c','core.quotepath=false','ls-files','public/thesis-studio/']).decode().splitlines())
 for b in blocks:
  p=b.get('figure_asset')
  if p and not p.startswith('http'):assert 'public/thesis-studio/'+p.lstrip('./') in files,p
 assert [int(x) for x in re.findall(r'^\|(\d\d)　',(D/'ADVISOR_REPLY.md').read_text(encoding='utf8'),re.M)]==list(range(1,32))
 n=0
 for p in N.glob('*_release.json'):
  meta=fmt(p);assert meta['verified_download'];v=meta['member_sha256'];n+=len(v)
  for k in meta['cases']:
   isfull=k in ['N100','N120','Bridge']
   header=fmt(N/(k+('_native' if isfull else '')+'.json'))
   for key in ('inp','odb'):assert header[key]==v[k+'/run.'+key]
   if isfull:assert header['sta_complete']==(k!='Bridge')
 assert n==71
 for k in ['J03','J05','Flat','Fine','Both','Cut']:
  t=[r for r in rows(N/(k+'.csv')) if r['step']=='PT'][-1]
  assert float(t['t'])==1 and abs(float(t['sumRF_MN']))/float(t['btm_R_MN'])<4e-5
 for k,orig,pct in [('N100','C100',37.08),('N120','C',45.26)]:
  t=rows(N/(k+'_native.csv'));g=t[-1];pt=[x for x in t if x['step']=='PT_BALANCE'][-1]
  assert float(g['t'])==float(pt['t'])==1 and g['all_PEEQ']==pt['all_PEEQ']
  b=fmt(D.parent/'2026-12-18-native-i9/data'/(orig+'.json'))
  assert round(100*(1-float(g['all_PEEQ'])/b['static_PEEQ']),2)==pct and int(g['anchor_PEEQ_gt1e8'])==288
  assert abs(float(pt['totalRF_MN']))<2e-6
  print(k,pct,g['all_PEEQ_id'],g['anchor_PEEQ_gt1e8'])
 for z in rows(D/'spec/levels/peaks.csv'):
  assert math.isclose(float(z['wind_contribution_MPa'])+float(z['eq_contribution_MPa']),float(z['tendon_delta_MPa']),abs_tol=1e-7)
 print('PASS',len(blocks),'blocks, 31 replies,',n,'release members,',len(a['files']),'document hashes')
if __name__=='__main__':check()
