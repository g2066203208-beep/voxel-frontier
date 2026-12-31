"""Build local-only page images for OCR of those pages that contained fewer than 16 normalized characters.
python prepare_ocr.py    (after text_screen.py; only the OCR inventory should be shared)
"""
from pathlib import Path as P
from text_screen import pdfpages,digest,write,pdf
import json,csv,hashlib,re
files=json.loads(P('private_index.json').read_text(encoding='utf8'))
lookup=list(csv.DictReader(open('corpus.csv',encoding='utf-8-sig')))
area=P('ocr_private')
area.mkdir(exist_ok=True)
index=[]
for rec in sorted(lookup,key=lambda r:int(r['length'])):
    if rec['duplicate_of'] or int(rec['below16'])==0:continue
    fid=rec['file_sha256'];f=P(files[fid])
    with f.open('rb') as src:
        assert hashlib.file_digest(src,'sha256').hexdigest()==fid
    pages=[q for q,lib in pdfpages(f)]
    assert len(pages)==int(rec['pages'])
    assert digest(''.join(pages).encode())==rec['normalized_sha256']
    short=[j for j,t in enumerate(pages) if len(t)<16]
    assert len(short)==int(rec['below16'])
    lng='zh-Hans-CN' if re.search(r'[\u3400-\u9fff]',f.stem) or sum(len(re.findall('[\u3400-\u9fff]',t)) for t in pages)>int(rec['length'])*.10 else 'en-US'
    doc=pdf.PdfDocument(str(f))
    for j in short:
        page=doc[j]
        scale=min(3.1,3050/max(page.get_size()))
        bmp=page.render(scale=scale,grayscale=True)
        png=bmp.to_pil()
        key=fid[:16]+'_'+str(j+1).zfill(4)
        target=area/(key+'.png')
        png.save(target,compress_level=1)
        index.append((key,fid,j+1,len(pages[j]),lng,png.width,png.height))
        png.close();bmp.close();page.close()
    doc.close()
    print(len(index),flush=True)
assert len(index)==149
write('ocr_index.csv',index,'local_id file_sha256 page previous_length language width height')
