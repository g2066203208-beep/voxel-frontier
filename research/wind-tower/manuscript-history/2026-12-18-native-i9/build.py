from audit import *
import shutil
assert [sha(files[k]) for k in 'WCEI']==['66eef2b542e745ea593fbe7d6771911d60f62ebde5a34e42a4c4f09675f48bbb','4a245a569e89b03d46cf3e955baf9d8c37fdd43a83cbbcc78128b8a495b6b947','2a18029a328ae9201c1a8daa3868558fb2d1bcdecb4a76e25e316198bee1064a','5721717cd3d2ff92764a0c6524c83dfee331b1da17e6f1d30f5f2dc4c950d756']
e=files['E'].read_text();i=files['I'].read_text()
patterns=[r'(?ims)^\*Part, name='+n+r'\s*\n.*?^\*End Part[^\n]*' for n in ('FLANGE_SOLID','PT_36X15P2')]+[r'(?ims)^\*Material, name=Q355_(?:FLANGE_PLATE_T100|AR_MACHINED_BLANK_T120)\s*\n.*?(?=^\*Material)']
def transfer(s):
 for pat in patterns:
  a,b=[re.findall(pat,u) for u in (e,i)];assert len(a)==len(b)==1 and s.count(a[0])==1
  s=s.replace(a[0],b[0])
 return s
assert transfer(e)==i
for k in 'WC':
 x=files[k].read_text();y=transfer(x);assert clean(split(y)[0])==clean(split(i)[0]) and list(map(clean,split(y)[-4:-1]))==list(map(clean,split(i)[-4:-1]))
 assert len(re.findall('(?im)^\\*Equation',y))==108 and y.count('*Cload,')==150 and y.count('*Base Motion')==(2 if k=='C' else 0)
 assert y[y.index('*Initial Conditions, type=STRESS'):]==x[x.index('*Initial Conditions, type=STRESS'):]
 old='0.005,600.000' if k=='C' else '0.005,600.0,1e-7,0.005';assert y.count('\n'+old+'\n')==1
 y=y.replace('\n'+old+'\n','\n0.005,110.000\n');d=P(k);d.mkdir(exist_ok=True);f=d/'run.inp';assert not f.exists();f.write_bytes(y.encode());z=dict(original=sha(files[k]),IR120=sha(files['I']),input_sha256=sha(f),duration=110,dt=.005,wind_cloads=150,changes=['FLANGE_SOLID','PT_36X15P2','Q355 flange material','modal step data 0.005,110.000'],version=2025,cpus=5,memory='3200 mb');print(z);(d/'source.json').write_text(json.dumps(z,indent=2))
