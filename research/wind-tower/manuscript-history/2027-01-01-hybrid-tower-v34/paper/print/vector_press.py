"""Embed the source vector drawings. Does not change pagination or the editable Word file.
python vector_press.py path/to/proof/Thesis.pdf V32_print
"""
from pathlib import Path as P
import fitz,json,xml.etree.ElementTree as ET,sys,re,io,hashlib,os,csv
from reportlab.pdfgen import canvas
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from reportlab.lib.colors import toColor
import numpy as np
root=P(__file__).resolve().parents[2]
proof=P(sys.argv[1]);v32=P(sys.argv[2]);out=root/'release/Thesis.pdf'
data=root/'source';quality=root/'quality';quality.mkdir(exist_ok=True)
old=fitz.open(v32/'release/Thesis.pdf')
def vsections(base):
 for c in json.loads((base/'source/manuscript.json').read_bytes())['chapters']:
  for v in c['blocks']:
   if v.get('equation_latex'):yield None
   if v['kind']=='figure':
    s=P(v['figure_asset']).stem
    if (base/'source/vector'/(s+'.svg')).is_file():yield s
seq=list(vsections(v32))
omap={int(n[5:]):ref for ref,n,p,_ in old[7].get_xobjects()if not p}
assert len(seq)==len(omap)==130
origin={}
for k,s in enumerate(seq):
 if s is None:continue
 # Use just the original vector plot, without its original page, heading or annotation.
 for folder,ext in [('figures','.png'),('vector','.svg')]:
  assert (data/folder/(s+ext)).read_bytes()==(v32/'source'/folder/(s+ext)).read_bytes()
 x=int(old.xref_get_key(omap[k],'Resources/XObject/fullpage')[1].split()[0])
 l,b,w,h=map(float,old.xref_get_key(x,'BBox')[1][1:-1].split())
 assert l==b==0
 page=old.new_page(width=w,height=h)
 old.xref_set_key(page.xref,'Resources','<< /XObject << /Original %s 0 R >> >>'%x)
 q=old.get_new_xref();old.update_object(q,'<<>>');old.update_stream(q,b'q /Original Do Q')
 page.set_contents(q)
 origin[s]=(old,page.number,'V32 vector')
fontdir=P(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
faces={'SimSun':'simsun.ttc','Times New Roman':'times.ttf'}
for f,fn in faces.items():
 pdfmetrics.registerFont(TTFont(f,str(fontdir/fn),subfontIndex=0))
def drawn(name):
 # The three new SVGs contain only untransformed primitive paths and single-line text.
 r=ET.parse(data/'vector'/(name+'.svg')).getroot()
 w,h=map(float,[r.get('width'),r.get('height')])
 buf=io.BytesIO();c=canvas.Canvas(buf,pagesize=(w,h),invariant=1,pageCompression=1)
 for e in r:
  tag=e.tag.split('}')[-1]
  if tag=='title':continue
  assert e.get('transform')is None
  t=lambda k:float(e.get(k,'0'))
  x=t('x');y=h-t('y')
  st=e.get('stroke','none');fi=e.get('fill','none')
  c.saveState()
  if st!='none':c.setStrokeColor(toColor(st));c.setLineWidth(t('stroke-width')or 1)
  if fi!='none':c.setFillColor(toColor(fi))
  flags={'fill':int(fi!='none'),'stroke':int(st!='none')}
  if e.get('stroke-dasharray'):c.setDash([float(u)for u in re.split('[, ]+',e.get('stroke-dasharray'))])
  if tag=='line':c.line(t('x1'),h-t('y1'),t('x2'),h-t('y2'))
  elif tag=='circle':c.circle(t('cx'),h-t('cy'),t('r'),**flags)
  elif tag=='rect':c.rect(x,y-t('height'),t('width'),t('height'),**flags)
  elif tag=='text':
   f=e.get('font-family')
   assert f in faces
   for ch in e.text:
    assert ord(ch) in pdfmetrics.getFont(f).face.charToGlyph,(f,ch)
   c.setFont(f,t('font-size'))
   {'start':c.drawString,'middle':c.drawCentredString,'end':c.drawRightString}[e.get('text-anchor','start')](x,y,e.text)
  elif tag in ('polyline','path'):
   pts=e.get('points')if tag=='polyline'else e.get('d')
   a=[float(v)for v in re.split('[MLZ, ]+',pts)if v]
   assert len(a)%2==0
   path=c.beginPath();path.moveTo(a[0],h-a[1])
   for j in range(2,len(a),2):path.lineTo(a[j],h-a[j+1])
   if pts.endswith('Z'):path.close()
   c.drawPath(path,**flags)
  else:raise AssertionError(tag)
  c.restoreState()
 c.showPage();c.save()
 return (fitz.open(stream=buf.getvalue(),filetype='pdf'),0,'V34 SVG'if name.startswith('v34_')else 'V33 SVG')
for name in ['interval_check','joint_profile','flange_zone','mode_compare']:origin[name]=drawn(name)
layout=json.loads((data/'evidence/layout_counts.json').read_text(encoding='utf-8'))
for svg in sorted((data/'vector').glob('v34_*.svg')):
 origin[svg.stem]=drawn(svg.stem)
assert len(origin)==layout['vectors']
figs=[v for ch in json.loads((data/'manuscript.json').read_bytes())['chapters']for v in ch['blocks']if v['kind']=='figure']
doc=fitz.open(proof)
ctr=0;seen=[];dropped=set()
for pn in range(1,len(doc)):
 page=doc[pn]
 info=page.get_image_info()
 if not info:continue
 ids=page.get_contents();assert len(ids)==1
 text=page.read_contents();cmd=list(re.finditer(rb'/(Im\d+)\s+Do',text))
 assert len(cmd)==len(info)
 repl=[]
 for match,pic in zip(cmd,info):
  v=figs[ctr];ctr+=1
  stem=P(v['figure_asset']).stem
  rect=fitz.Rect(pic['bbox']);w,h=pic['width'],pic['height']
  assert abs(rect.width/rect.height*h/w-1)<.004
  if stem not in origin:continue
  src,j,method=origin[stem];box=src[j].rect
  assert abs(box.width/box.height*rect.height/rect.width-1)<.005,(stem,rect,box)
  repl.append((match,rect,src,j))
  dropped.add(match.group(1).decode())
  seen.append([pn+1,v['id'],v['text'].split('　')[0][1:],stem,method,list(rect)])
 if not repl:continue
 for match,_,_,_ in reversed(repl):text=text[:match.start()]+b' '+text[match.end():]
 doc.update_stream(ids[0],text)
 for _,rect,src,j in repl:
  page.show_pdf_page(rect,src,j,keep_proportion=True,overlay=True)
assert len(seen)==len(dropped)==layout['vectors'] and ctr==layout['figure']
# Remove unused thumbnail XObjects only from the original shared image dictionary.
used={n.decode()for p in doc for n in re.findall(rb'/(Im\d+)\s+Do',p.read_contents())}
assert not used & dropped
for p in doc:
 res=doc.xref_get_key(p.xref,'Resources')
 if res[0]!='xref':continue
 rnum=int(res[1].split()[0]);xd=doc.xref_get_key(rnum,'XObject')
 if xd[0]=='xref':
  q=int(xd[1].split()[0])
  for n in dropped:
   if doc.xref_get_key(q,n)[0]=='xref':doc.xref_set_key(q,n,'null')
 elif xd[0]=='dict':
  for n in dropped:
   if doc.xref_get_key(rnum,'XObject/'+n)[0]=='xref':doc.xref_set_key(rnum,'XObject/'+n,'null')
doc.save(out,garbage=3,deflate=True,deflate_fonts=True,use_objstms=1)
doc.close();old.close()
a=fitz.open(proof);b=fitz.open(out)
assert a.get_toc()==b.get_toc() and len(a)==len(b)
def links(doc):
 return [(p.number,q['kind'],q.get('page'),q.get('uri'))for p in doc for q in p.get_links()]
ll=links(a);assert ll==links(b)
def render(page):
 pix=page.get_pixmap(matrix=fitz.Matrix(1,1),alpha=False)
 return np.frombuffer(pix.samples,dtype='uint8').reshape(pix.height,pix.width,3).astype('int16')
rows=[];outmax=0
for i in range(len(a)):
 x=render(a[i]);y=render(b[i]);diff=np.abs(x-y)
 for pn,idx,tag,stem,method,box in seen:
  if i+1!=pn:continue
  l,t,r,bot=fitz.Rect(box).irect
  avg=float(diff[t:bot,l:r].mean())
  ink1=float((255-x[t:bot,l:r]).mean())
  ink2=float((255-y[t:bot,l:r]).mean())
  assert ink1>.6 and .60<ink2/ink1<1.5 and avg<15,(stem,ink1,ink2,avg)
  rows.append([tag,pn,idx,stem,method,round(ink1,4),round(ink2,4),round(avg,4)])
  diff[t-2:bot+2,l-2:r+2]=0
 outmax=max(outmax,int(diff.max()))
assert outmax==0,outmax
with (quality/'vector_comparison.csv').open('w',encoding='utf8',newline='')as f:
 w=csv.writer(f);w.writerow(['figure','page','id','file','source','raster_ink','vector_ink','mean_abs_RGB_72dpi']);w.writerows(rows)
result=dict(pages=len(b),toc=len(b.get_toc()),links=len(ll),vectors=len(rows),worst_mean_abs_figure_difference_72dpi=max(r[-1]for r in rows),maximum_channel_difference_outside_panels_72dpi=outmax,sha256=hashlib.sha256(out.read_bytes()).hexdigest())
print(result)
(quality/'press.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
