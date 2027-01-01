"""Independent read-back and compact figure for the discussion note.
Run after check.py using the same output folder. Standard library only.
"""
from pathlib import Path as P
import csv,sys,statistics as st,hashlib,json,io,gzip,math
here=P(__file__).resolve().parent;base=P(sys.argv[1])
def read(n):return list(csv.DictReader((base/(n+'.csv')).open(encoding='utf-8-sig')))
def raw(n):return list(csv.DictReader(io.StringIO(gzip.decompress((here/(n+'.csv.gz')).read_bytes()).decode())))
def save(n,rows):
 with (base/(n+'.csv')).open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def shade(m,k,x,p):
 r=lookup[m,k,x]
 return 100*(1-float(r[p])/float(r['value']))
lookup={(r['model'],r['key'],r['metric']):r for r in raw('vectors')}
pairs=read('paired_wind');res=[];orders=[];same=[];common=[]
for m in ['A90','B90','S90','T90']:
 sub=[x for x in pairs if x['model']==m]
 assert len({r['key'] for r in sub})==378
 for x in sub:
  for part,key in [('wind',x['wind_reference']),('combined',x['key'])]:
   U=shade(m,key,'topU','peak_pair');M=shade(m,key,'MF','peak_pair')
   claim='wind_joint'if part=='wind'else'both_joint'
   assert int(x[claim])==int(abs(U)<=1 and M>10)
   for a in ['MF','topU']:
    for p in [2,30]:
     q=shade(m,key,a,'peak_pair'if p==2 else 'peak_30')
     assert abs(float(x[part+'_'+a+'_deficit'+str(p)+'_pct'])-q)<1e-8
 A={r['key']for r in sub if r['both_joint']=='1'}
 D={r['key'] for r in sub if abs(float(r['combined_MF_deficit30_pct']))>1}
 same.append(A)
 common.append({r['key'] for r in sub if abs(float(r['combined_MF_deficit30_pct']))>5})
 for s in ['ALL','W11','W25','W50']:
  rows=[x for x in sub if s=='ALL'or x['wind']==s]
  new=[x for x in rows if x['both_joint']=='1' and x['wind_joint']=='0']
  ones=[float(x['combined_MF_deficit30_pct'])for x in rows]
  res.append(dict(model=m,wind=s,n=len(rows),joint2=sum(x['both_joint']=='1'for x in rows),inherited=sum(x['both_joint']==x['wind_joint']=='1'for x in rows),newly_pass_U_only=sum(abs(float(x['wind_topU_deficit2_pct']))>1 and float(x['wind_MF_deficit2_pct'])>10 for x in new),newly_exceed_M_only=sum(abs(float(x['wind_topU_deficit2_pct']))<=1 and float(x['wind_MF_deficit2_pct'])<=10 for x in new),change_both=sum(abs(float(x['wind_topU_deficit2_pct']))>1 and float(x['wind_MF_deficit2_pct'])<=10 for x in new),max_U30_abs_pct=max(abs(float(x['combined_topU_deficit30_pct']))for x in rows),M30_over_1=sum(q<-1 for q in ones),M30_under_1=sum(q>1 for q in ones),M30_abs_5=sum(abs(q)>5 for q in ones),M30_max_abs_pct=max(map(abs,ones)),M30_median_abs_pct=st.median(map(abs,ones))))
 orders.append(dict(model=m,two_condition=len(A),thirty_condition=len(D),overlap=len(A&D),only_two=len(A-D),only_thirty=len(D-A)))
assert all(x==same[0]for x in same[1:]) and all(x==common[0]for x in common[1:])
print(orders);save('criterion_check',res);save('intersection',orders)
# Same-label differences computed in a different order. Also compare direct displacements at matched initial positions.
end=[r for r in raw('bearing')if r['frame']=='20'and r['row']=='6']
def gaps(key):
 f={(r['case'],r['node']):float(r[key])for r in end}
 N=sorted({r['node']for r in end});assert len(f)==864 and len(N)==216
 return [(f['finite',n]-f['original',n])-(f['finite_elastic',n]-f['elastic',n])for n in N]
for name in ['COPEN_mm','initial_pair_dy_mm']:
 q=gaps(name);report=[r for r in read('contact_by_ring')if r['frame']=='20'and r['row']=='6'and r['measure']==name][0]
 assert max(q)<0 and abs(st.mean(q)-float(report['interaction']))<1e-8
 print(name,min(q),st.mean(q),max(q))
assert all(float(r['CPRESS_MPa'])==0 for r in end)
# Draw data in fixed axes. The 90-mode record is the numerical comparator.
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1380" height="655" viewBox="0 0 1380 655"><rect width="1380" height="655" fill="white"/>']
ink='#152c40';red='#b34a2e';blue='#17679a';teal='#007963';gray='#486077';grid='#dce5eb'
def text(x,y,t,size=18,col=ink,a='middle',bold=400):
 svg.append(f'<text x="{x}" y="{y}" font-family="Microsoft YaHei, Noto Sans CJK SC, sans-serif" text-anchor="{a}" font-size="{size}" fill="{col}" font-weight="{bold}">{t}</text>')
def line(x,y,t,v,col=grid,w=1,d=''):
 svg.append(f'<line x1="{x}" y1="{y}" x2="{t}" y2="{v}" stroke="{col}" stroke-width="{w}" stroke-dasharray="{d or "none"}"/>')
def dot(x,y,c,rad=4):
 svg.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{rad}" fill="{c}" fill-opacity="0.72"/>')
text(50,46,'（a）塔顶位移与法兰弯矩的峰值差异',25,ink,'start',600)
text(750,46,'（b）预压末法兰各圈平均开距',25,ink,'start',600)
x0=110;y0=535;xx=lambda z:x0+529*z/4;yy=lambda z:y0-389*z/45
pts=[r for r in pairs if r['model']=='A90']
X=lambda r:abs(float(r['combined_topU_deficit2_pct']));Y=lambda r:float(r['combined_MF_deficit2_pct'])
maxx=max(map(X,pts));mlim=math.ceil(maxx);xx=lambda z:x0+530*z/mlim
assert max(map(Y,pts))<45 and min(map(Y,pts))>=0
for v in [0,10,20,30,40]:
 line(x0,yy(v),xx(mlim),yy(v));text(x0-13,yy(v)+6,v,17,gray,'end')
for v in range(0,mlim+1,max(1,math.ceil(mlim/7))):
 line(xx(v),y0,xx(v),yy(45));text(xx(v),y0+27,v,17)
line(x0,yy(10),xx(mlim),yy(10),gray,1.6,'7,5');line(xx(1),y0,xx(1),yy(45),gray,1.6,'7,5')
line(x0,yy(45),x0,y0,ink,1.5);line(x0,y0,xx(mlim),y0,ink,1.5)
text(108,127,'弯矩峰值低估率（%）',18,gray,'start')
for j,(w,name,c)in enumerate([('W11','11.4 m/s',blue),('W25','25 m/s',red),('W50','50 m/s',teal)]):
 dot(120+155*j,83,c,6);text(136+155*j,90,name,18,ink,'start')
 for z in pts:
  if z['wind']==w:dot(xx(X(z)),yy(Y(z)),c,3.9)
text(378,600,'塔顶位移峰值相对差的绝对值（%）',19)
text(377,636,'前两阶相对90阶，虚线为1%和10%的读数分档',16,gray)
x1=803;X2=lambda v:x1+(v-1)*100;Y2=lambda d:y0-d*389/24
for v in [0,5,10,15,20]:
 line(x1,Y2(v),X2(6),Y2(v));text(x1-12,Y2(v)+6,v,17,gray,'end')
for v in range(1,7):
 line(X2(v),y0,X2(v),Y2(24));text(X2(v),y0+27,v,17)
line(x1,y0,x1,Y2(24),ink,1.5);line(x1,y0,X2(6),y0,ink,1.5)
text(800,127,'外缘开距向内圈方向递减，单位为 mm',18,gray,'start')
a=[z for z in read('contact_by_ring')if z['measure']=='COPEN_mm'and z['frame']=='20'];assert len(a)==6
for j,(key,lab,col,d) in enumerate([('small_plastic','小变形弹塑性',red,''),('large_plastic','大变形弹塑性',red,'7,5'),('small_elastic','小变形弹性',blue,''),('large_elastic','大变形弹性',blue,'7,5')]):
 x=733+155*j;line(x,83,x+26,83,col,3,d);text(x+32,89,lab,16,ink,'start')
 xy=[(X2(int(z['row'])),Y2(float(z[key])))for z in a]
 for (x,y),(u,v) in zip(xy,xy[1:]):line(x,y,u,v,col,3,d)
 for x,y in xy:dot(x,y,col,4)
text(1056,600,'取样圈编号（内缘至外缘）',19)
text(1056,636,'每圈216个节点，圆周平均值，横轴按圈号排列',16,gray)
line(690,25,690,633,grid,1.5)
svg.append('</svg>')
(out:=base/'evidence.svg').write_text('\n'.join(svg),encoding='utf8')
print('x limit',mlim,'verified')