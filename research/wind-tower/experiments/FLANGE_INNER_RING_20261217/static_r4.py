from pathlib import Path
import re,sys,hashlib,math,json
for t in [100,120,140]:
 f=Path(sys.argv[1]) if t==100 else Path('native/R%d/eq.inp'%t);s=f.read_text();a=s.index('*Step, name=Gravity');b=s.index('*End Step',a)+9
 rows=re.findall(r'(?im)^\*Amplitude, name=EQ04_[XZ][^\n]*\n([^*]+)',s);acc=[]
 for r in rows:
  v=list(map(float,r.splitlines()[1400].split(',')));assert v[0]==28;acc.append(-v[1])
 x,z=acc;g=math.hypot(x,9.81,z);assert (x,z)==(-0.3508640594,-0.4947500967)
 probe=s[a:b].replace('name=Gravity','name=STATIC_28').replace('Gravity equilibrium with numerical contact stabilization removed.','Proportional body force, EQ04 28 s vector, quasi-static.').replace(', GRAV, 9.81, 0., -1., 0.',', GRAV, %.14g, %.14g, %.14g, %.14g'%(g,x/g,-9.81/g,z/g));assert '9.81, 0.' not in probe
 out=(s[:b]+'\n'+probe+'\n').replace('*Restart, write, overlay, frequency=50','*Restart, write, frequency=0');assert out.count('*Step,')==3
 d=Path('native/S%d'%t);d.mkdir();file=d/'static.inp';file.write_bytes(out.encode());info=dict(parent_sha=hashlib.sha256(f.read_bytes()).hexdigest(),actual=hashlib.sha256(file.read_bytes()).hexdigest(),accel=[x,-9.81,z]);(d/'source.json').write_text(json.dumps(info,indent=2))
