import fitz, json,re,csv,hashlib
from PIL import Image,ImageDraw
from pathlib import Path
w=Path('work/v21');p=Path('outputs/学位论文修订V21');pdf=fitz.open(next(p.glob('*.pdf')))
norm=lambda s:re.sub(r'\s+','',s)
refs=set();per=[]
for idx,pg in enumerate(pdf):
 text=pg.get_text();cit=set()
 for z in re.findall(r'\[([\d ,，、–—-]+)\]',text):
  for a,b in re.findall(r'(\d+)(?:\s*[-–—]\s*(\d+))?',z):
   if not b or int(b)-int(a)<150:cit.update(range(int(a),int(b or a)+1))
 refs.update(cit)
 if idx%24==0:
  sheet=Image.new('RGB',(6*161,4*244),'#bbbbbb');draw=ImageDraw.Draw(sheet)
 pix=pg.get_pixmap(matrix=fitz.Matrix(.26,.26),alpha=False)
 im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
 x=idx%6*161;y=(idx%24//6)*244;sheet.paste(im,(x,y));draw.text((x+4,y+im.height+1),str(idx+1),fill='black')
 if idx%24==23 or idx+1==len(pdf):sheet.save(w/f'view-{idx//24}.jpg')
 per.append([idx+1,len(norm(text)),len(pg.get_images()),','.join(map(str,sorted(cit))),text.strip().split('\n')[0][:65]])
with (w/'page-index.csv').open('w',encoding='utf-8-sig',newline='') as f:
 wr=csv.writer(f);wr.writerow(['PDF页','非空白字符数','嵌入位图对象数（不含矢量图）','方括号文献编号候选','页首文字']);wr.writerows(per)
print('pages',len(pdf),'max numeric reference',max(refs))
