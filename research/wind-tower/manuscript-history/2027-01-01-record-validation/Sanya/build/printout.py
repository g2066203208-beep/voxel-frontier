"""Create an isolated read-only proof using Writer or Impress and save all pages for review."""
import json,sys,subprocess,shutil,hashlib,os
from pathlib import Path as P
import fitz
def export(source,name,scale=1.0,proofonly=False):
 s=P(source).resolve();d=(P(__file__).resolve().parents[1]/'private'/name)
 d.mkdir(exist_ok=True,parents=True)
 pdf=d/(s.stem+'.pdf')
 if s.suffix.lower()=='.pdf':pdf=s
 else:
  mode='impress' if s.suffix=='.pptx' else 'writer'
  opt={'UseLosslessCompression':{'type':'boolean','value':'true'},'ReduceImageResolution':{'type':'boolean','value':'false'},'ExportBookmarks':{'type':'boolean','value':'true'},'ExportNotesPages':{'type':'boolean','value':'false'},'UseTaggedPDF':{'type':'boolean','value':'false'}}
  args=[shutil.which('soffice.com')or shutil.which('soffice'),'-env:UserInstallation='+(d/'proof_lo').as_uri(),'--headless','--norestore','--nolockcheck','--convert-to','pdf:'+mode+'_pdf_Export:'+json.dumps(opt,separators=(',',':')),'--outdir',str(d),str(s)]
  assert args[0] and s.is_file()
  subprocess.run(args,check=True,timeout=300)
  assert pdf.is_file() and pdf.stat().st_mtime>=s.stat().st_mtime-1
 pages=[]
 with fitz.open(pdf)as book:
  for i,p in enumerate(book,1):
   text=p.get_text()
   assert all(k not in text for k in ['\ufffd','DUMMY_PLACEHOLDER'])
   words=p.get_text('words')
   off=[w[:5]for w in words if w[0]<-.2 or w[1]<-.2 or w[2]>p.rect.width+.2 or w[3]>p.rect.height+.2]
   pages.append(dict(page=i,w=p.rect.width,h=p.rect.height,n=len(text),bounds=off,text=text))
   p.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False).save(str(d/('p%02d.png'%i)))
  print('pages',len(book),'bytes',pdf.stat().st_size,'bounds',sum(len(u['bounds']) for u in pages))
 (d/'review.json').write_text(json.dumps(pages,ensure_ascii=False,indent=1),encoding='utf-8')
 if proofonly:return
 if s.suffix.lower()!='.pdf':shutil.copyfile(pdf,s.with_suffix('.pdf'))
if __name__=='__main__':export(sys.argv[1],sys.argv[2],float(sys.argv[3]),'proof' in sys.argv[4:])
