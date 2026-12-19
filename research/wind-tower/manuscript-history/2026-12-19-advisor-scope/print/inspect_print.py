"""Check printed WPS PDFs against the structured manuscript, with individual formula crops.
The preview directory is local to the reviewer. Only JSON inventories are needed in the record.
"""
from pathlib import Path as P
from hashlib import sha256
from zipfile import ZipFile
import re,os,json,sys,subprocess,shutil
import numpy as np
import pypdfium2 as pdfium
from PIL import Image
from lxml import etree as E

def compact(s):
 return re.sub(r'\s+','',s)
def filehash(f):
 return sha256(P(f).read_bytes()).hexdigest()
def audited(docx,ms,out):
 docx=P(docx);out=P(out);out.mkdir(exist_ok=True,parents=True)
 pdf=docx.with_suffix('.pdf');d=pdfium.PdfDocument(pdf)
 bs=[b for c in json.loads(P(ms).read_text('utf-8-sig'))['chapters'] for b in c['blocks']]if docx.stem.startswith('Thesis') else []
 heads=[b for b in bs if b['kind'] in ['h1','h2','h3'] and b['text'] not in ('目录','致谢')]
 headtxt={compact(b['text']):b['id'] for b in heads}
 eqs={compact(b['text']):b['id'] for b in bs if b.get('equation_latex')}
 with ZipFile(docx) as z:
  assert z.testzip() is None
  root=E.fromstring(z.read('word/document.xml'))
  counts={tag:len(root.xpath('//*[local-name()=$tag]',tag=tag))for tag in ['oMath','drawing','tbl','bookmarkStart','sectPr']}
  if bs:
   assert counts['oMath']==len(eqs)
   assert counts['drawing']==sum(bool(b.get('figure_asset'))for b in bs)
  leaked=[]
  for k in z.namelist():
   if k.endswith('.xml') and k.startswith('word/'):
    tx=''.join(E.fromstring(z.read(k)).itertext())
    leaked.extend([(k,s)for s in ('武汉理工大学','10497','×××教授','填写AI工具名称','本部分内容如下','请填入','错误!','Error!') if s in tx])
 print(docx.name,'pages',len(d),counts,'check',leaked,flush=True)
 nums=[];eqsnip=[];pages=[];alltext=[];toc={};headloc={};matched=[]
 for j in range(len(d)):
  pg=d[j];tx=pg.get_textpage();s=tx.get_text_bounded().replace('\r','');pno=j+1
  alltext.append(s)
  if '目录' in s and pno<12:tocstart=j
  width,height=pg.get_size(); scale=2
  page=pg.render(scale=scale).to_pil().convert('RGB')
  im=page.convert('L');ink=np.asarray(im)<160
  box=ink[190:-190,176:-176]
  y,x=np.where(box)
  edges=[round((min(x)+176)/scale,1),round((min(y)+190)/scale,1),round((max(x)+176)/scale,1),round((max(y)+190)/scale,1)]if len(x)else []
  record=dict(page=pno,content_bounds_pt=edges,characters=len(compact(s)),ink_pixels=int(ink.sum()),equations=[])
  if os.getenv('SHEETS','1')=='1':
   page.resize((round(width),round(height)),Image.Resampling.LANCZOS).save(out/('p%03d.png'%pno))
  for line in s.split('\n'):
   h=compact(line)
   if h in headtxt and pno>2:headloc[headtxt[h]]=pno
   if h.startswith('硕士学位论文'):continue
   q=re.fullmatch(r'^(.+?)\.{2,}([0-9IVX]+)$',h)
   if q and q[1] in headtxt:toc[headtxt[q[1]]]=q[2]
  for label,uid in eqs.items():
   if label not in s:continue
   search=tx.search(label)
   while True:
    loc=search.get_next()
    if not loc:break
    start,l=loc;x0,b0,x1,t0=tx.get_charbox(start)
    if abs(x0-(471.25 if len(label)==5 else 465.85))>0.65:continue
    center=round((height-(b0+t0)/2)*scale)
    y0=max(0,center-60)
    y1=min(len(ink),center+60)
    left=round(width*scale/2)-220;right=min(round(x0*scale)-18,left+440)
    zone=ink[center-14:center+14,left:right]
    body_ink=int(zone.sum())
    if body_ink<28:print('CHECK',label,pno,body_ink,flush=True)
    snip=page.crop((144,y0,1048,y1))
    rec=dict(number=label,id=uid,page=pno,center_y_pt=round(center/2,2),x_pt=round(x0,2),center_ink_px=body_ink,pixel_sha256=sha256(snip.tobytes()).hexdigest())
    eqsnip.append((rec,snip));record['equations'].append(label);matched.append(uid)
  pages.append(record)
  pg.close()
 ns=9
 for off in range(0,len(eqsnip),ns):
  items=eqsnip[off:off+ns]
  img=Image.new('RGB',(904,124*len(items)),'#cccccc')
  for l,(rec,snip) in enumerate(items):img.paste(snip,(0,l*124))
  img.save(out/('equations%02d.png'%(off//ns+1)))
 (out/'pages.txt').write_text('\f'.join(alltext),'utf8')
 first=next((b for b in heads if b['text'] not in ('摘要','Abstract')),None)
 badtoc={}
 if first and first['id'] in headloc:
  delta=headloc[first['id']]-1
  for k,v in headloc.items():
   if v<=delta:continue
   if str(v-delta)!=toc.get(k):badtoc[k]=(v-delta,toc.get(k))
 missing=[n for n,v in eqs.items() if matched.count(v)!=1]
 report=dict(docx_sha256=filehash(docx),pdf_sha256=filehash(pdf),source_sha256=filehash(ms),structure=counts,suspect_text=leaked,pages=pages,formulas=[r for r,s in eqsnip],missing_or_duplicated=missing,headings=headloc,toc=toc,toc_mismatch=badtoc)
 (out/(docx.stem+'_pages.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
 print('equations',len(eqsnip),'exceptions',missing,'toc',len(toc),'heads',len(headloc),'toc mismatch',len(badtoc),'few chars',[(p['page'],p['characters']) for p in pages if p['characters']<75],flush=True)
 if os.getenv('POPPLER')=='1':
  subprocess.run(['pdftoppm','-r','72','-png',str(pdf),str(out/'pop')],check=True)
if __name__=='__main__':audited(*sys.argv[1:])
