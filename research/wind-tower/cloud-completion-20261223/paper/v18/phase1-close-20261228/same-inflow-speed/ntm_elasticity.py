"""Run next to joint.csv or from the corresponding original data workspace."""
import csv,math,hashlib
from pathlib import Path
base=Path(__file__).resolve().parent
if not (base/'joint.csv').exists():base=base/'speed_check'
src=base/'joint.csv'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='e78c8d311d3fd6c4bade43664894b85532e2b1a31aea1c63867e22f11b3c3cc5'
rows=list(csv.DictReader(src.open(encoding='utf-8-sig')))
u=[float(r['speed_mps']) for r in rows]
assert u==[9.343881,11.4,15,19.20214,24]
d=[math.log(b/a) for a,b in zip(u,u[1:])]
output=[dict(interval_mps=f'{a} to {b}',measure='signed_log_secant') for a,b in zip(u,u[1:])]
output.append(dict(interval_mps='9.343881 to 24',measure='log_width_weighted_mean_abs_secant'))
for key in ['steel','inner','outer','concrete']:
 y=[float(r[key+'_MPa']) for r in rows]
 s=[math.log(b/a)/w for a,b,w in zip(y,y[1:],d)]
 assert math.isclose(sum(v*w for v,w in zip(s,d)),math.log(y[-1]/y[0]),abs_tol=1e-12)
 avg=sum(abs(v)*w for v,w in zip(s,d))/sum(d)
 assert math.isclose(avg,sum(abs(math.log(b)-math.log(a)) for a,b in zip(y,y[1:]))/math.log(u[-1]/u[0]),abs_tol=1e-12)
 for row,v in zip(output,s+[avg]):row[key]=v
 print(key,'11.4 to 15 change (%)',100*(y[2]/y[1]-1))
with (base/'elasticity.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=output[0]);w.writeheader();w.writerows(output)
