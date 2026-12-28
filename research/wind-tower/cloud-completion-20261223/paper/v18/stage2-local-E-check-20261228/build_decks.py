from pathlib import Path as P
import re,hashlib,json,os,sys,shutil
here=P(__file__).resolve().parent
pilot=here.parents[1]
ref=pilot/'stage1_synthesis_20261226'
pt=pilot/'stage2_identification_20261226'
assert __debug__ and here.drive.upper()=='D:' and not (pilot/'PAUSE_EQ').exists()
sha=lambda b:hashlib.sha256(b).hexdigest()
raw=(ref/'run.inp').read_bytes()
assert sha(raw)=='c9b35fe1c448093203e5ba92a5346bb8ad72710997e6057221b8bba3c5575a50'
base=raw.decode('ascii')
assert '\r' not in base
fstart=base.index('*Output, field, op=NEW',base.index('*Step, name=WE_114_D05,'))
fstop=base.index('*Output, history, op=NEW',fstart)
ptspec=json.loads((pt/'pt_input.json').read_text())
fields=ptspec['reduced_field_block']
assert 'elset=PLATE_CHECK' in fields and fields.count('frequency=50')==1
fields=fields.replace('*Node Output, nset=R46_36_U\n','*Node Output, nset=R46_31_L\nU\n*Node Output, nset=R46_33_U\nU\n*Node Output, nset=R46_36_U\n')
assert '*Node Output, nset=R46_31_L' in fields
def make(code,level,part,orig,old,GPa):
 name=code+'_'+str(level)
 target=here/name
 assert not target.is_symlink()
 target.mkdir(exist_ok=True)
 (target/'scratch').mkdir(exist_ok=True)
 assert (target/'scratch').resolve().parent==target
 x=base.index('*Material, name='+orig+'\n')
 y=base.index('*Material, name=',x+1)
 card=base[x:y]
 assert card.count('*Elastic')==1 and card.count(old)==1
 number=str(int(GPa*1.e9))+'.'
 assert abs(float(number)/float(old)-level/100.)<1.e-12
 copy=card.replace('name='+orig,'name='+name).replace(old,number)
 part0=base.index('*Part, name='+part+'\n')
 part1=base.index('*End Part',part0)
 sec='*Solid Section, elset=SET_ALL, material='+orig+'\n'
 assert base[part0:part1].count(sec)==1
 p=base.index(sec,part0)
 assert p<part1<x<y<fstart<fstop
 sec1=sec.replace('material='+orig,'material='+name)
 deck=base[:p]+sec1+base[p+len(sec):y]+copy+base[y:fstart]+fields+base[fstop:]
 assert deck.count(copy)==deck.count(sec1)==deck.count(fields)==1
 assert deck.replace(copy,'').replace(sec1,sec).replace(fields,base[fstart:fstop])==base
 assert deck[deck.index('*Step, name=PT_BALANCE,'):deck.index(fields)]==base[base.index('*Step, name=PT_BALANCE,'):fstart]
 raw2=deck.encode('ascii')
 inp=target/'run.inp'
 if not inp.exists():
  with inp.open('xb')as w:w.write(raw2)
 assert sha(inp.read_bytes())==sha(raw2)
 print(name,part,orig,number,sha(raw2),flush=True)
 return dict(job=name,parameter=code,level=level,part=part,original=orig,E_Pa=int(float(number)),sha256=sha(raw2),reverted_sha256=sha(raw))
allrows=[]
for key,part,old,rawE,pair in [('ES01','SSEG_01','Q355_TOWER_T16_40','2.06e+11',[203.94,208.06]),('EC31','CSEG_31','C65','3.65e+10',[36.135,36.865])]:
 for level,g in zip([99,101],pair):allrows.append(make(key,level,part,old,rawE,g))
manifest=dict(reference_sha256=sha(raw),jobs=allrows,history_sha256=sha(base[fstop:].encode()),field_output=fields)
t=here/'inputs.json'
if not t.exists():
 with t.open('x',encoding='utf8')as f:json.dump(manifest,f,indent=2)
assert json.loads(t.read_text())==manifest
