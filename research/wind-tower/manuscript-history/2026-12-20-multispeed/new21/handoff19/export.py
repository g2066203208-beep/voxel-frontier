"""Prepare portable, solver-neutral reading tables for a copy of interface18. Standard library."""
from pathlib import Path
import csv, hashlib, json, re, shutil, sys, zipfile, math
h=Path(__file__).resolve().parent
n=h.parent
a=n/'interface18'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def writecsv(p,rows):
 with p.open('w',encoding='utf-8-sig',newline='')as fp:
  w=csv.DictWriter(fp,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def copy(p,q):
 q.parent.mkdir(parents=True,exist_ok=True)
 assert not q.exists()
 shutil.copyfile(p,q)
def grid(s):
 points={};els={}
 for name,body in re.findall(r'(?ms)^\*Part, name=(\w+)\n(.*?)^\*End Part',s):
  inst=name+'-1'
  tr=s.split('*Instance, name='+inst+', part='+name+'\n')[1].split('*End Instance')[0].strip()
  t=[float(j)for j in tr.split(',')]if tr else [0.,0.,0.]
  assert len(t)==3
  for row in body.split('*Node\n')[1].split('*')[0].strip().splitlines():
   v=row.split(',');pt=tuple(float(v[j+1])+t[j] for j in range(3));points[inst,int(v[0])]=pt
  for row in body.split('*Element, type=')[1].split('*')[0].strip().splitlines()[1:]:
   r=list(map(int,row.split(',')));els[inst,r[0]]=r[1:]
 return points,els
def make(dst):
 dst.mkdir(exist_ok=False)
 coords=[];cuts=[];links=[];centers=[]
 for mm in ('100','120'):
  orig=a/('B'+mm)/'run.inp'
  alt=a/('R'+mm)/'run.inp'
  sa=orig.read_text('ascii');sb=alt.read_text('ascii')
  assert sa.replace('CSEG_31-1.SURF_TOP, FLANGE_SOLID-1.SURF_BEARING','FLANGE_SOLID-1.SURF_BEARING, CSEG_31-1.SURF_TOP')==sb
  for code,path in [('B',orig),('R',alt)]:copy(path,dst/'INP'/(code+mm+'.inp'))
  pts,el=grid(sa)
  assert len(pts)==11400 and len(el)==7428,(len(pts),len(el))
  for (inst,i),xyz in pts.items():
   coords.append(dict(mm=mm,instance=inst,local_node=i,x_m=xyz[0],y_m=xyz[1],z_m=xyz[2]))
  for eid in (137,138):
   inst='CSEG_31-1';vertices=[pts[inst,i]for i in el[inst,eid]]
   x,y,z=[sum(col)/len(vertices) for col in zip(*vertices)]
   assert abs(y-111.65)<1.e-5 and abs(math.degrees(math.atan2(z,x))+48.75)<.001
   centers.append(dict(mm=mm,instance=inst,element=eid,ip=1,x_m=x,y_m=y,z_m=z,r_m=math.hypot(x,z),azimuth_deg=math.degrees(math.atan2(z,x))))
  sets={tag:(inst,int(i)) for tag,inst,i in re.findall(r'(?m)^\*Nset, nset=(\w+), instance=([\w-]+)\n\s*(\d+),\s*$',sa)}
  amps={}
  for label,values in re.findall(r'(?ms)^\*Amplitude, name=(\w+), time=TOTAL TIME\n([^\*]+)',sa):
   vals=[float(v)for v in values.replace('\n',',').strip(' ,').split(',')]
   assert len(vals)==12 and vals[::2]==[0,.5,1,1.3412500024,1.8412500024,2]
   amps[label]=vals[1::2]
  bc=re.findall(r'(?m)^\*Boundary, amplitude=(\w+)\n(\w+), (\d), (\d), 1\.',sa)
  assert len(amps)==len(bc)==576
  for label,node,ax1,ax2 in bc:
   assert ax1==ax2
   inst,i=sets[node];x,y,z=pts[inst,i]
   cuts.append(dict(mm=mm,instance=inst,local_node=i,x_m=x,y_m=y,z_m=z,dof='U'+'XYZ'[int(ax1)-1],amplitude=label,
      **dict(zip(['t0','t0.5','t1','t1.3412500024','t1.8412500024','t2'],amps[label]))))
  eqs=re.findall(r'(?m)^\*Equation\n5\n((?:[^\n]+\n){5})',sa)
  assert len(eqs)==108
  for j,lines in enumerate(eqs,1):
   coeff=0.
   for k,row in enumerate(lines.splitlines(),1):
    key,ax,c=[q.strip()for q in row.split(',')];coeff+=float(c)
    inst,i=sets[key];links.append(dict(mm=mm,equation=j,term=k,instance=inst,local_node=i,dof='U'+'XYZ'[int(ax)-1],coefficient=c))
   assert abs(coeff)<5e-6
 assert len({(i['mm'],i['instance'],i['local_node'],i['dof'])for i in cuts})==1152
 writecsv(dst/'nodes.csv',coords);writecsv(dst/'boundary.csv',cuts);writecsv(dst/'constraints.csv',links);writecsv(dst/'probes.csv',centers)
 for name in ['Joint112.pdf','equilibria.csv','checks.csv','ring.csv','sensitivity.csv','source.json']:
  copy(a/name,dst/'Evidence'/name)
 for name in ['ITEMS.csv','Reply.md','SECTION_RESULTS.md']:
  copy(n/'paper/v16'/name,dst/'Paper'/name)
 for name in ['peak.csv','change.csv','profile.csv','c09.png']:
  copy(n/'paper/v16/crown'/name,dst/'Paper'/name)
 for name in ['START.md','verify.ps1']:copy(h/name,dst/name)
 files=sorted(q for q in dst.rglob('*') if q.is_file())
 writecsv(dst/'SHA256.csv',[dict(file=i.relative_to(dst).as_posix(),size=i.stat().st_size,sha256=sha(i))for i in files])
 f=dst.parent/'Start52.zip'
 with zipfile.ZipFile(f,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=7)as z:
  for i in files+[dst/'SHA256.csv']:
   ainfo=zipfile.ZipInfo('Start52/'+i.relative_to(dst).as_posix(),date_time=(2026,12,21,0,0,0))
   z.writestr(ainfo,i.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=7)
 with zipfile.ZipFile(f) as z:assert z.testzip() is None
 print(len(files)+1,sha(f),f.stat().st_size)
if __name__=='__main__':make(Path(sys.argv[1]))
