from pathlib import Path
import sys,hashlib,json,re
from prepare import part,sha
base=Path(sys.argv[1]);assert sha(base)=='2a18029a328ae9201c1a8daa3868558fb2d1bcdecb4a76e25e316198bee1064a'
s=base.read_text(encoding='utf8');b=Path('baseline_source/R57_EQ04.inp').read_text(encoding='utf8')
def mat(x):return re.search(r'(?ims)^\*Material, name=Q355_(?:FLANGE_PLATE_T100|AR_MACHINED_BLANK_T\d+)\s*\n.*?(?=^\*Material)',x)
def eqs(x):return re.findall(r'(?im)^\*Equation\s*\n[^*]+',x)
assert len(eqs(s))==108 and eqs(s)==eqs(b) and mat(s)[0]==mat(b)[0]
for name in ('FLANGE_SOLID','PT_36X15P2','SSEG_01','CSEG_31'):
 x=part(s,name);y=part(b,name);assert x['text']==y['text'] and (x['tr']==y['tr']).all()
for t,h in [(120,'d588624d342e0a0ee02edbba8bf7dc7fd1025a12ecac34f407d605bfe0108766'),(140,'43456910b5f424a487da1500b3ddc782a3f3a0dd3c816f54194959f83028833c')]:
 candidate=next(Path('prepared_candidates').glob('IR%d_*.inp'%t));assert sha(candidate)==h;c=candidate.read_text(encoding='utf8');pieces=[(mat(s).span(),mat(c)[0])]
 for name in ('FLANGE_SOLID','PT_36X15P2'):pieces.append((part(s,name)['span'],part(c,name)['text']))
 out=s
 for (a,z),data in sorted(pieces,reverse=True):out=out[:a]+data+out[z:]
 assert out[out.index('*Initial Conditions, type=STRESS'):]==s[s.index('*Initial Conditions, type=STRESS'):] and eqs(out)==eqs(s)
 d=Path('native')/('R%d'%t);d.mkdir(exist_ok=True);f=d/'eq.inp';assert not f.exists();f.write_bytes(out.encode())
 info=dict(R4=sha(base),candidate=h,actual=sha(f),changed=['FLANGE_SOLID','PT_36X15P2','Q355 flange material'],unchanged='R4 equations, constraints, PT 1280 MPa, elastic concrete, model and step settings, entire EQ04 history. Line endings normalized LF.');(d/'source.json').write_text(json.dumps(info,indent=2));print(info)
