"""Render paired RotD50 and target from the checked CSV without interpolation of peak values."""
import csv
from pathlib import Path
d=Path(__file__).resolve().parent
a=[r for r in csv.DictReader((d/'spectrum.csv').open(encoding='utf8')) if r['scenario']=='I7R' and r['eq']=='EQ07']
t=[float(r['T_s']) for r in a]
tr=[float(r['CD_target_ms2']) for r in a]
v=[float(r['rotD50_ms2']) for r in a]
rat=[float(r['ratio'])*100 for r in a]
assert t==sorted(t) and max(v+tr)<6 and max(rat)<180
z=['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="732" viewBox="0 0 1120 732">','<rect width="1120" height="732" fill="white"/>','<g font-family="Microsoft YaHei,Noto Sans CJK SC,sans-serif" fill="#213746">']
def text(x,y,s,size=18,an="start",b=400):
    z.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{b}" text-anchor="{an}">{s}</text>')
def line(x1,y1,x2,y2,c='#d6dbdd',w=1,extra=''):
    z.append(f'<line x1="{x1}" x2="{x2}" y1="{y1}" y2="{y2}" stroke="{c}" stroke-width="{w}" {extra}/>')
def poly(seq,fn,c,ex=''):
    pts=' '.join(f'{x(u):.2f},{fn(y):.2f}' for u,y in zip(t,seq))
    z.append(f'<polyline points="{pts}" fill="none" stroke="{c}" stroke-width="3" {ex}/>')
x=lambda t:94+108*t
y=lambda v:365-45*v
g=lambda r:640-1.2*r
c1,c2='#184571','#bb461f'
text(28,37,'EQ07 地震动反应谱与原构造模态周期',26,b=600)
text(1090,35,'7 度罕遇研究情景　输入谱阻尼比 5%',18,'end')
text(28,77,'(a) 拟加速度 / (m·s⁻²)',19)
line(660,71,707,71,c1,3,'stroke-dasharray="8,5"')
text(720,77,'目标谱',17)
line(805,71,852,71,c2,3)
text(865,77,'双水平记录 RotD50',17)
text(28,404,'(b) RotD50 与目标谱的比值 / %',19)
text(1064,404,'阴影表示原构造 0.2T₁～T₁ 诊断频带',16,'end')
lo,hi=min(float(r['T_s']) for r in a if r['in_band']=='True'),max(float(r['T_s']) for r in a if r['in_band']=='True')
z.append(f'<rect x="{x(lo)}" y="{g(180)}" width="{x(hi)-x(lo)}" height="216" fill="#e7f1f4"/>')
for i in range(10):
    line(x(i),y(6),x(i),y(0))
    line(x(i),g(180),x(i),g(0))
    text(x(i),666,str(i),17,'middle')
for n in range(7):
    line(x(0),y(n),x(9),y(n));text(79,y(n)+6,n,17,'end')
for n in range(0,181,30):
    line(x(0),g(n),x(9),g(n));text(79,g(n)+6,n,17,'end')
line(x(0),g(100),x(9),g(100),c1,2,'stroke-dasharray="8,5"')
poly(tr,y,c1,'stroke-dasharray="8,5"');poly(v,y,c2);poly(rat,g,c2)
for p,s,tx,ty in [(.4,'特征周期 40.38%',x(.4)+50,614),(3.18613,'3.186 s　130.24%',x(3.18613)+32,454),(hi,'原构造首阶 115.39%',x(hi)+7,447)]:
    j=t.index(p)
    line(tx-4,ty-4,x(p),g(rat[j]),'#354958',1)
    z.append(f'<circle cx="{x(p)}" cy="{g(rat[j])}" r="4.5" fill="{c2}"/>')
    text(tx,ty,s,16,b=600)
text(582,695,'周期 T / s',19,'middle')
text(30,724,'采用 BF8 首阶周期 6.22705 s 定幅。6 s 后按等位移延拓。折线连接离散计算值。',15)
z.extend(['</g>','</svg>'])
(d/'I7R_EQ07.svg').write_text('\n'.join(z)+'\n',encoding='utf8')
