"""Generate the R07 moment example directly from signed moment components. python gap_plot.py source_v32"""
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
import sys,numpy as np
z=np.load(Path(sys.argv[1])/'inputs/moments.npz')
case='W50S02M_R07_180_50'
e=z['R07'][:,0,:]
w=z['W50S02M'][80:80+len(e),0,:]
chosen4=next(i for i in read('grid_test') if i['case']==case and i['grid_size']=='33')
cert5=next(i for i in read(str(Path(sys.argv[1])/'results/mixed_blocks')) if i['case']==case)
s4=list(map(int,chosen4['grid_blocks'].split()))
s5=list(map(int,cert5['picked'].split()))
gap=next(i for i in read('grid_witness') if i['case']==case and i['n']=='33' and i['method']=='grid')
low,xstar,high=[float(gap[k]) for k in ('left_grid','witness_r','right_grid')]
def calc(x):
    y=np.linalg.norm(w-x*e,axis=1)
    full=max(y);a=max(y[s4]);b=max(y[s5])
    return [x,full,a,b,100*(1-a/full),100*(1-b/full),50.+y.argmax()*.25]
data=[calc(t) for t in sorted(set([*np.linspace(low,high,501),xstar]))]
test=calc(xstar)
assert test[4]>1 and max(a[5] for a in data)<1 and data[0][4]<1 and data[-1][4]<1
assert len(s4)==4 and set(s4)<set(s5) and (set(s5)-set(s4))=={238}
with open('gap_curve.csv','w',encoding='utf-8',newline='') as f:
    dw=csv.writer(f,lineterminator='\n')
    dw.writerow('r full_MNm fixed4_MNm full5_MNm miss4_pct miss5_pct controlling_time_s'.split())
    dw.writerows(data)
start(1200,574,'混凝土顶节弯矩峰值的漏读出现在两个取值之间')
label(36,46,'两个相邻倍率都通过，区间内仍漏掉了混凝土顶节弯矩峰值',29,DARK,True)
label(36,82,'50 m/s 停驻风，第 2 号风场，偏航 −8°　｜　双水平地震记录 R07 反向，风启动 50 s 后起震',19,MUTE)
left,right,top,bot=92,755,166,459
X=lambda x:left+(x-low)/(high-low)*(right-left)
Y=lambda y:bot-y*(bot-top)/1.25
label(39,133,'峰值低估率（%）',18,DARK,True)
for i,(s,col) in enumerate([('按 33 个倍率选 4 段',ORANGE),('补 1 段后',TEAL)]):
    t=[364,604][i];line(t,128,t+32,128,col,4);label(t+42,134,s,17,col,True)
for y in [0,.25,.5,.75,1.,1.25]:
    yy=Y(y)
    if y!=1:line(left,yy,right,yy)
    else:items.append(f'<line x1="{left}" x2="{right}" y1="{yy}" y2="{yy}" stroke="{DARK}" stroke-dasharray="7,5" stroke-width="2"/>')
    label(78,yy+6,f'{y:.2f}',16,DARK if y==1 else MUTE,y==1,'end')
for x in (low,xstar,high):
    xx=X(x);line(xx,top,xx,bot,GRID,1)
    label(xx,489,f'{x:.5f}',17,DARK if x==xstar else MUTE,x==xstar,'middle')
for k,c in ((4,ORANGE),(5,TEAL)):
    pts=' '.join(f'{X(i[0]):.2f},{Y(i[k]):.2f}' for i in data)
    items.append(f'<polyline points="{pts}" fill="none" stroke="{c}" stroke-width="3.5" stroke-linejoin="round"/>')
    for a in [data[0],test,data[-1]]:
        items.append(f'<circle cx="{X(a[0])}" cy="{Y(a[k])}" r="4.8" fill="{c}"/>')
label((left+right)/2,525,'地震响应倍率 r',18,DARK,False,'middle')
label(738,Y(1)-12,'1% 限值',16,DARK,True,'end')
label(X(xstar),Y(test[4])-17,f'{test[4]:.3f}%',18,ORANGE,True,'middle')
line(806,129,806,516,GRID,1.6)
label(838,156,f'r = {xstar:.5f}',21,DARK,True)
label(838,194,'混凝土顶节合弯矩增量（MN·m）',17,MUTE)
for i,(s,v,c) in enumerate([('全部存档时刻',test[1],DARK),('选取 4 段',test[2],ORANGE),('补至 5 段',test[3],TEAL)]):
    y=238+i*47
    label(838,y,s,20,c);label(1156,y,f'{v:.3f}',23,c,True,'end')
line(838,357,1158,357)
label(838,397,'峰值出现在 109.75 s。',19,DARK,True)
label(838,434,'补读 109.50 s 的弯矩后，',18,TXT)
label(838,467,f'低估率降至 {test[5]:.3f}%。',18,TXT)
label(838,505,'图中仅显示两个取值之间的区间。',17,MUTE)
finish('gap_curve')
print(test)
