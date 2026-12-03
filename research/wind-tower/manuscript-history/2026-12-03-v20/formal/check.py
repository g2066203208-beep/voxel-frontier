from pathlib import Path
import re,hashlib,json,subprocess,time,zipfile
from decimal import Decimal
root=Path('D:/temp/TendonPair_EQ04');out=Path('work/v20');ref=Path('work/v16/formal/ETM_EQ04/ETM_EQ04.inp')
def blocks(path):
 s=re.sub(r'(?m)^\*\*[^\n]*\n','',path.read_text()).strip()
 return re.split(r'(?m)^(?=\*)',s)[1:]
def values(s):return [v.strip().lower() for line in s.splitlines()[1:] for v in line.split(',') if v.strip()]
a=blocks(ref);receipt=[]
for n in [8,9,10]:
 name='S%d_EQ04'%n;d=root/('S%d'%n);inp=d/(name+'.inp')
 b=blocks(inp);assert len(a)==len(b)
 delta=[];amps=0
 for i,(v,z) in enumerate(zip(a,b)):
  h=v.splitlines()[0].lower().strip();assert h==z.splitlines()[0].lower().strip(),(i,h)
  if h.startswith('*amplitude'):amps+=1
  if v.strip()==z.strip():continue
  p,q=values(v),values(z)
  if p==q:continue
  def equiv(x,y):
   if x==y:return True
   try:return Decimal(x)==Decimal(y)
   except:return False
  if len(p)==len(q) and all(equiv(x,y) for x,y in zip(p,q)):continue
  if h.startswith('*solid section, elset=set_pt_all_geom'):assert abs(float(q[0])-.00014*n)<1e-12
  elif h.startswith('*initial conditions, type=stress'):assert p[0]==q[0] and abs(float(q[1])-985950957.361661*8/n)<.01 and p[2:]==q[2:]
  elif h=='*heading':continue
  else:raise ValueError((i,h,p[:10],q[:10]))
  delta.append(h)
 assert amps==152
 t=time.monotonic()
 with (d/'datacheck.log').open('w') as log:
  proc=subprocess.run(['cmd','/c','abaqus','job='+name,'datacheck','cpus=4','interactive'],cwd=d,stdout=log,stderr=subprocess.STDOUT)
 ok=proc.returncode==0 and ('job '+name+' completed').lower() in (d/'datacheck.log').read_text().lower()
 r=dict(strands=n,job=name,area_m2=.00014*n,initial_axial_stress_Pa=985950957.361661*8/n,nominal_MN=36*.00014*8*985950957.361661/1e6,amps=amps,changed_cards=delta,seconds=time.monotonic()-t,datacheck=ok,sha256=hashlib.sha256(inp.read_bytes()).hexdigest())
 receipt.append(r);(out/'verification.json').write_text(json.dumps(receipt,indent=2));print(r,flush=True);assert ok
