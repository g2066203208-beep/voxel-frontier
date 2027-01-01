"""Read back a finished V34 package and the linked reproducibility folder.
Usage: python verify_book.py path/to/record-validation [--save]
Requires PyMuPDF. An additional verification against Writer is recorded by vector_press.py.
"""
from pathlib import Path as P
import sys,zipfile,hashlib,collections,json,csv,re,io
from xml.etree import ElementTree as ET
import fitz
r=P(__file__).resolve().parents[2];q=r/'quality';e=r/'source'/'evidence';lab=P(sys.argv[1]).resolve()
def get(f):return json.loads(P(f).read_text(encoding='utf-8-sig'))
def table(p):
 with P(p).open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def safe(base,rel):
 f=(base/rel).resolve()
 assert base in f.parents and f.is_file(),f
 return f
def savetable(dst,A):
 with dst.open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.DictWriter(f,list(A[0]),lineterminator='\n');w.writeheader();w.writerows(A)
# Integrity of source figures and per-block numerical evidence.
new=table(e/'source_listing.csv');drefs={v['file']:v for v in new}
assert len(drefs)==len(new)
for n,v in drefs.items():
 p=safe(lab,n)
 assert p.stat().st_size==int(v['bytes'])and sha(p)==v['sha256'],n
blocks=table(e/'derived_blocks.csv')
for b in blocks:
 for n in b['source_list'].split('|'):
  if n:assert n in drefs,n
info=get(e/'book.json');count=get(e/'layout_counts.json');man=get(r/'source/manuscript.json')
chapter=man['chapters'];whole=[b for c in chapter for b in c['blocks']]
assert len(chapter)>=7 and man['publication_state']=='review_only'
assert sum(b['kind']=='h2'for b in whole)==34 and sum(b['kind']=='h3'for b in whole)==86
for item in whole:
 assert not re.search(r'@[a-zA-Z_0-9]+@|TBD|TODO|占位符',item['text'])
art=table(e/'figures.csv');tabs=table(e/'tables.csv');equations=table(e/'equations.csv')
assert len(art)==71 and len(tabs)==101 and len(equations)==122
assert len(table(e/'bibliography.csv'))==133
for a in art:
 assert sha(safe(r/'source',a['image']))==a['sha256']
 if a['vector']:assert sha(safe(r/'source',a['vector']))==a['vector_sha256']
 if a['id'].startswith('v34-'):assert safe(r,a['inputs']).is_file(),a['inputs']
m=get(q/'Thesis.numbers.json');loc=get(q/'Thesis.pages.json')
assert loc==get(r/'paper/print/page_cache.json') and len(loc)==127
for k,L in [('fig',art),('tab',tabs),('eq',equations)]:
 assert len(m[k])==len(L)
 for x in L:assert int(x['pdfPage'])==int(m[k][x['number']]),(k,x['number'])
# Native Word elements and internal links.
doc=r/'release/Thesis.docx';pdf=r/'release/Thesis.pdf'
with zipfile.ZipFile(doc)as z:
 assert z.testzip()is None
 x=ET.fromstring(z.read('word/document.xml'))
 assert not any(f.endswith('vbaProject.bin')for f in z.namelist())
 assert all('file:' not in z.read(f).decode('utf-8')for f in z.namelist() if f.endswith('.rels'))
 tags=collections.Counter(n.tag.split('}')[-1]for n in x.iter())
 assert tags['tbl']==len(tabs) and tags['drawing']==len(art)+1 and tags['oMath']==len(equations),tags
 W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
 bookmarks={n.get(W+'name')for n in x.iter(W+'bookmarkStart')}
 anchors=[n.get(W+'anchor')for n in x.iter(W+'hyperlink')if n.get(W+'anchor')]
 assert not set(anchors)-bookmarks
 data=ET.fromstring(z.read('docProps/core.xml'))
 assert not any((v.text or '').strip()for v in data.iter() if v.tag.endswith('creator') or v.tag.endswith('lastModifiedBy'))
# Count drawn forms, not the shared resources dictionary. A vector plot is
# a displayed PDF Form XObject and does not appear under Page.get_image_info.
pr=get(q/'press.json')
assert pr['sha256']==sha(pdf) and pr['maximum_channel_difference_outside_panels_72dpi']==0
draws=table(q/'vector_comparison.csv')
assert len(draws)==sum(bool(a['vector'])for a in art)==39
assert all(.60<float(z['vector_ink'])/float(z['raster_ink'])<1.5 and float(z['mean_abs_RGB_72dpi'])<15 for z in draws)
checked=[];issues=get(q/'Thesis.issues.json')
assert not {k:len(v)for k,v in issues.items()if k not in ['short','captionImage']and v},str(issues)[:460]
with fitz.open(pdf)as b:
 assert not b.metadata['author'] and len(b)==pr['pages']==info['pages'] and len(b.get_toc())==127
 d=collections.Counter(int(x['pdfPage'])for x in art);vf=collections.Counter(int(x['page'])for x in draws)
 inside=outside=0
 for i,p in enumerate(b,1):
  txt=p.get_text()
  assert not any(x in txt for x in ['\ufffd','\x00','{{TBD}}'])
  images=len(p.get_image_info())
  vectors=len(re.findall(rb'/fzFrm\d+\s+Do\b',p.read_contents()))
  if i>7:assert d[i]==images+vectors and vf[i]==vectors,(i,d[i],images,vectors,vf[i])
  for link in p.get_links():
   if link['kind']==fitz.LINK_GOTO:
    inside+=1;assert 0<=link['page']<len(b)
   elif link['kind']==fitz.LINK_URI:
    outside+=1;assert link['uri'].startswith(('https://','http://'))
   else:raise ValueError((i,link))
  checked.append(dict(pdf=i,folio=i-7 if i>7 else '',figures=d[i],raster=images,vector=vectors,links=len(p.get_links()),short=int(i in [z[0]for z in issues.get('short',[])])))
 assert inside==info['pdfInternalLinkRects']and outside==info['pdfExternalLinkRects']
 assert set(vf)=={x[0] for x in issues.get('captionImage',[])}
assert sum(x['figures']for x in checked)==71
# Four input families were compared; different angle, event and onset indices are not i.i.d. observations.
summary=dict(source_files=len(drefs),added_blocks=len(blocks),checked_pages=len(checked),toc_fields=127,indexed_figures=71,vector_plots=39,
 raster_figures=32,unexplained_figure_discrepancies=0,tables=len(tabs),equations=len(equations),bibliography=133,
 short_pages=[x['pdf']for x in checked if x['short']],word_anchors=len(anchors),pdf_internal_links=inside,pdf_external_links=outside,
 docx_sha256=sha(doc),pdf_sha256=sha(pdf),success=True)
if '--save'in sys.argv:
 savetable(q/'page_inventory.csv',checked)
 (q/'release_audit.json').write_text(json.dumps(summary,indent=1)+'\n',encoding='utf-8')
elif (q/'release_audit.json').is_file():assert get(q/'release_audit.json')==summary
print(summary)
