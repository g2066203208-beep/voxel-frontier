from pathlib import Path as P
from collections import Counter
from hashlib import sha256
from zipfile import ZipFile
from lxml import etree as E
import json,re
from pypdf import PdfReader
d=P(__file__).resolve().parent
ms=d/'manuscript-advisor-v31.json'
binary=d
if not ms.is_file():
 binary=d.parent/'deliver'
 ms=d.parents[4]/'public/thesis-studio/editor-data/manuscript-advisor-v31.json'
m=json.loads(ms.read_text('utf8'))
bs=[b for c in m['chapters'] for b in c['blocks']]
assert len(bs)==len(set(b['id'] for b in bs))==997
a=m['online_revision']['review52_04']
out={'version':a['version'],'issue_comment':a['comment'],'base':a['base_commit'],'input_sha256':a['source_sha256'],'blocks':len(bs),'by_chapter':{c['title']:len(c['blocks']) for c in m['chapters']},'freq_checked':list(a['modal_frequency_raw']),'files':{}}
for k,v in a['modal_frequency_raw'].items():
 b=next(z for z in bs if z['id']==k)
 for val in v['Hz']:assert val not in str(b)
for path in [ms,binary/'Thesis.docx',binary/'Thesis.pdf',binary/'Advisor.docx',binary/'Advisor.pdf',binary/'Advisor.pptx']:
 r={'sha256':sha256(path.read_bytes()).hexdigest(),'size':path.stat().st_size};out['files'][path.name]=r
 if path.suffix=='.json':s=str(m['chapters'])
 elif path.suffix=='.pdf':
  pdf=PdfReader(path);r['pages']=len(pdf.pages);s=''.join(p.extract_text() for p in pdf.pages)
  assert not ('错误!' in s or 'Error!' in s)
 else:
  with ZipFile(path) as z:
   assert z.testzip() is None
   if path.suffix=='.docx':
    root=E.fromstring(z.read('word/document.xml'))
    s=''.join(root.itertext())
    for tag in ('oMath','drawing','tbl','bookmarkStart'):r[tag]=len(root.xpath('//*[local-name()=$tag]',tag=tag))
   else:
    slides=[n for n in z.namelist() if re.fullmatch('ppt/slides/slide[0-9]+.xml',n)]
    notes=[n for n in z.namelist() if re.fullmatch('ppt/notesSlides/notesSlide[0-9]+.xml',n)]
    assert len(slides)==len(notes)==11
    r['slides']=len(slides);r['speaker_notes']=len(notes)
    for n in notes:
     note=E.fromstring(z.read(n));tx=''.join(note.itertext())
     assert 'Sources' in tx and 'Notes' in tx and len(note.xpath('//*[local-name()="buChar"]'))>=2
    s=''.join(''.join(E.fromstring(z.read(n)).itertext()) for n in slides)
 vals=['0.1540','0.1546','0.5269','0.5723','0.535%','0.417%','22.34%','29.38%','0.9541','0.9421','1.0102','0.74892348','37.08%','45.26%','0.652485','1.8565','2.0483','36.47%']
 if path.suffix!='.pptx':vals+=['0.312711','0.1278','0.9250']
 r['missing_display_values']=[v for v in vals if v not in re.sub(r'\s+','',s)]
 print(path.name,r['missing_display_values'])
 assert not r['missing_display_values']
(d/'verification.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
