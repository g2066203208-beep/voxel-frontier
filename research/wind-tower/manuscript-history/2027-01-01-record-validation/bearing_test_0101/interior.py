"""Predeclared interior prediction at mu=.25 for two matched pairs at e=175 mm."""
from pathlib import Path as P
import hashlib,json
H=lambda a:hashlib.sha256(a).hexdigest()
def main():
 g=json.loads(P('geometry_grid.json').read_text())
 start=b'*Surface Interaction, name=SC_DRY_REF\n1.,\n'
 friction=b'*Friction, slip tolerance=0.005\n 0.57,\n'
 normal=b'*Surface Behavior, pressure-overclosure=HARD\n'
 old=start+friction+normal;new=start+friction.replace(b'0.57',b'0.25')+normal
 for src,tag in [('GR','IR'),('GB','IB')]:
  a=(P(src)/'trial.inp').read_bytes()
  assert H(a)==g[src]['sha256'] and a.count(old)==1 and a.count(b'interaction=SC_DRY_REF')==1
  assert g[src]['e_mm']==175 and b'FLANGE_SOLID-1.SURF_BEARING, CSEG_31-1.SURF_TOP' in a
  data=a.replace(old,new);assert data.count(new)==1 and data.replace(new,old)==a
  p=P(tag);(p/'scratch').mkdir(parents=True,exist_ok=True)
  dst=p/'trial.inp'
  if dst.exists():assert dst.read_bytes()==data
  else:dst.write_bytes(data)
  g[tag]={**g[src],'case':tag,'parent':src,'sha256':H(data),'bytes':len(data),'change':'only SC_DRY_REF, tangential friction 0.57 to 0.25','normal':'HARD'}
  print(tag,H(data),sum(i!=j for i,j in zip(a,data)))
 P('geometry_interior.json').write_text(json.dumps(g,indent=2)+'\n')
if __name__=='__main__':main()