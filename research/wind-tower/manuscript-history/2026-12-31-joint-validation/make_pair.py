"""Transplant the actual C31 change into the original mesh and check all unchanged bytes.
Use: python make_pair.py <archive_root> G624   (or G324 for the three independent steps).
"""
from pathlib import Path as P
import hashlib,json,sys,math,csv,re
def h(b):return hashlib.sha256(b).hexdigest()
def split(b):
 a=b.index(b'*Part, name=CSEG_31\n*Node\n')+len(b'*Part, name=CSEG_31\n*Node\n')
 z=b.index(b'*Element,',a)
 return b[:a],b[a:z],b[z:]
def load(path,sha):
 b=path.read_bytes()
 assert h(b)==sha and b.count(b'*Part, name=CSEG_31\n')==1
 return b
def check(orig,mod):
 rows=[]
 for a,b in zip(orig.splitlines(),mod.splitlines(),strict=True):
  n,x,y,z=map(float,a.split(b','));i,u,v,w=map(float,b.split(b','))
  assert i==n and y==v
  if a==b:continue
  dr=1000*(math.hypot(x,z)-math.hypot(u,w))
  assert abs(dr-(10 if abs(y-1.4)<.01 else 7.5)*(.5 if dr<6 else 1))<.00001
  assert abs(x*w-u*z)<1.e-8 and .69<y<2.11
  rows.append([int(n),x,y,z,u,v,w,dr])
 assert len(rows)==288
 for level in [.7,1.4,2.1]:assert sum(abs(r[2]-level)<.01 for r in rows)==96
 return rows
src={'G624':('mesh_20261226','8ab1d5e0b41feef7b76d86917f24855029f011f8552e96ad72bbcd3819f1559b'),
     'G324':('operating_20261226','5b650a41fc013712024e51d50e030fb96a6232293e33d6ffcb366c7e9cabebf7')}
def build(root,case):
 d=root/'I8R'/'NEW21_pilot_20261226'
 assert __debug__ and P.cwd().drive.upper()=='D:' and not (d/'PAUSE_EQ').exists()
 orig=load(d/'stage1_synthesis_20261226'/'run.inp','c9b35fe1c448093203e5ba92a5346bb8ad72710997e6057221b8bba3c5575a50')
 mod=load(root/'WE50_R05_7308_20261229'/'CONC10'/'run.inp','e389a8b7768e63cf73ccea592cf9bb39e6c1d75891b3bab087a9a48562f3680c')
 a0,n0,z0=split(orig);a1,n1,z1=split(mod)
 assert a0==a1 and z0==z1
 rows=check(n0,n1)
 name,digest=src[case]
 deck=load(d/name/'run.inp',digest)
 a,n,z=split(deck);assert n==n0
 new=a+n1+z
 assert new.replace(n1,n0,1)==deck and new.count(n1)==1 and new.count(b'\n')==deck.count(b'\n')
 def dynamics(b):
  amp=b.index(b'*Amplitude')
  pt=b.index(b'*Step, name=PT_BALANCE')
  modal=b.index(b'*Step, name=MODAL_30')
  end=b.index(b'*Step, name=',modal+6)
  combo=b.index(b'*Step, name=WE_114_D05,')
  return (b[amp:pt],b[pt:end],b[combo:])
 assert dynamics(orig)==dynamics(deck)==dynamics(new)
 amp,base,co=dynamics(new)
 assert co.count(b'*Base Motion')==2 and co.count(b'*Cload, op=NEW')==150 and b'0.005,134.995\n' in co
 assert new.count(b'*Modal Dynamic, CONTINUE=NO')==(1 if case=='G624' else 3)
 fields=['node','x0_m','y0_m','z0_m','x1_m','y1_m','z1_m','inward_mm']
 patch=P('node_delta.csv')
 if not patch.exists():
  with patch.open('x',newline='') as f:
   w=csv.writer(f,lineterminator='\n');w.writerow(fields);w.writerows(rows)
 p=P(case);p.mkdir(exist_ok=True)
 (p/'scratch').mkdir(exist_ok=True)
 if (p/'run.inp').exists():assert (p/'run.inp').read_bytes()==new
 else:
  with (p/'run.inp').open('xb') as f:f.write(new)
 r=dict(case=case,source=name,old_sha256=h(deck),new_sha256=h(new),new_bytes=len(new),
   reference_sha256=h(orig),reference_variant_sha256=h(mod),node_block_before=h(n),node_block_after=h(n1),
   unchanged_prefix=h(a),unchanged_suffix=h(z),amplitudes=h(amp),equilibrium_modes=h(base),combination_step=h(co),
   n_nodes_modified=len(rows),steps=[x.decode() for x in re.findall(rb'^\*Step, name=([^,]+)',new,re.M)])
 out=P(case+'_input.json');data=json.dumps(r,indent=2)+'\n'
 if out.exists():assert out.read_text()==data
 else:out.write_text(data,encoding='ascii')
 print(case,h(new),r['steps'])
if __name__=='__main__':build(P(sys.argv[1]).resolve(),sys.argv[2])
