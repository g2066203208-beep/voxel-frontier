"""Independent review of actual V31-R52-04 PDF and Word. No source modification."""
from pathlib import Path
import pymupdf as fitz, hashlib, json, re, csv, zipfile, collections
from PIL import Image, ImageOps, ImageDraw
from lxml import etree
ROOT=Path("research/wind-tower/manuscript-history/2026-12-18-followup")
OUT=ROOT/"independent-review/pages"
OUT.mkdir(parents=True,exist_ok=True)
pdf=ROOT/"deliver/Thesis.pdf"; docx=ROOT/"deliver/Thesis.docx"
expected=json.loads((ROOT/"document/verification.json").read_text())["files"]
for path in (pdf,docx):
    assert path.stat().st_size==expected[path.name]["size"]
    assert hashlib.sha256(path.read_bytes()).hexdigest()==expected[path.name]["sha256"]
d=fitz.open(pdf); assert len(d)==114
meta=[]; texts=[]; thumbs=[]
for i,page in enumerate(d,1):
    text=page.get_text(sort=True).encode("utf-16","surrogatepass").decode("utf-16","replace")
    texts.append(text)
    blocks=page.get_text("dict")["blocks"]
    spans=[s for b in blocks if b["type"]==0 for l in b["lines"] for s in l["spans"] if s["text"].strip()]
    rect=page.rect
    overflow=[s["text"][:100].encode("utf-16","surrogatepass").decode("utf-16","replace") for s in spans if not rect.contains(fitz.Rect(s["bbox"]))]
    images=page.get_image_info()
    captions=re.findall(r"(?m)^\s*([图表]\s*\d+[-－—]\d+[^\n]*)",text)
    headings=re.findall(r"(?m)^\s*((?:第[一二三四五六]章[^\n]*|[1-6]\.\d+(?:\.\d+)?\s+[^\n]*))",text)
    meta.append(dict(page=i,characters=len(re.sub(r"\s","",text)),images=len(images),headings=headings,captions=captions,text_outside_page=overflow,replacement_characters=text.count("�"),width=rect.width,height=rect.height))
    pix=page.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False)
    im=Image.frombytes("RGB",[pix.width,pix.height],pix.samples)
    im.thumbnail((800,1130),Image.Resampling.LANCZOS)
    thumbs.append(im)
    if i%4==0 or i==len(d):
        first=i-len(thumbs)+1
        sheet=Image.new("RGB",(1640,2320),"#dbe2e9")
        draw=ImageDraw.Draw(sheet)
        for j,x in enumerate(thumbs):
            xx=(j%2)*820+10;yy=(j//2)*1160+20
            sheet.paste(x,(xx,yy))
            draw.text((xx+5,yy-15),f"PDF PAGE {first+j}",fill="black")
        sheet.save(OUT/f"pages_{first:03d}_{i:03d}.jpg",quality=79,optimize=True)
        thumbs=[]
for n in range(0,len(d),5):
    (OUT/f"text_{n+1:03d}_{min(n+5,len(d)):03d}.txt").write_text("\n\n".join(f"===== PDF PAGE {k+1} =====\n"+texts[k] for k in range(n,min(n+5,len(d)))),encoding="utf-8")
with zipfile.ZipFile(docx) as z:
    ns={"w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main","m":"http://schemas.openxmlformats.org/officeDocument/2006/math"}
    xml=etree.fromstring(z.read("word/document.xml"))
    paras=["".join(p.xpath(".//w:t/text()",namespaces=ns)) for p in xml.xpath("//w:body/w:p",namespaces=ns)]
    headings=[p for p in paras if re.match(r"^(第[一二三四五六]章|[1-6]\.\d+(?:\.\d+)?\s)",p)]
    w=dict(math=len(xml.xpath("//m:oMath",namespaces=ns)),tables=len(xml.xpath("//w:tbl",namespaces=ns)),drawings=len(xml.xpath("//w:drawing",namespaces=ns)),paragraphs=len(paras),headings=headings)
    (OUT/"word_paragraphs.txt").write_text("\n".join(paras),encoding="utf8")
receipt=dict(pdf_sha256=hashlib.sha256(pdf.read_bytes()).hexdigest(),docx_sha256=hashlib.sha256(docx.read_bytes()).hexdigest(),pages=len(d),page_metrics=meta,word=w,scope="Original PDF rendered and per-page text extracted; human/model visual review and academic interpretation separate. No new Word rendering.")
(OUT/"receipt.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding="utf-8")
print("PASS",len(d),"actual PDF pages;",len(list(OUT.glob("*.jpg"))),"rendered contact sheets;",w["math"],w["tables"],w["drawings"])
