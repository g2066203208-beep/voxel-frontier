"""Python 3, PyMuPDF. Verify the reply against the archived thesis, not a changing URL."""
from pathlib import Path
import re, zipfile, json, hashlib, xml.etree.ElementTree as ET
import fitz
here=Path(__file__).resolve().parent
v=here.parents[1]
def compact(s):return re.sub(r'\s+','',s)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
src=v/'deliver/Thesis.pdf'
assert sha(src)==json.loads((v/'print/Thesis_pages.json').read_bytes())['pdf_sha256']
pdf=here/'Advisor-Reply.pdf'
word=here/'Advisor-Reply.docx'
thesis=fitz.open(src);d=fitz.open(pdf)
assert len(d)==3
assert not d.metadata['author']
n='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
with zipfile.ZipFile(word) as package:
    x=ET.fromstring(package.read('word/document.xml'))
    assert len(list(x.iter(n+'tbl')))==2
    assert len(list(x.iter(n+'hyperlink')))==18
    paragraphs=[compact(''.join(e.text or ''for e in p.iter(n+'t'))) for p in x.iter(n+'p')]
sent=compact(''.join(page.get_text() for page in d))
for para in paragraphs:
    if para: assert para in sent,para
labels=['1.3现有研究','图1-4','表2-9','图2-12','图2-13','表3-9','表4-13','图3-8','表3-24','表4-15','表4-1','表4-12','图4-16','表5-13','图5-11','图5-11','图5-12','表5-16']
urls=[r['uri'] for page in d for r in page.get_links()]
for url,k in zip(urls,labels,strict=True):
    assert '/V31-R52-08/Thesis.pdf#page=' in url
    j=int(url.split('=')[-1])
    assert k in compact(thesis[j-1].get_text()),(k,j)
for name in re.findall(r'\]\(([^)]+)\)',(here/'README.md').read_text('utf-8-sig')):
    if not name.startswith('https://'):assert (here/name).exists(),name
for f in [pdf,word]:print(f.name,sha(f))
print('pages',len(d),'tables',2,'matched paragraphs',len(paragraphs),'matched links',len(urls))

