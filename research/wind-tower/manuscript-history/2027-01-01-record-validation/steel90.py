"""Two extra factorial corners. Take the archived 40 mm profile verbatim.
No alteration of the equilibrium, modal, load, damping, output or step cards.
"""
from pathlib import Path as P
from decks import checked,sha
import sys,json,math,io,numpy as np
def steel(s):
 k=b'*Part, name=SSEG_01\n*Node\n';i=s.index(k)+len(k);j=s.index(b'*Element,',i)
 return s[:i],s[i:j],s[j:]
def spec(root):
 assert __debug__ and P.cwd().drive.upper()=='D:'
 w=root/'WE50_R05_7308_20261229'
 old=checked(root/'I8R/NEW21_pilot_20261226/stage1_synthesis_20261226/run.inp','c9b35fe1c448093203e5ba92a5346bb8ad72710997e6057221b8bba3c5575a50')
 alt=checked(w/'STEEL40/run.inp','6136752d380505bc380b22fce359a91c60e08cf31ed0a26e06f2ec8abea116e5')
 prop=json.loads((w/'STEEL40/wall.json').read_text())
 pc=json.loads((w/'CONC10/wall.json').read_text())
 assert sha(old)==prop['base_sha']==pc['base_sha'] and prop['sha256']==sha(alt)
 pre,s,post=steel(old);p,t,q=steel(alt)
 assert pre==p and post==q and len(prop['changes'])==192 and prop['minJ_after']>0 and pc['minJ_after']>0
 assert len(pc['changes'])==288
 a=np.loadtxt(io.BytesIO(s),delimiter=',');b=np.loadtxt(io.BytesIO(t),delimiter=',')
 assert np.array_equal(a[:,[0,2]],b[:,[0,2]])and np.max(abs(a[:,1]*b[:,3]-a[:,3]*b[:,1]))<1e-8
 oldr=np.hypot(a[:,1],a[:,3]);newr=np.hypot(b[:,1],b[:,3])
 assert len(np.unique(a[:,2]))==5 and (oldr-newr).min()>-1.e-11
 for y,raw in zip(sorted(np.unique(a[:,2])),prop['profile']):
  ids=a[:,2]==y
  out=oldr[ids].max()
  r0=oldr[ids][oldr[ids]<out-.03].max();r1=newr[ids][oldr[ids]<out-.03].max()
  assert abs((out-r0)*1000-raw['old_mm'])<.001 and abs((out-r1)*1000-raw['new_mm'])<.001
  assert np.max(abs(newr[ids][oldr[ids]>out-.03]-oldr[ids][oldr[ids]>out-.03]))<1.e-10
 assert abs(prop['profile'][0]['new_mm']-40)<.001 and abs(prop['profile'][-1]['delta_mm'])<1e-7
 for code,parent in [('S90','A90'),('T90','B90')]:
  src=json.loads(P(parent+'_input.json').read_text())
  ref=checked(P(parent)/'run.inp',src['new_sha256'])
  o,n,e=steel(ref);assert n==s and ref.count(n)==1
  new=o+t+e;assert new.replace(t,s,1)==ref
  assert new[new.index(b'*Assembly,'):]==ref[ref.index(b'*Assembly,'):]
  d=P(code);d.mkdir(exist_ok=True);(d/'scratch').mkdir(exist_ok=True)
  data=dict(base=src['base'],source=sha(alt),parent_code=parent,parent_sha256=sha(ref),reference_pulse=src['reference_pulse'],balance=src['balance'],winds=src['winds'],inputs=src['inputs'],increments=src['increments'],new_sha256=sha(new),bytes=len(new),identical_assembly_and_steps=sha(e[e.index(b'*Assembly,'):]),steel_nodes=192,C31_nodes=0 if code=='S90' else 288,steel_profile=prop['profile'],C31_profile=(pc['profile'] if code=='T90'else []),steel_mass_increment_kg=prop['physical_delta_kg'],concrete_mass_increment_kg=pc['physical_delta_kg']if code=='T90'else 0,minJ_steel=prop['minJ_after'],minJ_concrete=(pc['minJ_after']if code=='T90'else pc['minJ_before']))
  for path,ar in [(d/'run.inp',new),(P(code+'_input.json'),(json.dumps(data,indent=2)+'\n').encode())]:
   if path.exists():assert sha(path.read_bytes())==sha(ar)
   else:
    with path.open('xb')as out:out.write(ar)
  print(code,data['new_sha256'],data['steel_nodes'],data['C31_nodes'],flush=True)
if __name__=='__main__':spec(P(sys.argv[1]))
