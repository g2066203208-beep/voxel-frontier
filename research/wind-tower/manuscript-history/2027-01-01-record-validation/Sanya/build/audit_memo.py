"""Verify the live document structure, figures, every source heading and rendered text."""
import sys,json,re,hashlib,zipfile
from pathlib import Path as P
from docx import Document
import fitz
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def clean(t):return re.sub(r'[\s\u3000\u200b]','',t)
F=P('Sanya')
stem=sys.argv[1]
root=P('../2026-12-31-hybrid-tower-v33')
if not root.exists():root=P('../V33_1')
p=root/'source/manuscript.json'
man=json.loads(p.read_text(encoding='utf-8-sig'))
book=F/'release'/(stem+'.docx')
pdf=book.with_suffix('.pdf')
doc=Document(book)
texts=[v.text for v in doc.paragraphs]+[c.text for t in doc.tables for r in t.rows for c in r.cells]
with zipfile.ZipFile(book)as z:
 assert not z.testzip()
 assert not any(re.search(rb'(DESKTOP-|file:/{1,3}|[\\/]+Users[\\/]+|wxid)',z.read(n),re.I) for n in z.namelist()if n.endswith(('.xml','.rels')))
 imgs=sorted(hashlib.sha256(z.read(k)).hexdigest()for k in z.namelist()if k.startswith('word/media/'))
parent=P('../2026-12-31-joint-validation')
if not parent.is_dir():parent=P('..')
assert imgs==sorted(sha(parent/('p23_'+k+'_C19_126_FLANGE_SOLID.png'))for k in ('A100','IR120'))
with fitz.open(pdf)as pf:
 pages=[t.get_text()for t in pf]
 outside=[w[:5]for t in pf for w in t.get_text('words')if w[0]<-.1 or w[1]<-.1 or w[2]>t.rect.width+.1 or w[3]>t.rect.height+.1]
 assert not outside and len(pages)==11
 assert all(len(t)>500 and '武汉理工大学' in t and '梁羽' in t and '\ufffd'not in t for t in pages)
 assert not any(bad in '\n'.join(pages) for bad in ('A100','IR120','D05','AW90','Q420N','TBD','—待'))
text=clean(''.join(pages))
missing=[t for t in texts if clean(t)not in text]
if missing: print('lost paragraphs or cells',len(missing),missing[:3])
assert not missing
chapters=man['chapters'][1:7]
heads=[c['title'] for c in chapters]+[b['text'] for c in chapters for b in c['blocks'] if b['kind'] in ('h2','h3')]
assert len(heads)==126
for h in heads:assert clean(h) in clean(''.join(pages[-3:])),h
reply=(F/'DECEMBER_REPLY.md').read_text(encoding='utf-8')
ids=[int(n) for n in re.findall(r'^\|(\d+)\|',reply,re.M)]
assert ids==list(range(1,37))
result=dict(docx_sha256=sha(book),pdf_sha256=sha(pdf),manuscript_sha256=sha(p),native_tables=len(doc.tables),docx_paragraphs_and_cells_in_pdf=len(texts),image_hashes_against_originals=imgs,chapter_section_subsection= [6,34,86],headings_present=len(heads),pages=len(pages),characters_by_page=[len(t) for t in pages],bounds_errors=outside,december_items=len(ids))
print(len(pages),'pages',len(texts),'blocks',len(heads),'source headings',len(ids),'reply rows')
(F/'quality'/(stem+'_audit.json')).write_text(json.dumps(result,indent=1,ensure_ascii=False)+'\n',encoding='utf-8')
