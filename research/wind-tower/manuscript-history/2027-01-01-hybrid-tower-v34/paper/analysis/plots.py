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



import numpy as np
import gzip,json,shutil
lab=P(sys.argv[1]).resolve();data=lab
exported=root/'source'/'series'
def loadz(fn):
 with gzip.open(lab/fn,'rt',encoding='utf-8-sig',newline='') as fh:
  yield from csv.DictReader(fh)
def tabcsv(n,header,vals):
 with (exported/(n+'.csv')).open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(header);w.writerows(vals)
def lin(x0,x1,a,b):return lambda z:a+(float(z)-x0)*(b-a)/(x1-x0)
def grid(X,Y,horiz,vert,top,low=0,fs=22):
 a,b=horiz[0],horiz[-1]
 for y in vert:
  line(X(a),Y(y),X(b),Y(y),grey,1.45);label(X(a)-10,Y(y)+7,str(y),'end',fs,ink,False)
 for x in horiz:
  line(X(x),Y(low),X(x),Y(low)+7,ink,1.6);label(X(x),Y(low)+31,x,fs=fs,cn=False)
 line(X(a),Y(top),X(a),Y(low),ink,1.6);line(X(a),Y(low),X(b),Y(low),ink,1.6)
def legend(x,y,title,c,d='',fs=24):
 line(x,y-8,x+59,y-8,c,3.2,d);label(x+69,y,title,'start',fs)
def sample_peak(a,cols,k):
 out=set([0,len(a)-1])
 for b in range(0,len(a),k):
  v=a[b:b+k]
  for j in cols:
   out.update([b+int(np.argmax(v[:,j])),b+int(np.argmin(v[:,j]))])
 return a[np.array(sorted(out))]
def time_vectors():
 name='v34_moment';k=['t_s','mag_W','mag_E','mag_total','mag_scaled']
 a=np.array([[float(r[n])for n in k]for r in loadz('A90_wind_eq_curves.csv.gz')if r['key']=='W25_30_7D07'])
 assert len(a)==17980 and abs(a[:,3].max()-132.425)<.0005
 tabcsv(name,k,a)
 start(682,'原塔法兰中面弯矩增量')
 X=lin(30,120,85,1035);Y=lin(0,115,259,64);Z=lin(0,170,603,357)
 label(45,37,'弯矩增量（MN·m）','start',24)
 legend(566,37,'单风',steel);legend(788,37,'单震',orange)
 times=list(range(30,121,10))
 grid(X,Y,times,[0,25,50,75,100],115)
 grid(X,Z,times,[0,40,80,120,160],170)
 v=sample_peak(a,[1,2,3,4],18)
 for j,y,c,d in [(1,Y,steel,''),(2,Y,orange,''),(4,Z,orange,'9 6'),(3,Z,steel,'')]:
  poly([(X(t),y(q))for t,q in v[:,[0,j]]],c,2.25 if not d else 2.0,d)
  t,q=a[a[:,j].argmax(),[0,j]]
  dot(X(t),y(q),c,5.3,'s' if j in (1,3) else 'o')
 legend(111,335,'同步时程',steel,fs=22)
 legend(377,335,'风乘0.98，水平地震乘1.30',orange,'9 6',22)
 label(558,669,'时间（s）',fs=24)
 export(name)
def mode_pair():
 name='v34_modes'
 d=rows('A90_E_vector_split')
 z={k:{r['key']:100*float(r['fraction_bending'])for r in d if r['metric']==k and r['deg']=='8'}for k in ('topU','MF')}
 keys=['E_8'+i+('%02d'%j)for i in 'FDR' for j in range(1,8)]
 tabcsv(name,['key','topU_pct','M_pct'],[[k,z['topU'][k],z['MF'][k]]for k in keys])
 start(430,'原塔前两阶振型对峰值的投影占比')
 label(32,35,'投影占比（%）','start',24)
 for i,x,n,c,t in [(0,590,'塔顶位移',steel,'o'),(1,785,'法兰弯矩',orange,'s')]:
  dot(x,27,c,7,t);label(x+18,35,n,'start',24)
 Y=lin(-20,120,339,78)
 for i,h in enumerate(['多遇地震','设防地震','罕遇地震']):
  a=70+i*336;b=a+300;X=lin(.5,7.5,a,b)
  for v in range(-20,121,20):
   line(a,Y(v),b,Y(v),grey if v!=0 else g,1.5)
   if i==0:label(a-9,Y(v)+7,v,'end',22,ink,False)
  line(a,Y(120),a,Y(-20),ink,1.5)
  for j,key in enumerate(keys[i*7:i*7+7],1):
   x=X(j);y=Y(z['topU'][key]);w=Y(z['MF'][key]);line(x,y,x,w,g,1.5,'4 4')
   dot(x,y,steel,6.7,'o');dot(x,w,orange,6,'s')
   label(x,Y(-20)+27,j,fs=23,cn=False)
  label((a+b)*.5,409,h+'记录序号',fs=23)
 export(name)
def trace():
 name='v34_trace';ks=['S','Fi','Fo','Ct']
 d=list(loadz('A90_W25_30_8R02_whole.csv.gz'))
 a=np.array([[float(r[k])for k in ['time_s',*ks]]for r in d])
 assert a.shape==(29767,5)
 a[:,1:]=100*a[:,1:]/a[:,1:].max(axis=0)
 a=a[(a[:,0]>=90)&(a[:,0]<=150)]
 tabcsv(name,['s',*(k+'_pct'for k in ks)],a)
 v=sample_peak(a,range(1,5),20)
 start(598,'25 m/s风与八度罕遇第2对下四处应力时程')
 label(30,34,'应力与本区峰值之比（%）','start',24)
 legend(493,34,'钢塔底节',steel);legend(772,34,'法兰内区',orange,'10 4')
 X=lin(90,150,83,1038);times=list(range(90,151,10))
 for j,yo in [(1,249),(3,524)]:
  Y=lin(0,110,yo,yo-188)
  grid(X,Y,times,[0,25,50,75,100],110)
  for t in [96.78,143.87]:line(X(t),Y(108),X(t),Y(0),g,1.5,'6 5')
  for k,c,d in [(j,steel,''),(j+1,orange,'10 4')]:
   poly([(X(t),Y(q))for t,q in v[:,[0,k]]],c,2.6,d)
   ti=a[a[:,k].argmax(),0]
   dot(X(ti),Y(100),c,5,'o'if k==j else 's')
 legend(493,318,'法兰外区',steel);legend(772,318,'混凝土顶节',orange,'10 4')
 label(560,588,'时间（s）',fs=24)
 export(name)


def circle():
 name='v34_circle'
 table=rows('AB90_angle')
 a,b=[sorted([q for q in table if q['model']==c and q['case']=='8D07'],key=lambda q:float(q['angle']))for c in ('A90','B90')]
 assert len(a)==len(b)==432
 assert min(np.diff([float(p["angle"])for p in a]))>1e-4
 p=[]
 for x,z in zip(a,b):
  assert abs(float(x['angle'])-float(z['angle']))<1e-6
  p.append([float(x['angle']),float(x['total']),float(z['total']),float(z['total'])-float(x['total'])])
 tabcsv(name,['angle_deg','original_MPa','changed_MPa','delta_at_angle_MPa'],p)
 d=np.array(p);assert d[:,3].max()<=1.5 and d[:,3].min()>=-2
 start(651,'八度设防第7对法兰外区周向等效应力及其增量')
 label(42,35,'原塔等效应力（MPa）','start',24)
 label(42,339,'加厚后减原塔（MPa）','start',24)
 X=lin(0,360,96,1042);Y=lin(60,340,260,63);Z=lin(-2,1.5,574,366)
 ticks=list(range(0,361,45))
 grid(X,Y,ticks,[75,150,225,300],340,60);grid(X,Z,ticks,[-2,-1,0,1],1.5,-2)
 line(X(0),Z(0),X(360),Z(0),g,1.65,'8 4')
 for k,A in [(1,Y),(3,Z)]:
  vals=[(X(q[0]),A(q[k]))for q in p]
  if k==3:
   for u,v in vals:dot(u,v,steel,2.45)
  else:poly(vals,steel,1.7)
  for j in [np.argmax(d[:,1]),np.argmax(d[:,2])]:
   u,v=vals[j];line(u,A(60 if k==1 else -2),u,v,g,1.3,'4 5')
   dot(u,v,orange,6)
   if k==1:
    label(u-11,v-19,num(p[j][0],3)+'°','end',23,orange,False)
   else:
    label(u-10,v-23 if p[j][3]>0 else v+25,('+'if p[j][3]>0 else '')+num(p[j][3],3),'end',24,orange,False)
 label(574,645,'方位角（°）',fs=24)
 export(name)
def rotation_profile():
 name='v34_wall'
 sample=[x for x in rows("A90_compatibility")if x['record']=='R02' and x['layer']!='all']
 tabcsv(name,['mid_m','outer_urad','inner_urad','full_urad'],[[r[q]for q in ('mid_m','outside','inside','area_fit')]for r in sample])
 start(482,'原塔八度罕遇第2对沿高分层转角差')
 label(36,36,'层中心高程（m）','start',24)
 for j,(name0,c,t)in enumerate([('外圈',steel,'o'),('全截面',teal,'s'),('内圈',orange,'t')]):
  x=514+j*183;dot(x,26,c,7,t);label(x+21,35,name0,'start',24)
 X=lin(-50,225,143,1038);Y=lin(109.2,112,386,68)
 for t in [-50,0,50,100,150,200]:
  line(X(t),Y(109.2),X(t),Y(112),g if t==0 else grey,1.5);label(X(t),420,t,fs=23,cn=False)
 line(143,386,1038,386,ink,1.5)
 for r in sample:
  y=Y(r['mid_m']);line(143,y,1038,y,grey,1)
  label(123,y+8,num(float(r['mid_m'])),'end',23,ink,False)
  for k,c,t in [('outside',steel,'o'),('area_fit',teal,'s'),('inside',orange,'t')]:
   v=float(r[k]);x=X(v);dot(x,y,c,7,t)
   if r['layer']=='4':label(x-2,y-18,num(v,2),'middle',22,c,False)
 label(593,465,'转角差在法兰弯矩方向的投影（μrad）',fs=24)
 export(name)

def stress_fit():
 name='v34_stress_fit'
 a=[r for r in rows('wall_single_rows') if r['category']=='WE']
 assert len(a)==756
 tabcsv(name,['wind_event','material','nominal_change_MPa','peak_change_MPa'],[[r['key'],r['metric'],r['nominal'],r['change']]for r in a])
 start(562,'两项壁厚单改的截面估计与全场峰值变化')
 for i,(desc,col,shape)in enumerate([('11.4 m/s',steel,'o'),('25 m/s',orange,'s'),('50 m/s',teal,'t')]):
  x=550+i*187;dot(x,26,col,6,shape);label(x+14,34,desc,'start',23,ink,False)
 label(20,34,'全时程应力峰值差（MPa）','start',24)
 for j,(part,xx,yy,ttl)in enumerate([('S',[-12,-9,-6,-3,0],[-12,-9,-6,-3,0],'（a）钢塔底节等效应力'),('Ct',[-.20,-.15,-.1,-.05,0,.05],[-.60,-.45,-.30,-.15,0],'（b）混凝土顶节最大主应力')]):
  u,v=[82,515]if j==0 else [632,1028]
  X=lin(-12 if j==0 else -.225,xx[-1],u,v)
  Y=lin(yy[0],yy[-1],398,70)
  for t in xx:
   line(X(t),70,X(t),398,g if t==0 else grey,1.35)
   label(X(t),428,num(t,0 if t==0 or not j else 2),fs=22,cn=False)
  for t in yy:
   line(u,Y(t),v,Y(t),g if t==0 else grey,1.35)
   label(u-12,Y(t)+8,num(t,0 if t==0 or not j else 2),'end',22,ink,False)
  line(u,398,v,398,ink,1.5);line(u,70,u,398,ink,1.5)
  lo=-12 if not j else -.225
  line(X(lo),Y(lo),X(0),Y(0),g,2,'8 5')
  for r in a:
   if r['metric']!=part:continue
   wind=r['key'].split('_')[0]
   color,t={'W11':(steel,'o'),'W25':(orange,'s'),'W50':(teal,'t')}[wind]
   x,y=X(r['nominal']),Y(r['change'])
   assert u<=x<=v and 70<=y<=398
   dot(x,y,color,3.7,t)
  label((u+v)/2,476,'名义应力差（MPa）',fs=23)
  label((u+v)/2,529,ttl,fs=25)
 export(name)

def panel_wall_change():
 name='v34_wall_change'
 folder='solver_images/alterations/'
 table=rows(folder+'maps_S90_B90')
 parts=[('S90','S','（a）钢壁加厚，钢塔底节'),('B90','Ct','（b）混凝土壁加厚，混凝土顶节'),
        ('S90','Fo','（c）钢壁加厚，法兰外区'),('B90','Fo','（d）混凝土壁加厚，法兰外区')]
 start(824,'两项局部改动引起的应力变化')
 summary=[]
 for i,(m,r,title)in enumerate(parts):
  v,=[p for p in table if p['design']==m and p['region']==r]
  a=lab/folder/v['image'];u=base64.b64encode(a.read_bytes()).decode('ascii')
  ix=i%2;iy=i//2
  x=ix*540;y=iy*412
  s.append(f'<image x="{x+5}" y="{y+3}" width="530" height="310" preserveAspectRatio="xMidYMid meet" xlink:href="data:image/png;base64,{u}"/>')
  label(x+270,y+347,title,fs=24)
  label(x+270,y+385,num(float(v['original_second']),3)+' s，原峰值点 '+num(float(v['difference_at_original']),3)+' MPa',fs=22)
  summary.append([v[k] for k in ('design','region','original_second','difference_at_original','image','viewer_max_error_MPa')])
 tabcsv(name,['design','region','t_s','stress_change_MPa','native_map','max_transfer_error_MPa'],summary)
 export(name,False)

def plot_tendon():
 name='v34_tendon'
 t=rows('tendon_AW90_points')
 sta=[]
 for case in ['Fi','PTmax']:
  v=sorted([r for r in t if r['at']==case],key=lambda r:float(r['azimuth_deg']))
  assert len(v)==36
  sta.append(np.array([[float(z['azimuth_deg']),float(z['dynamic_increment_MPa'])]for z in v]))
 assert np.allclose(sta[0][:,0],sta[1][:,0])
 tabcsv(name,['azimuth_deg','at_inner_peak_MPa','at_force_peak_MPa'],np.c_[sta[0],sta[1][:,1]])
 start(494,'原塔36束筋的应力增量')
 label(36,34,'轴向应力增量（MPa）','start',24)
 for j,(txt,col,mark)in enumerate([('法兰内区峰时',steel,'o'),('总拉力峰时',orange,'s')]):
  a=558+j*256;dot(a,24,col,6,mark);label(a+18,32,txt,'start',22)
 X=lin(0,360,103,1041);Y=lin(-100,100,386,68)
 for tt in range(0,361,45):
  line(X(tt),68,X(tt),386,grey,1)
  label(X(tt),418,tt,fs=23,cn=False)
 for tt in range(-100,101,50):
  line(103,Y(tt),1041,Y(tt),g if tt==0 else grey,1.2);label(87,Y(tt)+7,num(tt,0),'end',21,ink,False)
 for vec,col,m in zip(sta,(steel,orange),('o','s')):
  poly([(X(ang),Y(v))for ang,v in vec],col,3)
  for ang,val in vec:dot(X(ang),Y(val),col,5.1,m)
 label(490,Y(sta[0][15,1])-17,'150°, −84.969','middle',22,steel,False)
 label(880,Y(sta[0][33,1])+49,'330°, +85.572','middle',22,steel,False)
 label(540,466,'筋束方位角（°）',fs=24)
 export(name)

def scale_frame(a,n=5):
 lo=min(0.,float(min(a)));hi=max(0.,float(max(a)))
 assert hi>lo
 unit=10**math.floor(math.log10((hi-lo)/n))
 for fac in (1.,2.,2.5,5.,10.):
  d=unit*fac
  count=math.ceil(hi/d)-math.floor(lo/d)
  if count<=n+1:break
 return [i*d for i in range(math.floor(lo/d),math.ceil(hi/d)+1)]
def gridlab(z):return ('%.4f'%z).rstrip('0').rstrip('.').replace('-','−')
def boxxy(l,r,top,bt,h,v):
 X=lin(h[0],h[-1],l,r);Y=lin(v[0],v[-1],bt,top)
 for a in h:
  line(X(a),top,X(a),bt,g if a==0 else grey,1.5)
  label(X(a),bt+28,gridlab(a),fs=21,cn=False)
 for b in v:
  line(l,Y(b),r,Y(b),g if b==0 else grey,1.5)
  label(l-11,Y(b)+7,gridlab(b),'end',21,ink,False)
 line(l,top,l,bt,ink,1.5);line(l,bt,r,bt,ink,1.5)
 return X,Y
def additives():
 name='v34_pair'
 keys=['key','wind','original','steel','concrete','additive','combined','interaction','fixed','spatial','timing']
 src=[r for r in rows('factor_cases') if r['category']=='WE'and r['region']=='Fo']
 assert len(src)==378 and len(set(z['key'] for z in src))==378
 a=np.array([[float(r[k])for k in keys[2:]]for r in src])
 assert np.max(abs(a[:,4]-a[:,3]-a[:,5]))<1e-7
 tabcsv(name,keys,[[r[k] for k in keys] for r in src])
 start(551,'法兰外区同时加厚时的峰值改变量与两项单改之和')
 a0=scale_frame(np.r_[a[:,3],a[:,4]]);b0=scale_frame(a[:,5])
 for j,(left,ticks,head,title)in enumerate([(86,a0,'同时加厚的应力变化（MPa）','（a）两种算法的对照'),(632,b0,'实际变化减去单改之和（MPa）','（b）相加估计的偏差')]):
  right=left+408
  label(left-37,93,head,'start',23)
  X,Y=boxxy(left,right,121,409,a0,ticks)
  if not j:line(left,409,right,121,g,2,'7 5')
  for i,(wind,txt,col,marker)in enumerate([('W11','11.4 m/s',steel,'o'),('W25','25 m/s',orange,'s'),('W50','50 m/s',teal,'t')]):
   if j==0:
    u=258+i*228;dot(u,25,col,6,marker);label(u+18,33,txt,'start',24,ink,False)
   for n,item in enumerate(src):
    if item['wind']!=wind:continue
    xx=X(a[n,3]);yy=Y(a[n,4+j])
    assert left-.1<=xx<=right+.1 and 120.9<=yy<=409.1
    dot(xx,yy,col,3.55,marker)
  label((left+right)/2,477,'两项单改的应力变化之和（MPa）',fs=22)
  label((left+right)/2,523,title,fs=25)
 export(name)
def zone_mesh():
 name='v34_grid'
 dep=['record','pair','Ct_diff','C22avg_diff','Fo_diff','zone_outer_fit_total','zone_outer_loc_total','zone_outer_loc_PT']
 src=rows('grid_pairs')
 az=[a+str(i).zfill(2)for a in ['F','D','R']for i in range(1,8)]
 assert len(src)==63 and set(az)=={r['record']for r in src}
 table={(r['pair'],r['record']):r for r in src}
 tabcsv(name,dep,[[r[k]for k in dep] for r in src])
 start(698,'八度单震下混凝土顶节加厚前后的峰值差')
 X=lin(0,20,116,1040)
 opts=[('AB90','原网格，减缩积分',steel,'o'),('R90','细网格，减缩积分',orange,'s'),('I90','细网格，非协调单元',teal,'t')]
 for i,(_,txt,col,marker)in enumerate(opts):
  q=74+i*323;dot(q,25,col,6,marker);label(q+18,33,txt,'start',23)
 for j,(key,txt) in enumerate([('C22avg_diff','混凝土顶节外半壁分区平均轴向应力峰值差（MPa）'),('Fo_diff','法兰外区等效应力峰值差（MPa）')]):
  zv=[float(r[key])for r in src];ticks=scale_frame(zv,4)
  top,bt=(120,295)if not j else (403,578)
  label(41,top-27,txt,'start',24)
  Y=lin(ticks[0],ticks[-1],bt,top)
  for t in ticks:
   line(X(0)-14,Y(t),X(20)+14,Y(t),g if t==0 else grey,1.5)
   label(88,Y(t)+7,gridlab(t),'end',21,ink,False)
  line(X(0)-14,top,X(0)-14,bt,ink,1.5)
  for p0 in [6.5,13.5]:line(X(p0),top,X(p0),bt,g,1.4,'5 4')
  for n in range(21):label(X(n),bt+28,str(n%7+1),fs=21,cn=False)
  for z,(m,_,col,mark) in enumerate(opts):
   for n,rec in enumerate(az):
    dot(X(n)+10*(z-1),Y(float(table[m,rec][key])),col,5,mark)
 for n,k in enumerate(['多遇地震','设防地震','罕遇地震']):label(X(3+n*7),645,k,fs=24)
 label(559,684,'各水准内的地震动编号',fs=22)
 export(name)
time_vectors();mode_pair();trace();circle();rotation_profile();stress_fit();panel_wall_change();plot_tendon();additives();zone_mesh()