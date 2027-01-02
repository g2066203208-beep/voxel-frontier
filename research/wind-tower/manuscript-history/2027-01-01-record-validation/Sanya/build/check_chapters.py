"""Read-only checks of the 10-page chapter discussion. Run in the record-validation directory."""
from pathlib import Path as P
from lxml import etree as X
import fitz, zipfile, hashlib, json, csv, statistics as stats
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(n):return sha(P(n).read_bytes())
def clean(s):return ''.join(s.split())
def rows(n):
 with open(n,encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def data(n):return json.loads(P('Sanya/data/'+n+'.json').read_text('utf8'))
s='Sanya/release/Sanya_0103_chapters'
j=data('chapter_text')
tables=[b['rows'] for b in j['blocks'] if b['kind']=='table']
figs=[b for b in j['blocks'] if b['kind']=='figure']
sources={}
for n in ['angle','paired','extension_final112']:
 for f,h in data(n)['source_sha256'].items():
  assert digest(f)==h,f
  sources[f]=h
assert len(sources)==40
with zipfile.ZipFile(s+'.docx')as z:
 assert z.testzip()is None
 root=X.fromstring(z.read('word/document.xml'));ns=root.nsmap
 assert len(root.findall('.//m:oMath',ns))==j['math_count']==38
 tbs=root.findall('.//w:tbl',ns)
 assert len(tbs)==len(tables)==len(figs)==7
 for t,a in zip(tbs,tables):
  got=[[clean(''.join(node.text or ''for node in c.findall('.//w:t',ns)))for c in r.findall('w:tc',ns)] for r in t.findall('w:tr',ns)]
  expected=[[clean(str(v))for v in r]for r in a]
  assert got==expected,(got,expected)
 media=[sha(z.read(n))for n in z.namelist() if n.startswith('word/media/')]
 assert len(media)==len(j['images'])==13
 for f,h in j['images'].items():assert h==digest(f)and h in media,f
 w='{'+ns['w']+'}'
 marks={b.get(w+'name')for b in root.findall('.//w:bookmarkStart',ns)}
 anchors=[v.get(w+'anchor') for v in root.findall('.//w:hyperlink',ns) if v.get(w+'anchor')]
 assert all(a in marks for a in anchors)
with fitz.open(s+'.pdf')as d:
 assert len(d)==10
 text=[];links=set()
 for p,n in zip(d,[0,1,1,0,1,3,2,2,3,0]):
  tx=clean(p.get_text());text.append(tx)
  assert tx.startswith('武汉理工大学硕士学位论文讨论稿') and '\ufffd'not in tx
  for w in p.get_text('words'):assert w[0]>=0 and w[1]>=0 and w[2]<=p.rect.width+.1 and w[3]<=p.rect.height+.1
  imgs=sorted([q['bbox']for q in p.get_image_info()])
  assert len(imgs)==n
  for a,b in zip(imgs,imgs[1:]):assert abs(a[1]-b[1])<1 and a[2]<=b[0]+.2
  links.update(q.get('uri')for q in p.get_links()if q.get('uri'))
 assert set(j['linked_sources'].values())<=links
 assert len({a for a in links if a.startswith('https://doi.org/')})==5
 body=''.join(text)
 for b in j['blocks']:
  if 'text'in b:
   for part in b['text'].split('$')[::2]:assert clean(part)in body,part[:120]
  if b['kind']=='equation':assert '('+b['label']+')' in body
  if b['kind']in ('figure','table'):
   for k in ['title','en']:assert clean(b[k]) in body,b[k]
 for t in tables:
  for row in t[1:]:
   for c in row:assert clean(c) in body,c
m='section_modes_0101/'
a=rows(m+'A90_fixed.csv')
for method,row in zip(['frequency','mass','section'],tables[0][1:]):
 xs=[float(r['abs_pct'])for r in a if r['kind']=='WE' and r['rule']==method]
 assert len(xs)==378
 assert row[2:]==[f'{stats.median(xs):.3f}%',f'{max(xs):.3f}%',str(sum(x>1 for x in xs))]
r90=rows(m+'direction/summary.csv')
for method,row in zip(['frequency','mass','section'],tables[1][1:]):
 r=next(i for i in r90 if i['model']=='A90'and i['method']==method)
 assert row[1:]==[f"{float(r[k]):.3f}%" for k in ['peak_lo_max_pct','L2_lo_max_pct']]+[r['joint_pass']+' / '+r['n']]
sp=rows(m+'direction/spectrum/by_scenario.csv')
a=[[int(r[k])for k in ['n','four_gt1','spectral_gt1','missed']]for r in sp if r['model']=='A90'and r['missed']!='']
totals=list(map(sum,zip(*a)))
assert totals==[168,61,68,7]and a+[totals]==[list(map(int,v[1:]))for v in tables[2][1:]]
orig={v['key']:v for v in rows('A90_all_cases.csv')};thick=rows('T90_all_cases.csv')
for cat,row in zip(['W','E','WE'],tables[3][1:]):
 v=[t for t in thick if t['category']==cat]
 assert len(v)==int(row[1])
 for k,cell in zip(['S','Fi','Fo','Ct'],row[2:]):
  xs=[float(t[k])-float(orig[t['key']][k])for t in v]
  assert f'{stats.median(xs):+.3f}'.replace('-','−')==cell
  if cat=='WE' and k=='Fo':assert sum(i>0 for i in xs)==288
path='bearing_test_0101/'
def cases(n):return {r['case']:r for r in rows(path+n+'.csv')}
def vals(r,keys):return [f'{float(r[k]):.3f}'.replace('-','−')for k in keys.split()]
fine=cases('data_fine/end')
for name,row in zip(['G0','GR','GB','GM'],tables[4][1:]):
 r=fine[name]
 assert row[1:]==[str(int(float(r['e_mm'])))]+vals(r,'gmax_mm steel_peak_MPa concrete_max_MPa')
t=cases('data_tangent/end');rad=cases('data_tangent/radial_actions')
for idx,name in enumerate(['GR','ZR','GB','ZB'],1):
 got=vals(t[name],'vertical_per_bundle_kNm radial_per_bundle_kNm local_couple_per_bundle_kNm')
 v=vals(rad[name],'tangential_radial_term_kNm')[0]
 got.insert(2,'0'if v in ('0.000','−0.000') else v)
 assert got==[row[idx]for row in tables[5][1:]],got
h=cases('data_interior/hoop')
for name,row in zip(['ZR','IR','GR','ZB','IB','GB'],tables[6][1:]):
 r=h[name]
 assert vals(r,'max_COPEN_mm peak_s1_MPa peak_height_m')==row[2:5]
 assert ('近竖向' if float(r['peak_angle_to_vertical_deg'])<45 else '近环向')==row[5]
runs=rows(path+'all_cases.csv')
ok=[r for r in runs if r['use_end_state']=='yes']
assert len(runs)==17 and len(ok)==16 and sum(r['datacheck']=='pass'for r in runs)==15
assert sum(r['source']=='new'for r in ok)==14 and sum(int(r['accepted'])for r in ok)==323
assert sum(int(r['contact_rows'])for r in ok)==418608
print(json.dumps(dict(docx_sha256=digest(s+'.docx'),pdf_sha256=digest(s+'.pdf'),pages=10,formulas_native=38,numbered_equations=10,tables_recalculated=7,figures=7,matched_images=13,source_fingerprints=len(sources),internal_links=len(anchors),DOI_targets=5,GitHub_targets=5,screening_counts=totals,accepted_states=len(ok),render='LibreOffice Writer'),indent=2))
