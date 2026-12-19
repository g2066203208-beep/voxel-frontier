"""Verify the printed thesis/response against their actual inputs. Run after inspect_print.py."""
from pathlib import Path as P
import csv,json,re,sys,hashlib,os
from lxml import etree as E
from docx import Document
from docx.oxml.ns import qn

src,ledger,out=map(P,sys.argv[1:])
def read(f):return json.loads(f.read_text('utf-8-sig'))
def sha(b):return hashlib.sha256(b).hexdigest()
def h(f):return sha(f.read_bytes())
def flat(f):return [b for c in read(f)['chapters'] for b in c['blocks']]
def norm(s):
 s=re.sub(r'(?<![A-Za-z_])(p_t|M_P|J_G|J_T|F_[XYZ]|M_[XYZ])(?![A-Za-z_])',lambda x:x[0].replace('_',''),str(s))
 return re.sub(r'\s+','',s)
def mathxml(p):
 def shape(el):return (el.tag,el.text,sorted(el.attrib.items()),tuple(map(shape,el)))
 return shape(p._p.xpath('.//m:oMath')[0])
repo=P(os.getenv('REPO','../../repo'))
oldbase=P(os.getenv('OLD',repo/'research/wind-tower/manuscript-history/2026-12-18-followup/deliver/Thesis.docx'))
oldjson=P(os.getenv('OLD_JSON','../../docs/publish/manuscript-advisor-v31.json'))
ms=flat(src);old=Document(oldbase);d=Document(out/'Thesis.docx')
a=read(out/'qa/Thesis_pages.json');r=read(out/'advisorQA/Advisor_pages.json')
report=read(out/'source_to_print.json')
for stem,source,meta in [('Thesis',src,a),('Advisor',ledger,r)]:
 assert (meta['source_sha256'],meta['docx_sha256'],meta['pdf_sha256'])==(h(source),h(out/(stem+'.docx')),h(out/(stem+'.pdf')))
 assert not meta['suspect_text']
assert report['source_sha256']==h(src)
assert len(a['toc'])==len(a['headings'])==report['contents']
assert not a['toc_mismatch']
assert len(a['formulas'])==len(report['equations'])==a['structure']['oMath']
assert not a['missing_or_duplicated'] and all(x['center_ink_px']>28 for x in a['formulas'])
figures=0
for b,sh,meta in zip([b for b in ms if b.get('figure_asset')],d.inline_shapes,report['figures'],strict=True):
 ref=sh._inline.graphic.graphicData.pic.blipFill.blip.get(qn('r:embed'))
 assert meta['id']==b['id'] and sh._inline.docPr.get('descr')==b['text']
 assert meta['sha256']==sha(d.part.related_parts[ref].blob)
 figures+=1
cells=0
for b,table in zip([b for b in ms if b['kind']=='table'],d.tables[2:],strict=True):
 for row,wr in zip(b['rows'],table.rows,strict=True):
  for val,cell in zip(row,wr.cells,strict=True):
   assert norm(val)==norm(cell.text),(b['id'],val,cell.text)
   cells+=1
def equations(m,doc):
 return {(b['id'],b['equation_latex']):(norm(p.text),mathxml(p)) for b,p in zip([b for b in m if b.get('equation_latex')],[p for p in doc.paragraphs if p._p.xpath('.//m:oMath')],strict=True)}
base=equations(flat(oldjson),old)
printed=equations(ms,d)
for key,v in printed.items():assert base[key]==v,key
want=[(b['id'],norm(line))for b in ms[4:] if b['kind']!='table' and not b['id'].startswith('toc-') and b['text']!='致谢'for line in b['text'].splitlines()if line.strip()]
got=[norm(p.text)for p in d.paragraphs if p.text.strip() and not p._p.xpath('.//w:fldSimple')]
for (i,s),v in zip(want,got[got.index('摘要'):],strict=True):
 assert s==v,(i,s,v)
replies=list(csv.DictReader(ledger.read_text('utf-8-sig').splitlines()))
at=norm(''.join(p.text for p in Document(out/'Advisor.docx').paragraphs))
for x in replies:
 for field in ('编号','时标','发言及性质','原意转述','论文位置','落实答复'):
  assert norm(x[field]).rstrip('。；') in at,(x['编号'],field,x[field])
checks=dict(source_sha256=h(src),ledger_sha256=h(ledger),previous_docx_sha256=h(oldbase),previous_ms_sha256=h(oldjson),verified_text_lines=len(want),verified_inline_picture_blobs=figures,verified_table_cells=cells,verified_native_OMML=len(printed),verified_PAGEREF=len(a['toc']),verified_ledger_items=len(replies),thesis_pages=len(a['pages']),reply_pages=len(r['pages']))
print(checks)
(out/'verified_artifacts.json').write_text(json.dumps(checks,indent=2),'utf8')
