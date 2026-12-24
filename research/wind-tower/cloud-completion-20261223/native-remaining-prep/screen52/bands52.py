import re,sys,hashlib,json
from pathlib import Path
def build(src,dst):
 raw=src.read_bytes();s=raw.decode('latin1');nl='\r\n' if b'\r\n' in raw else '\n'
 sets=[];outputs=[];record={}
 for m in re.finditer(r'(?ims)^\*Part,\s*name=([CS]SEG_\d+)\s*$(.*?)^\*End Part',s):
  name,part=m.groups()
  def table(pattern):
   a=re.search(r'(?ims)^'+pattern+r'[ \t]*\r?\n(.*?)^\*',part)
   return [[float(k) for k in line.split(',') if k.strip()] for line in a[1].splitlines() if line.strip()]
  nodes={int(a):b for a,_,b,_ in table(r'\*Node')}
  es=table(r'\*Element,\s*type=C3D8[RI]')
  assert all(len(e)==9 for e in es)
  levels={int(e[0]):sum(nodes[int(i)] for i in e[1:])/8 for e in es}
  y=min(levels.values());ids=sorted(i for i,v in levels.items() if abs(v-y)<1.e-4)
  assert len(ids)>=8 and name+'-1' in s and 'SCR_'+name not in s
  record[name]=dict(local_y_m=y,ids=ids)
  sets.append('*Elset, elset=SCR_'+name+', instance='+name+'-1')
  sets.extend(', '.join(map(str,ids[i:i+12])) for i in range(0,len(ids),12))
  outputs.extend(['*Element Output, elset=SCR_'+name,'E' if name in ('CSEG_31','SSEG_01') else 'S, E'])
 assert len(record)==35 and s.count('*End Assembly')==1 and s.count('*Modal Dynamic')==1
 pos=s.index('*Output, history',s.index('*Output, field',s.index('*Modal Dynamic')))
 add=nl.join(outputs)+nl;defs=nl.join(sets)+nl
 new=(s[:pos]+add+s[pos:]).replace('*End Assembly',defs+'*End Assembly')
 assert new.replace(add,'',1).replace(defs,'',1)==s
 with dst.open('xb') as f:f.write(new.encode('latin1'))
 dst.with_suffix('.json').write_text(json.dumps(dict(source_sha256=hashlib.sha256(raw).hexdigest(),candidate_sha256=hashlib.sha256(dst.read_bytes()).hexdigest(),bands=record),indent=2))
 print(src,len(record),sum(len(v['ids']) for v in record.values()))
if __name__=='__main__':build(*map(Path,sys.argv[1:]))


