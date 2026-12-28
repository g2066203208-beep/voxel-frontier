import pypdfium2 as pf
from pypdf import PdfReader
import hashlib
from pathlib import Path
pdf=pf.PdfDocument('final_tables.pdf')
print('pdf pages',len(pdf))
for i,pg in enumerate(pdf):
    pg.render(scale=2).to_pil().save('final%d.png'%(i+1))
d=PdfReader('final_tables.pdf')
for p in d.pages:
    print('fonts', [str(f.get_object()['/BaseFont']) for f in p['/Resources']['/Font'].values()])
    print(p.extract_text()[-120:])
for n in ['final_tables.docx','final_tables.pdf']:print(n,hashlib.sha256(Path(n).read_bytes()).hexdigest())
orig=pf.PdfDocument('tables.pdf')
a=orig[0].render(scale=2).to_pil().tobytes()
b=pdf[0].render(scale=2).to_pil().tobytes()
print('page 1 identical to single page:',a==b)

