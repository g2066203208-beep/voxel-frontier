"""Publication figure from the fixed-count and nested-prefix comparisons. No solver or editing."""
from check import *
from xml.sax.saxutils import escape
paper='#ffffff';ink='#19324c';muted='#415a70';grid='#d9e2eb';pal=['#334d77','#c46925','#008378']
name=['按频率','按水平有效质量','按结合部弯矩贡献']
rules=['frequency','mass','section']
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1470" height="685" viewBox="0 0 1470 685"><rect width="1470" height="685" fill="white"/><g font-family="Microsoft YaHei" fill="'+ink+'">']
def line(x,y,x2,y2,col=grid,stroke=1,dashed=''):
 s.append('<path d="M%g %g L%g %g" fill="none" stroke="%s" stroke-width="%g" %s/>'%(x,y,x2,y2,col,stroke,dashed))
def txt(x,y,msg,size=19,c=ink,w='normal',a='start'):
 s.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{a}" fill="{c}" font-weight="{w}">{escape(str(msg))}</text>')
def trace(xx,yy,color):
 pts=' '.join('%.2f,%.2f'%(x,y)for x,y in zip(xx,yy))
 s.append('<polyline stroke-linejoin="round" stroke-width="3.3" stroke="'+color+'" fill="none" points="'+pts+'"/>')
def space(a,b,x,y,vx,vy):
 for z in vy:
  line(a,y(z),b,y(z));txt(a-14,y(z)+7,z,18,muted,a='end')
 for z in vx:
  line(x(z),550,x(z),557,muted,1.4);txt(x(z),581,z,18,muted,a='middle')
 line(a,550,b,550,muted,1.4);line(a,180,a,550,muted,1.4)
txt(35,44,'过渡法兰中面合弯矩峰值与 90 阶结果的差异',31,w='bold')
for j,st in enumerate(name):
 x=[392,597,893][j];line(x,86,x+46,86,pal[j],4);txt(x+57,94,st,21)
txt(40,136,'(a) 同取 32 个振型，误差分布不同',23,w='bold')
txt(760,136,'(b) 增加振型数量，最大误差会反复升降',23,w='bold')
x0=lambda t:99+t*100
y0=lambda t:550-t*3.7
x1=lambda t:813+(t-30)*10.
y1=lambda t:550-t*370/6
space(99,699,x0,y0,range(7),range(0,101,20));space(813,1413,x1,y1,range(30,91,10),range(7))
txt(99,166,'累计时段占比（%）',17,muted);txt(813,166,'最大绝对相对差（%）',17,muted)
line(x0(1),180,x0(1),550,'#81919f',1.7,'stroke-dasharray="6,5"');line(813,y1(1),1413,y1(1),'#81919f',1.7,'stroke-dasharray="6,5"')
t=load('A90_fixed.csv');cr=load('curves.csv')
for j,rule in enumerate(rules):
 a=sorted(num([r for r in t if r['rule']==rule and r['kind']=='WE'],'abs_pct'));assert len(a)==378
 xx=[99];yy=[550]
 for k,z in enumerate(a):
  xx.extend([x0(z)]*2);yy.extend([yy[-1],y0((k+1)*100/len(a))])
 trace(xx+[699],yy+[yy[-1]],pal[j])
 d=[r for r in cr if r['rule']==rule and r['model']=='A90'and r['group']=='WE']
 trace([x1(int(r['k']))for r in d],[y1(float(r['max_abs']))for r in d],pal[j])
 txt(361,346+j*40,'%s   %d 段'%(name[j],sum(q>1 for q in a)),19,pal[j])
txt(361,303,'绝对相对差超过 1% 的时段',19,ink,'bold')
line(x1(39),y1(.78),x1(50),344,muted,1.4)
txt(x1(50)+10,317,'保留 39 个振型',19,ink,'bold');txt(x1(50)+10,351,'弯矩贡献排序   0.782%',18,pal[2]);txt(x1(50)+10,381,'有效质量排序   0.673%',18,pal[1])
txt(399,620,'峰值绝对相对差（%）',19,a='middle');txt(1113,620,'保留的振型数',19,a='middle')
txt(40,662,'原塔，378 个风震时段。三种方法均保留前 30 阶，同频组整体计入。相邻有效取值以直线连接。',18,muted)
s.append('</g></svg>')
(root/'modes.svg').write_text('\n'.join(s),encoding='utf8')
