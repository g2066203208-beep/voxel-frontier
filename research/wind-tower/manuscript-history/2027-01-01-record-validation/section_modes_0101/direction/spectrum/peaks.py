"""Two local windows of the *same* rotated input from the archived full time series."""
from pathlib import Path as P
import numpy as np,csv
from xml.sax.saxutils import escape
p=P(__file__).resolve().parent
with np.load(p/'paired_moments.npz')as f:
    t=f['shift_s']+np.arange(f['MNm'].shape[-1])*f['dt']
    m=np.hypot(f['MNm'][:,0,:],f['MNm'][:,1,:])
    assert f['direction']==156
ink='#172e4a';grid='#c7d1dc';red='#a6360c';blue='#004586'
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="580" viewBox="0 0 1600 580"><rect width="100%" height="100%" fill="white"/><g font-family="Microsoft YaHei">']
def lbl(x,y,a,sz=29,col=ink,anchor='middle',bold=400):
    s.append(f'<text x="{x}" y="{y}" font-weight="{bold}" font-size="{sz}" text-anchor="{anchor}" fill="{col}">{escape(str(a))}</text>')
def line(x,y,w,h,col=grid,th=2,dash='none'):
    s.append(f'<line x1="{x}" y1="{y}" x2="{w}" y2="{h}" stroke-width="{th}" stroke="{col}" stroke-dasharray="{dash}"/>')
def curve(xs,ys,col,ds):
    z=' '.join('%.2f,%.2f'%(u,v)for u,v in zip(xs,ys))
    s.append(f'<polyline points="{z}" stroke="{col}" stroke-width="5" stroke-dasharray="{ds}" stroke-linecap="round" stroke-linejoin="round" fill="none"/>')
def mark(x,y,col):
    s.append(f'<circle r="8" cx="{x}" cy="{y}" fill="{col}" stroke="white" stroke-width="2"/>')
lbl(10,41,'水平合弯矩增量（MN·m）',31,ink,'start',600)
for i,(name,c,dash)in enumerate([('90 阶参照',blue,'none'),('按频率取前 39 阶',red,'15 9')]):
    X=855+i*293
    line(X,31,X+73,31,c,5,dash);lbl(X+95,41,name,29,c,'start',600)
series=[];peakrows=[]
for j,(start,peak)in enumerate(((34.4,34.505),(108.28,108.38))):
    L=95+799*j;R=L+638
    bottom=450;top=85
    x=lambda z:L+(R-L)*(z-start)/.2
    y=lambda z:bottom-(bottom-top)*(z-43)/5
    for k in range(43,49):
        line(L,y(k),R,y(k));lbl(L-18,y(k)+9,k,28,ink,'end')
    for k in (0,1,2,3,4):
        u=start+.05*k
        line(x(u),bottom,x(u),bottom+12,ink)
        lbl(x(u),bottom+51,f'{u:.2f}',27)
    line(L,top,L,bottom,ink);line(L,bottom,R,bottom,ink)
    lbl((L+R)*.5,557,'（'+['a','b'][j]+'）绝对时间（s）',30)
    ix=np.where((t>=start-1e-9)&(t<=start+.2+1e-9))[0]
    assert len(ix)==41 and m[:2,ix].min()>43
    for i,(c,ds) in enumerate(((blue,'none'),(red,'15 9'))):
        curve(x(t[ix]),y(m[i,ix]),c,ds)
        who=ix[np.argmax(m[i,ix])]
        assert abs(t[who]-peak)<.005001
        if j==1-i:assert abs(t[who]-peak)<1.e-8
        peakrows.append([j+1,['ref90','frequency'][i],round(float(t[who]),3),m[i,who],int(who==m[i].argmax())])
        u=x(t[who]);v=y(m[i,who])
        v1=v-26 if i==0 else y(44.48)
        u1=u-83 if i==0 else u+45
        line(u,v,u1,v1,c,2.7);mark(u,v,c)
        lbl(u1+(-8 if i==0 else 8),v1+8,f'{m[i,who]:.3f}',30,c,'end' if not i else 'start',600)
    for q in ix:
        series.append([j+1,round(float(t[q]),3),*m[:,q]])
s.append('</g></svg>')
(p/'peaks.svg').write_text('\n'.join(s)+'\n','utf8')
with (p/'peak_windows.csv').open('w',encoding='utf8',newline='')as fh:
    w=csv.writer(fh,lineterminator='\n')
    w.writerow(['window','time_s','ref90','frequency','mass','section']);w.writerows(series)
with (p/'window_maxima.csv').open('w',encoding='utf8',newline='') as fh:
    w=csv.writer(fh,lineterminator='\n')
    w.writerow(['window','method','local_time_s','local_MNm','is_global_peak']);w.writerows(peakrows)
try:import resvg_py
except ImportError:print('Run with resvg-py for the PNG version')
else:(p/'peaks.png').write_bytes(resvg_py.svg_to_bytes(svg_path=str(p/'peaks.svg'),width=1900))
