"""Populate the PAGEREF cached display values without relying on Word recalculation when viewing."""

from pathlib import Path as P
import re,json,sys
import pypdfium2 as pdfium
from lxml import etree as E
from zipfile import ZipFile,ZIP_DEFLATED
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

out=P(sys.argv[1])
doc=pdfium.PdfDocument(out/'Thesis.pdf')
f=out/'Thesis.docx'
with ZipFile(f) as z:
 x=E.fromstring(z.read('word/document.xml'))
 fields=x.xpath('//w:fldSimple',namespaces={'w':qn('w:r')[1:-2]})
 def n(s):return re.sub(r'\s+','',s)
 names={n(''.join(v.getparent().itertext())):v for v in fields}
 assert len(names)==len(fields)
 seen={}
 for i,pg in enumerate(doc):
  text=pg.get_textpage().get_text_bounded()
  for line in text.splitlines():
   v=re.fullmatch(r'^(.+?)\.{2,}([IVX]+|[0-9]+)$',n(line))
   if not v:continue
   if v[1] in names:seen[v[1]]=v[2]
  if i>15:break
 if len(seen)!=len(names):
  print('unresolved',set(names)-set(seen));sys.exit(1)
 for k,v in seen.items():
  p=names[k];g=OxmlElement('w:r');h=OxmlElement('w:t');h.text=v;g.append(h);p.append(g)
 dst=f.with_name('cached.docx')
 with ZipFile(dst,'w',compression=ZIP_DEFLATED,compresslevel=4) as w:
  for nm in z.namelist():
   w.writestr(nm,z.read(nm)if nm!='word/document.xml' else E.tostring(x,encoding='utf-8',xml_declaration=True,standalone=True))
dst.replace(f)
print('cached',len(seen))
