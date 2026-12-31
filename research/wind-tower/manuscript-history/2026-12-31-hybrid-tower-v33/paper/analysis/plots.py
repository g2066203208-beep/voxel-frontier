"""Plot saved response samples and lay out unaltered Abaqus images. All dimensions are CSS px at 1080 px width."""
from pathlib import Path as P
import csv,base64,math,html,sys,os
import resvg_py
root=P(__file__).resolve().parents[2];fig=root/'source'/'figures';ve=root/'source'/'vector';data=root/'paper'/'data'
fontdir=P(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
fonts=[str(fontdir/f) for f in ['simsun.ttc','simhei.ttf','times.ttf','timesbd.ttf','arial.ttf'] if (fontdir/f).exists()]
def rows(n):
 with (data/(n+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def start(h,name):
 global s
 s=[f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1080" height="{h}" viewBox="0 0 1080 {h}"><title>{html.escape(name)}</title><rect width="1080" height="{h}" fill="white"/>']
def export(n,vector=True):
 raw='\n'.join(s+['</svg>'])
 if vector:(ve/(n+'.svg')).write_text(raw,encoding='utf-8')
 png=resvg_py.svg_to_bytes(svg_string=raw,width=2700,skip_system_fonts=bool(fonts),font_files=fonts or None,font_family='SimSun')
 (fig/(n+'.png')).write_bytes(png)
 print(n,len(png))
ink='#151f28';steel='#1e567f';orange='#b34125';teal='#0c766e';grey='#d6dde1';g='#516270'
def num(v,n=2):return f'{v:.{n}f}'.replace('-','−')
def line(x,y,u,v,c=ink,w=2,d=''):
 style=(' stroke-dasharray="'+d+'"') if d else ''
 s.append(f'<line x1="{x:.2f}" y1="{y:.2f}" x2="{u:.2f}" y2="{v:.2f}" stroke="{c}" stroke-width="{w}"{style}/>')
def label(x,y,t,a='middle',fs=25,c=ink,cn=True,bold=False):
 face=('SimHei'if bold else 'SimSun') if cn else 'Times New Roman'
 s.append(f'<text x="{x:.1f}" y="{y:.1f}" fill="{c}" font-family="{face}" font-size="{fs}" text-anchor="{a}">{html.escape(str(t))}</text>')
def dot(x,y,c,size=6,t='o'):
 if t=='o':s.append(f'<circle cx="{x}" cy="{y}" r="{size}" fill="{c}" stroke="white" stroke-width="1"/>')
 if t=='s':s.append(f'<rect x="{x-size}" y="{y-size}" width="{2*size}" height="{2*size}" fill="white" stroke="{c}" stroke-width="3"/>')
 if t=='t':s.append(f'<path d="M{x},{y-size-1} L{x-size},{y+size-1} L{x+size},{y+size-1}Z" stroke="{c}" stroke-width="2" fill="{c}"/>')
def poly(xy,c,w=4,d=''):
 dash=(' stroke-dasharray="'+d+'"') if d else ''
 s.append('<polyline points="'+' '.join(f'{x:.4f},{y:.4f}'for x,y in xy)+f'" stroke="{c}" stroke-width="{w}" fill="none" stroke-linejoin="round"{dash}/>')
def gap():
 a=rows('gap_curve');r=[float(x['r'])for x in a];assert len(r)==502
 x=lambda v:105+891*(v-r[0])/(r[-1]-r[0]);y=lambda v:438-v*276
 start(530,'地震响应倍率连续变化时混凝土顶节合弯矩的峰值低估率')
 label(12,34,'峰值低估率（%）','start',25)
 for u,col,sty,lbl in [(363,orange,'','原选四段'),(620,steel,'12,7','补读一段')]:
  line(u,25,u+63,25,col,4,sty);label(u+78,33,lbl,'start',24)
 for t in [0,.25,.5,.75,1,1.25]:
  v=y(t);line(105,v,996,v,ink if t==0 else g if t==1 else grey,2 if t==1 or t==0 else 1.2,'8,6'if t==1 else '')
  label(91,v+8,num(t),'end',25,cn=False)
 line(105,93,105,438)
 m=max(a,key=lambda row:float(row['miss4_pct']))
 h=float(m['r']);assert abs(h-.4517122)<.00001
 for t in [r[0],h,r[-1]]:
  u=x(t);line(u,438,u,445)
  label(u,473,num(t,5),fs=26,cn=False)
 line(x(h),y(float(m['miss4_pct'])),x(h),438,g,1.5,'5,5')
 for k,c,sty in [('miss4_pct',orange,''),('miss5_pct',steel,'12,7')]:
  pts=[(x(float(v['r'])),y(float(v[k]))) for v in a];poly(pts,c,4.5,sty)
  for v in [a[0],a[-1],m]:dot(x(float(v['r'])),y(float(v[k])),c,7)
 label(x(h)-21,y(float(m['miss4_pct']))-12,'1.078%','end',26,orange,False)
 label(x(h)-18,y(float(m['miss5_pct']))+45,'0.952%','end',26,steel,False)
 label(985,y(1)-11,'1% 限值','end',24,g)
 label(552,518,'地震响应倍率 r',fs=26)
 export('interval_check')
def native():
 start(1360,'混凝土顶节的最大主应力与增厚前后对应点应力差')
 for i,(p,title) in enumerate([('C96A_WE_C31','（a）原塔最大主应力'),('C96_WE_diff_C31','（b）增厚后与原塔的最大主应力之差')]):
  source=(data/(p+'.png')).read_bytes()
  s.append(f'<image width="1080" height="630" x="0" y="{i*680}" xlink:href="data:image/png;base64,'+base64.b64encode(source).decode()+'"/>')
  label(540,i*680+661,title+'（MPa）',fs=30)
 export('joint_field',False)
def profile():
 a=rows('thickness_check')
 start(654,'法兰外区控制位置沿厚度的应力变化和原塔应力')
 specs=[('G624_WE',orange,'s','24 / 48','10,7'),('G648_WE',steel,'t','48 / 48','3,5'),('C96_WE',teal,'o','48 / 96','')]
 label(17,31,'钢塔 / 混凝土周向等分数','start',24)
 for j,(k,col,t,n,sty) in enumerate(specs):
  x=364+222*j;line(x,23,x+58,23,col,3,sty);dot(x+30,23,col,7,t);label(x+73,32,n,'start',26,ink,False)
 label(15,84,'距法兰底面高度（mm）','start',24)
 y=lambda u:552-u*4.43
 for l,r,xmin,xmax,ticks,key,ttl in [(92,498,0.,200.,[0,50,100,150,200],'A','（a）原塔等效应力（MPa）'),(620,1034,-.2,.6,[-.2,0,.2,.4,.6],'delta_MPa','（b）增厚后等效应力变化（MPa）')]:
  X=lambda v:l+(r-l)*(v-xmin)/(xmax-xmin)
  for z in [0,20,40,60,80,100]:
   yy=y(z);line(l,yy,r,yy,grey,1.3);label(l-13,yy+9,str(z),'end',25,cn=False)
  for u in ticks:
   xx=X(u);line(xx,109,xx,552,g if u==0 else grey,1.5,'7,6'if u==0 and xmin<0 else '')
   line(xx,552,xx,559);label(xx,586,num(u,1 if xmin<0 else 0),fs=25,cn=False)
  line(l,109,l,552);line(l,552,r,552)
  for k,col,t,n,sty in specs:
   arr=[v for v in a if v['case']==k];assert len(arr)==12
   pts=[(X(float(v[key])),y(float(v['height_mm'])))for v in arr];poly(pts,col,2.5,sty)
   for xx,yy in pts:dot(xx,yy,col,7 if t=='s'else 6 if t=='t'else 4.3,t)
  label((l+r)/2,634,ttl,fs=24)
 line(1003,166,944,87,g,1.6)
 label(934,87,'86.86 mm','end',25,g,False)
 export('joint_profile')
def pairbars():
 d=rows('volume_terms');records=[z for z in d if z['case'].endswith('_WE')and z['frame']=='237'and z['region']=='outer'];assert len(records)==4
 start(515,'同一时刻法兰外区最大等效应力与体积均值的变化')
 x=lambda n:267+760*(n+.5)/1.2
 for q in [-.4,-.2,0,.2,.4,.6]:
  line(x(q),90,x(q),416,ink if q==0 else grey,2 if q==0 else 1.3)
  label(x(q),450,num(q,1),fs=24,cn=False)

 label(30,32,'法兰层数 / 钢塔周向 / 混凝土周向','start',24)
 label(102,74,'网格划分',fs=24)
 label(x(-.23),74,'体积均值',fs=24,c=steel);label(x(.325),74,'最大值',fs=24,c=orange)
 for j,(k,n) in enumerate([('G324_WE','3 / 24 / 48'),('G624_WE','6 / 24 / 48'),('G648_WE','6 / 48 / 48'),('C96_WE','6 / 48 / 96')]):
  r,=[b for b in records if b['case']==k];v=134+j*80
  label(105,v+8,n,fs=28,cn=False)
  for name,col in [('d_mean',steel),('d_max',orange)]:
   t=float(r[name]);line(x(0),v,x(t),v,col,18)
   label(x(t)+(13 if t>0 else -13),v+8,('+' if t>0 else '')+num(t,3),'start' if t>0 else 'end',25,col,False)
 line(x(-.5),416,x(.7),416)
 label(x(.1),500,'增厚后与原塔的差值（MPa）',fs=25)
 export('flange_zone')
def zones19():
 start(1030,'19.20214 m/s风与EQ07组合126 s的法兰全板与外区')
 q={(x['case'],x['zone']):x for x in rows('p23_results')}
 for j,(zz,k,nm) in enumerate([('plate','','全板'),('outer','_outer','外区')]):
  for i,(t,a,st) in enumerate([('A100','A','原构造'),('IR120','B','内环加厚')]):
   data_blob=(data/('p23_'+t+'_C19_126_FLANGE_SOLID'+k+'.png')).read_bytes()
   x=i*545;y=515*j
   s.append(f'<image width="535" height="422.65" x="{x}" y="{y}" xlink:href="data:image/png;base64,'+base64.b64encode(data_blob).decode()+'"/>')
   label(x+267.5,y+454,'（'+'abcd'[2*j+i]+'）'+st+'，'+nm,fs=27)
   value=float(q['C19',zz]['peak_'+a+'_MPa'])
   label(x+267.5,y+491,f'{value:.3f} MPa',fs=30,cn=False)
 export('flange19',False)
if __name__=='__main__':
 gap();native();profile();pairbars();zones19()
