"""Extract real R57 RNA mesh topology, constraints and root-to-tip paths, no Abaqus."""
import json,re,hashlib
from pathlib import Path
import numpy as np
p=next(Path('baseline').rglob('R57_EQ04.inp'));out=Path('rna-topology');out.mkdir()
def par(s,k):
 m=re.search(r'(?i)(?:^|,)\s*'+re.escape(k)+r'\s*=\s*([^,]+)',s)
 return m[1].strip() if m else None
parts={};instances={};keywords=[];part=None;inst=None;step=None;mode=None;block=None
def close():
 global block
 if block is not None:
  if any(re.search(r'RNA|BLADE|HUB|ROTOR|NACELLE|900001|900002',l,re.I) for l in [block['header']]+block['data']):
   keywords.append(block)
  block=None
for line in p.open():
 s=line.strip()
 if not s or s.startswith('**'):continue
 if s.startswith('*'):
  close();mode=None;k=s.split(',')[0].upper()
  if k=='*PART':
   part=par(s,'name')
   if re.search('RNA|BLADE|HUB|ROTOR|NACELLE',part,re.I):parts[part]={'nodes':{},'elements':{},'sections':[]}
  elif k=='*END PART':part=None
  elif k=='*INSTANCE':
   name=par(s,'name');pn=par(s,'part')
   if pn in parts:inst=name;instances[name]={'part':pn,'placement':[]};mode='placement'
   else:inst=None
  elif k=='*END INSTANCE':inst=None
  elif k=='*STEP':step=par(s,'name')
  elif k=='*END STEP':step=None
  elif part in parts and k=='*NODE':mode='node'
  elif part in parts and k=='*ELEMENT':mode='element';etype=par(s,'type')
  elif part in parts and k in ('*BEAM SECTION','*BEAM GENERAL SECTION','*MASS','*ROTARY INERTIA'):parts[part]['sections'].append(s)
  if k in ('*BOUNDARY','*COUPLING','*KINEMATIC','*DISTRIBUTING','*RIGID BODY','*EQUATION','*MPC','*TIE','*CONNECTOR SECTION','*CONNECTOR MOTION','*NSET','*ELSET','*TRANSFORM','*INITIAL CONDITIONS','*CLOAD'):
   block={'part':part,'step':step,'header':s,'data':[]}
 else:
  if mode=='node':
   a=s.split(',');parts[part]['nodes'][int(a[0])]=[float(x) for x in a[1:4]]
  elif mode=='element':
   a=[int(x) for x in s.split(',') if x.strip()];parts[part]['elements'][a[0]]={'type':etype,'nodes':a[1:]}
  elif mode=='placement':instances[inst]['placement'].append(s)
  if block is not None:block['data'].append(s)
close()
assert parts and instances
result={'inp_sha256':hashlib.file_digest(p.open('rb'),'sha256').hexdigest(),'parts':parts,'instances':instances,'RNA_keyword_blocks':keywords}
for name,b in parts.items():
 beams={i:e for i,e in b['elements'].items() if e['type'].upper().startswith('B3')}
 graph={}
 for e in beams.values():
  n=e['nodes'];assert len(n)==2,n
  graph.setdefault(n[0],set()).add(n[1]);graph.setdefault(n[1],set()).add(n[0])
 seen=set();components=[]
 for n in graph:
  if n in seen:continue
  stack=[n];ids=set()
  while stack:
   k=stack.pop()
   if k in ids:continue
   ids.add(k);stack.extend(graph[k]-ids)
  seen.update(ids)
  components.append({'nodes':sorted(ids),'endpoints':sorted(k for k in ids if len(graph[k])==1),'branch_nodes':sorted(k for k in ids if len(graph[k])>2)})
 b['beam_components']=components
 print('RNA_PART',name,'nodes',len(b['nodes']),'beams',len(beams),'components',[(len(c['nodes']),c['endpoints'],c['branch_nodes']) for c in components],flush=True)
 for c in components:
  for n in c['endpoints']+c['branch_nodes']:print('RNA_NODE',n,b['nodes'][n],flush=True)
print('RNA_INSTANCES',instances,flush=True)
for k in keywords:
 if re.search(r'BOUNDARY|COUPLING|RIGID BODY|CONNECTOR|TIE|EQUATION|MPC|INITIAL CONDITIONS',k['header'],re.I):print('RNA_CONSTRAINT',k['part'],k['step'],k['header'],k['data'][:8],flush=True)
(out/'topology.json').write_text(json.dumps(result,indent=2))
