"""Reuse the exact earlier six-node transfer definition, changing only tendon coupling.
Run build.py before this script. The reference six-node result is inherited.
"""
from pathlib import Path as P
import build as b
import numpy as np,re,json,gzip,csv
six_ref='c0da21087f0e07f7c5fa3234e35192371de3a599bdae71756baf225801a14a54'
def strip(t):
 t=re.sub(r'(?m)^\*Nset, nset=FL_A\d+_[56], instance=FLANGE_SOLID-1\n[^\n]+\n','',t)
 return re.sub(r'(?m)^\*Equation\n[57]\n(SET_PT_TOP_NODE_\d+,[^\n]+\n)(?:FL_A\d+_\d,[^\n]+\n){4,6}',r'\1',t)
def change(t):
 d=gzip.decompress(P('weights6.inc.gz').read_bytes()).decode('ascii')
 v=t[:t.index('*Nset, nset=FL_A')]+d+t[t.index('*End Assembly'):]
 assert strip(v)==strip(t)
 assert v.count('*Equation\n7\n')==108 and v.count('*Equation\n5\n')==0
 return v
def tr(v):
 ids={k:int(n)-1 for k,n in re.findall(r'\*Nset, nset=(FL_A\d+_[1-6]|SET_PT_TOP_NODE_\d+), instance=[A-Z0-9_-]+\n\s*(\d+)',v)}
 f,fe,_=b.part(v,b.F);p,pe,_=b.part(v,b.T)
 data={}
 for eq in v.split('*Equation\n')[1:]:
  i=eq.splitlines();n=int(i[0]);ent=[j.split(',') for j in i[1:n+1]]
  code=ent[0][0];dirs=[int(q[1])for q in ent]
  assert len(set(dirs))==1 and float(ent[0][2])==1.
  nodes=[ids[u[0]]for u in ent[1:]]
  w=-np.array([float(k[2])for k in ent[1:]])
  assert abs(1-w.sum())<1e-10 and w.min()>0
  pos=w@f[nodes]
  assert np.linalg.norm(pos+[0.,112,0]-p[ids[code]])<4e-6
  data[code,dirs[0]]=pos,nodes,w
 assert len(data)==108
 return data
def main():
 z=json.loads(P('geometry.json').read_text());rs=[]
 for name in ['REF','R60','RB60']:
  tag=name+'6';t=(P(name)/'trial.inp').read_text('ascii');raw=change(t)
  assert b.h(t.encode())==z[name]['sha256']
  if tag=='REF6':assert b.h(raw.encode())==six_ref
  a=tr(t);x=tr(raw);assert a.keys()==x.keys()
  for pos in sorted(a):
   delta=np.linalg.norm(a[pos][0]-x[pos][0])*1e6
   assert delta<.0005 and set(a[pos][1])<=set(x[pos][1])
   rs.append(dict(case=tag,tendon=pos[0],dof=pos[1],movement_um=delta,nodes=' '.join(str(k+1) for k in x[pos][1]),weights=' '.join(str(k) for k in x[pos][2])))
  target=raw.encode('ascii')
  dest=P(tag);dest.mkdir(exist_ok=True);(dest/'scratch').mkdir(exist_ok=True)
  if (dest/'trial.inp').exists():assert (dest/'trial.inp').read_bytes()==target
  else:(dest/'trial.inp').write_bytes(target)
  z[tag]={**z[name],'case':tag,'sha256':b.h(target),'bytes':len(target),'transfer':6}
  print(tag,z[tag]['sha256'][:12],max(q['movement_um']for q in rs))
 P('geometry.json').write_text(json.dumps(z,indent=2)+'\n',encoding='utf8')
 with P('transfer.csv').open('w',newline='')as fp:
  wr=csv.DictWriter(fp,list(rs[0]),lineterminator='\n');wr.writeheader();wr.writerows(rs)
if __name__=='__main__':main()