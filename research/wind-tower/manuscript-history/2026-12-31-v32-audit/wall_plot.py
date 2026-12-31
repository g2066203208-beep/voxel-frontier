"""Frame-by-frame plot for D05. python wall_plot.py"""
from pathlib import Path
from xml.sax.saxutils import escape
import csv
DARK='#112F45';TXT='#294656';TEAL='#08786F';ORANGE='#B35626';MUTE='#486475';GRID='#D8E2E7'
def read(p):return list(csv.DictReader(open(p+'.csv',encoding='utf-8')))
def start(w,h,title):
 global items
 items=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img"><title>{title}</title><rect width="{w}" height="{h}" fill="white"/>','<g font-family="Microsoft YaHei, Noto Sans CJK SC, PingFang SC, sans-serif">']
def label(x,y,s,sz=19,color=TXT,b=False,anchor='start'):
 items.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{sz}" font-weight="{700 if b else 400}" fill="{color}" text-anchor="{anchor}">{escape(str(s))}</text>')
def line(x,y,a,b,col=GRID,w=1):
 items.append(f'<line x1="{x}" x2="{a}" y1="{y}" y2="{b}" stroke="{col}" stroke-width="{w}"/>')
def rect(x,y,w,h,c): items.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/>')
def finish(file):
 items.append('</g></svg>')
 Path(file+'.svg').write_bytes(('\n'.join(items)+'\n').encode())
r=[x for x in read('paired_detail') if x['model']=='CONC10']
upper={int(a['frame']) for a in read('upper_frames') if a['rank_by']=='orig_concrete'}
key=lambda a:int(a['frame']) in upper
assert len(r)==421 and len(upper)==22
ranking=sorted(r,key=lambda a:-float(a['base_local_MPa']))
assert all(map(key,ranking[:22]))
n=sum(float(x['change_outer_MPa'])>.0001 for x in r)
assert n==56 and all(float(x['change_local_MPa'])<-.0001 for x in r)
start(1200,610,'混凝土顶节加厚前后，法兰外区应力变化随原塔受拉水平而变')
label(34,46,'混凝土顶节加厚后，原塔受拉最强的 22 个时刻法兰外区应力均升高',28,DARK,True)
label(35,82,'顶节中部壁厚 457 → 467 mm　｜　11.4 m/s 正常湍流风与七度设防候选记录 D05　｜　起震后 421 个时刻',18,MUTE)
left,right,top,bot=95,792,160,487
X=lambda x:left+(x-10)/18*(right-left)
Y=lambda y:top+(.9-y)/2.6*(bot-top)
def dot(x,y,size,color,al=.9):
    items.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{size}" fill="{color}" fill-opacity="{al}" stroke="white" stroke-width="0.55"/>')
label(37,132,'法兰外区最大等效应力变化（MPa）',18,DARK,True)
dot(467,125,5,TEAL);label(480,131,'其余 399 帧',17,TXT)
dot(618,125,5,ORANGE);label(631,131,'原塔受拉最高的 22 帧',16,TXT)
for v in range(10,29,2):
    line(X(v),top,X(v),bot,GRID)
    label(X(v),bot+27,v,16,MUTE,False,'middle')
for v in (-1.5,-1.,-.5,0,.5):
    yy=Y(v)
    line(left,yy,right,yy,MUTE if v==0 else GRID,1.7 if v==0 else 1.)
    label(left-14,yy+6,f'{v:.1f}',16,MUTE,False,'end')
for row in sorted(r,key=key):
    dot(X(float(row['base_local_MPa'])),Y(float(row['change_outer_MPa'])),5 if key(row) else 3.9,ORANGE if key(row) else TEAL,.92 if key(row) else .63)
label(116,Y(0)-15,'外区应力升高',16,MUTE)
label(116,Y(0)+29,'外区应力降低',16,MUTE)
label((left+right)/2,552,'原塔混凝土顶节最大主拉应力（MPa）',18,DARK,False,'middle')
line(826,146,826,529,GRID,1.6)
label(854,172,'顶节主拉应力降幅',18,TXT)
label(854,211,'0.066～0.182 MPa',25,DARK,True)
label(854,243,'421 帧全都下降',18,TXT)
line(854,264,1167,264)
label(854,304,'法兰外区应力升高的帧数',19,DARK,True)
for i,(s,v) in enumerate([('全部时刻','56 / 421'),('受拉最高的 10%','32 / 43'),('受拉最高的 5%','22 / 22')]):
    yy=352+44*i
    label(854,yy,s,18,TXT)
    label(1162,yy,v,21,ORANGE if i==2 else DARK,True,'end')
label(854,490,'22 帧的外区应力增幅',18,TXT)
label(854,526,'0.220～0.725 MPa',24,ORANGE,True)
label(38,590,'每个点对应同一时刻改型与原塔的区域最大值之差。相邻时刻来自同一条时程，帧数不能换算为发生概率。',16,MUTE)
finish('wall_clock')
