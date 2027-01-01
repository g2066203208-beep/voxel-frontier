"""Recheck the 1/3 meeting files with Python only. Run from any working directory."""
from pathlib import Path as P
import hashlib,json,sys,zipfile,xml.etree.ElementTree as ET,re,csv
root=P(__file__).resolve().parents[1]
lab=root.parent
def get(p):return json.loads(P(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def inside(p):
 p=p.resolve()
 assert lab in p.parents and p.is_file(),p
 return p
def count(m,prefix):return len([x for x in m if re.fullmatch(prefix+r'\d+\.xml',x)])
data=get(root/'data/report_data.json')
for p,d in data['sha256'].items():assert sha(inside(lab/p))==d,p
out={'proof_files':len(data['sha256']),'presentations':[]}
for kind,ext,n in [('core','pptx',29),('detail','pptx',45),('methods','docx',17)]:
 stem='Sanya_0103_'+kind
 a=get(root/'quality'/(stem+'_audit.json'))
 f=root/'release'/(stem+'.'+ext);q=f.with_suffix('.pdf')
 assert sha(f)==a[ext+'_sha256'] and sha(q)==a['pdf_sha256'] and a['pages']==n
 assert q.read_bytes()[:5]==b'%PDF-'
 rec={'path':f.relative_to(lab).as_posix(),'file':sha(f),'pdf':sha(q),'pages':n}
 with zipfile.ZipFile(f) as ar:
  assert ar.testzip()is None
  names=ar.namelist()
  assert not any(s.endswith('.bin') and 'vbaProject' in s for s in names)
  for nm in names:
   if nm.endswith('.rels'):
    s=ET.fromstring(ar.read(nm))
    assert not any(t.get('Target','').lower().startswith('file:')for t in s)
  if ext=='pptx':
   assert count(names,'ppt/slides/slide')==count(names,'ppt/notesSlides/notesSlide')==n
   assert count(names,'ppt/(?:slides/)?charts/chart')==a['native_charts']
   assert a['notes_and_sources_verified'] and a['source_hashes_verified']==len(data['sha256'])
   assert len(a['slides'])==n and all(t['bounds']==0 for t in a['slides'])
   rec.update(tables=a['tables'],charts=a['native_charts'],checked_cells=a['workbook_cells'])
   out['presentations'].append(rec)
  else:
   assert a['headings_present']==126 and a['december_items']==36 and not a['bounds_errors']
   rec.update(verified_texts=a['docx_paragraphs_and_cells_in_pdf'],headings=a['headings_present'])
   out['handout']=rec
assert [int(z)for z in re.findall(r'^\|(\d+)\|',(root/'DECEMBER_REPLY.md').read_text(encoding='utf-8'),re.M)]==list(range(1,37))
c=data['time_coverage'];m=next(u for u in c if u['group']=='WE')
assert m['both']+m['U_only']==m['topU']==18 and m['local_only']+m['both']==m['C31_rotation']==319
assert m['both']+m['U_only']+m['local_only']+m['neither_but_possible']==m['possible']==352
assert m['possible']+m['impossible']==m['n']==378 and m['exact_tick']==2
r=data['roles'];d=data['effect']
assert all(abs(d[l]['Ct']-k)<.0005 for l,k in [('A90_B90',-.291),('UA9_UB9',-.280)])
assert abs(d['A90_B90']['Fo']-.549)<.0005 and abs(d['UA9_UB9']['Fo']+1.180)<.0005
assert abs((r['UA9']['gap']-r['A90']['gap'])-43.932)<.0005
assert abs(d['UA9_UB9']['gap']-d['A90_B90']['gap']+.015)<.0005
assert all(z['stats']['Ct_diff']['down']==21 and z['stats']['C22avg_diff']['down']==21 for z in data['grid'])
v=data['windE']
assert abs(v['W']+v['E']-v['WE']-60.907)<.0005 and abs(v['W098_E130']-156.048)<.0005
out['readback']='verified'
dest=root/'quality'/'release_checks.json'
if '--save'in sys.argv:dest.write_text(json.dumps(out,indent=1,ensure_ascii=False)+'\n',encoding='utf-8')
elif dest.is_file():assert get(dest)==out
print('Verified',len(data['sha256']),'recorded sources, presentation files, handout and selected comparisons.')
