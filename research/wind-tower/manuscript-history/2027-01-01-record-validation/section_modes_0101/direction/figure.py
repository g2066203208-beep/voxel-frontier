"""Plot the relative peak difference and the two competing times. Run after verify.py."""
from pathlib import Path as P
from xml.sax.saxutils import escape
import numpy as np,math,csv
from verify import read,write
root=P(__file__).resolve().parent
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="660" viewBox="0 0 1600 660"><rect width="100%" height="100%" fill="white"/><g font-family="Microsoft YaHei">']
ink='#172f47';blue='#214c85';teal='#00796c';orange='#b95013';grid='#cbd5de'
def label(x,y,t,sz=26,col=ink,anc='start',w=400):
    s.append(f'<text x="{x:g}" y="{y:g}" fill="{col}" font-size="{sz}" font-weight="{w}" text-anchor="{anc}">{escape(str(t))}</text>')
def line(x,y,u,v,clr=grid,wd=1.6,dash=''):
    f=f' stroke-dasharray="{dash}"' if dash else ''
    s.append(f'<path d="M{x:g} {y:g}L{u:g} {v:g}" stroke="{clr}" stroke-width="{wd:g}"{f} fill="none"/>')
def dot(x,y,clr,rad=6.5):
    s.append(f'<circle cx="{x:g}" cy="{y:g}" r="{rad:g}" fill="{clr}" stroke="white" stroke-width="1.2"/>')
def path(x,y,c,wd=4,dash=''):
    f=f' stroke-dasharray="{dash}"' if dash else ''
    p=' '.join('%.3f,%.3f'%(u,v) for u,v in zip(x,y))
    s.append(f'<polyline points="{p}" stroke="{c}" fill="none" stroke-width="{wd:g}" stroke-linejoin="round"{f}/>')
def axes(x,y,xt,yt,xf,yf,l,r):
    for v in yt:
        line(l,y(v),r,y(v));label(l-16,y(v)+8,yf(v),24,ink,'end')
    for v in xt:
        line(x(v),548,x(v),556,ink,2);label(x(v),588,xf(v),24,ink,'middle')
    line(l,548,r,548,ink,2);line(l,146,l,548,ink,2)
    label((l+r)/2,640,'地震水平分量的旋转角度（°）',26,ink,'middle')
a=[v for v in read('angles.csv') if v['key']=='W50_30_7R06']
cross=read('crossing.csv')[1];xc=float(cross['deg']);yc=float(cross['M39_max'])
A=np.array([float(v['deg'])for v in a])
l,r=92,743
x=lambda t:l+(r-l)*t/360
y=lambda t:548-402*t/2.5
label(22,41,'（a）弯矩峰值相对差的绝对值（%）',30,ink,w=600)
axes(x,y,np.arange(0,361,60),np.arange(0,2.51,.5),lambda t:str(t),lambda t:f'{t:.1f}',l,r)
line(l,y(1.),r,y(1.),ink,1.9,'9 6')
for i,(m,name,color,dash)in enumerate([('frequency','按频率',blue,''),('mass','按有效质量',orange,'15 6'),('section','按截面弯矩',teal,'7 5')]):
    q=94+202*i;line(q,97,q+48,97,color,4,dash);label(q+60,106,name,23,color)
    b=np.array([abs(float(v[m+'_signed_pct']))for v in a])
    path(x(A),y(b),color,4.3,dash)
    if i==0:
        for t in (0,90,180,270):dot(x(t),y(b[np.where(A==t)[0][0]]),color,7)
ix=np.argmax([float(v['frequency_signed_pct'])for v in a])
peak=float(a[ix]['frequency_signed_pct']);dot(x(xc),y(peak),blue,7)
line(x(xc)-4,y(peak)-4,530,188,blue,1.8)
label(521,187,f'{xc:.3f}°，{peak:.3f}%',25,blue,'end',600)
label(l+10,y(1.)-13,'1% 比较值',23,ink)
label(804,41,'（b）前 39 阶在两个时刻的弯矩（MN·m）',30,ink,w=600)
q=np.load(root/'trace_frequency.npz');idx=[round((float(cross[n])-30)*200)for n in ('tA_s','tB_s')]
J=np.sort(np.append(np.linspace(304.4,305,241),xc))
w,a,b=q['mat'][:,:,idx]
M=np.linalg.norm(w+np.cos(np.deg2rad(J))[:,None,None]*a+np.sin(np.deg2rad(J))[:,None,None]*b,axis=1)
assert M.min()>47.12 and M.max()<47.18
write('competing.csv',[dict(deg=T,at_108p380_s=h,at_62p925_s=g)for T,(h,g)in zip(J,M)])
l,r=938,1532
x=lambda t:l+(r-l)*(t-304.4)/.6
y=lambda t:548-402*(t-47.12)/.06
axes(x,y,[304.4,304.6,304.8,305.0],[47.12,47.14,47.16,47.18],lambda t:f'{t:.1f}',lambda t:f'{t:.2f}',l,r)
for i,(name,col,dash) in enumerate([('108.380 s',blue,''),('62.925 s',orange,'14 7')]):
    line(967+i*292,97,1025+i*292,97,col,4,dash)
    label(1036+i*292,106,name,25,col)
    path(x(J),y(M[:,i]),col,4.5,dash)
line(x(xc),y(yc),x(xc),548,ink,1.7,'8 6');dot(x(xc),y(yc),ink,7)
line(x(xc)-6,y(yc)-7,1177,238,ink,1.6)
label(1171,228,f'{xc:.3f}°',25,ink,'end',600)
label(1171,265,f'{yc:.3f} MN·m',23,ink,'end')
s.append('</g></svg>')
out=root/'directions.svg'
out.write_text('\n'.join(s),'utf8')
if __name__=='__main__':
    try:import resvg_py
    except ImportError:print('Vector figure generated. Install resvg_py for the PNG.')
    else:(root/'directions.png').write_bytes(resvg_py.svg_to_bytes(svg_path=str(out),width=2000))
