"""Two numerical figures from verified tabular data. Python standard library only."""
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
r=read('intervals')
p=sum(int(x['old']) for x in r);q=sum(int(x['joint']) for x in r)
fails=sum(float(x['old_pct'])>1 for x in r)
costs=sorted(int(x['add_locked'])for x in r if int(x['add_locked'])>0)
unfixed=fails;balance=q-p
for cost in costs:
 if cost>balance:break
 balance-=cost;unfixed-=1
assert balance==0 and (p,q,fails,unfixed)==(1483,1555,191,119)
same=[x for x in r if x['old']==x['joint']]
nmiss=sum(float(x['old_pct'])>1 for x in same)
assert nmiss==71 and len(same)==484
start(1160,434,'图 1　相同读取总量下的风震组合峰值遗漏')
label(36,45,'风震组合下的复核时段与漏峰',28,DARK,True)
label(36,82,'40、50 m/s 停驻风与双水平地震组合，共 630 组。每组核查三处截面弯矩和法兰内外区监测应力。',18,MUTE)
line(36,106,1124,106)
label(36,139,'选段方式',19,DARK,True);label(393,139,'总段数',19,DARK,True,'end')
label(448,139,'峰值低估超过 1% 的组数',19,DARK,True)
for j,(txt,tot,num,col) in enumerate([('先按粗帧选段',p,fails,ORANGE),('保留原段，最优增补 72 段',q,unfixed,ORANGE),('粗细帧同时选段',q,0,TEAL),('保留原段，补到全部达标',p+sum(costs),0,TEAL)]):
 y=177+51*j
 if j in (1,2):rect(26,y-26,1108,50,'#F0F6F7')
 label(36,y+6,txt,19,TXT,j==2)
 label(393,y+6,f'{tot:,}',20,DARK,j==2,'end')
 if num:rect(448,y-10,num*3,19,col)
 label(460+num*3,y+6,str(num),20,col,True)
line(448,152,448,350,'#859AA6',1.2)
line(36,365,1124,365)
label(36,405,'逐组读取段数也相同的 484 组中，超限由 71 组降至 0 组。',20,TEAL,True)
finish('time_budget')
r=read('native_envelope')
start(1160,495,'图 2　法兰外区最高值变化与各位置峰值变化的面积加权平均')
label(36,46,'构造调整后，法兰外区等效应力怎样变化',28,DARK,True)
label(36,81,'11.4 m/s 正常湍流风与七度设防候选地震 D05。按 541 个场时刻求各位置峰值，改后减原值。',18,MUTE)
rect(36,110,24,14,DARK);label(71,124,'外区最高值变化',18)
rect(316,110,24,14,TEAL);label(350,124,'各位置峰值变化的面积加权平均',18)
label(1118,124,'单位  MPa',18,MUTE,False,'end')
cx=692;sc=555
for i in range(-3,4):
 x=cx+sc*i/5;line(x,151,x,401,'#7794A3' if i==0 else GRID,1.5 if i==0 else 1)
 label(x,427,('0' if not i else f'{i/5:+.1f}'),16,MUTE,False,'middle')
for j,(key,txt) in enumerate([('F103844','法兰内悬臂加厚'),('STEEL40','钢塔底节加厚'),('CONC10','混凝土顶节加厚'),('C31C70','混凝土弹性模量提高')]):
 x=next(a for a in r if a['model']==key and a['zone']=='outer')
 y=182+62*j
 label(36,y+6,txt,19,DARK)
 for k,(v,c) in enumerate([(float(x['mod_peak'])-float(x['orig_peak']),DARK),(float(x['weighted_change']),TEAL)]):
  sy=y-11+k*22;startx=cx+min(0,v*sc)
  rect(startx,sy-7,abs(v*sc),14,c)
  label(cx+v*sc+(8 if v>0 else -8),sy+5,f'{v:+.3f}',16,c,True,'start' if v>0 else 'end')
line(36,446,1124,446)
label(36,478,'外区共 1,728 条厚向截线。各位置分别取峰，峰值发生时刻可以不同。',17,MUTE)
finish('outer_stress')
