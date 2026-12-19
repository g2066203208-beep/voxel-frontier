"""Run from this directory. Needs Python 3.11+, PyMuPDF, lxml. Reads artifacts only."""
from pathlib import Path as P
from zipfile import ZipFile
from lxml import etree as e
from hashlib import sha256
import fitz,json,re,csv
def digest(x):return sha256(x.read_bytes()).hexdigest()
def read(x):return json.loads(P(x).read_text('utf-8-sig'))
def pdf(name,meta):
 info=read('print/'+name+'_pages.json')
 a=P('deliver',name+'.docx');b=P('deliver',name+'.pdf')
 assert digest(a)==info['docx_sha256'] and digest(b)==info['pdf_sha256']
 assert info['source_sha256']==digest(meta)
 assert not info['missing_or_duplicated'] and not info['toc_mismatch']
 with ZipFile(a) as z:
  assert not z.testzip()
  t=e.fromstring(z.read('word/document.xml'))
  assert len(t.xpath("//*[local-name()='oMath']"))==len(info['formulas'])
  assert not any('comments' in n for n in z.namelist())
 doc=fitz.open(b);txt=[p.get_text() for p in doc]
 assert len(txt)==len(info['pages']) and all(v.strip() for v in txt)
 for p in txt:
  assert not re.search(r'错误[!！]|Error!|未定义书签|引用源未找到|[a-zA-Z]:\\Users\\',p)
 if name=='Thesis':
  assert len(info['formulas'])==66 and len(info['toc'])==110
  assert all(v['center_ink_px']>0 for v in info['formulas'])
  src=read(meta);ch=src['chapters']
  assert len(ch)==7 and len(ch[-1]['blocks'][11:])==78
  assert all(x in ''.join(txt).replace(' ','') for x in ['0.417%','6.85%','7.72%','6.74%','5.39%','4.28%','2.1349','109.55'])
  assert [v['id'] for v in read('print/source_to_print.json')['figures']]==[v['id'] for c in ch for v in c['blocks'] if v.get('figure_asset')]
 else:
  assert all('A%02d'%i in ''.join(txt).replace(' ','') for i in range(1,47))
 return len(txt)
def main():
 f=P('../../../../public/thesis-studio/editor-data/manuscript-advisor-v31.json')
 print('Thesis',pdf('Thesis',f));print('Advisor',pdf('Advisor',P('ADVISOR_REQUIREMENTS_MASTER.csv')))
 deck=P('deliver/Advisor.pptx');assert digest(deck)==read('talk/qa_final.json')['finalSha256']
 with ZipFile(deck) as z:
  assert z.testzip() is None
  for root in ['slides/slide','notesSlides/notesSlide']:
   assert len([p for p in z.namelist() if re.match(r'ppt/'+root+r'[0-9]+\.xml$',p)])==15
 print('PPTX 15 slides + 15 notes')
 for p in sorted(P('deliver').iterdir()):print(digest(p),p.name)
if __name__=='__main__':main()
