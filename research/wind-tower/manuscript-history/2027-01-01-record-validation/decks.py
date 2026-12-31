"""Construct a matched pair in separate working directories. python decks.py D:/WT52 A90
Only use the two historical model versions and three specified wind inputs.
"""
from pathlib import Path as P
import sys,hashlib,re,json,csv,itertools,math
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(f,h):
 v=f.read_bytes();assert sha(v)==h and b'\r' not in v,(f,sha(v));return v
def parts(s):
 u=s.index(b'*Part, name=CSEG_31\n*Node\n')+len(b'*Part, name=CSEG_31\n*Node\n');v=s.index(b'*Element,',u)
 return s[:u],s[u:v],s[v:]
def wind(s,d):
 a=s[s.index(b'*Amplitude,'):s.index(b'*Step, name=PT_BALANCE')].split(b'*Amplitude, name=PE_X')[0]
 assert a.count(b'*Amplitude,')==150 and a.count(b'\n599.950,')==150
 c=b''.join(re.findall(rb'^\*Cload, op=NEW, amplitude=.*?\n.*?\n',s,re.M));assert c.count(b'*Cload,')==150
 assert c.count(b'R46_')==288 and c.count(b'SET_RNA_RP')==6
 k=d.encode()+b'_'
 ax,cl=[q.replace(b'V19_',k)for q in (a,c)]
 assert ax.replace(k,b'V19_')==a and cl.replace(k,b'V19_')==c
 return ax,cl,sha(a),sha(c)
def build(root,name):
 assert __debug__ and name in ('A90','B90')
 w=P(name)
 assert not w.exists() and not P('PAUSE').exists() and P.cwd().drive.upper()=='D:'
 d=root/'I8R/NEW21_pilot_20261226';assert not (d/'PAUSE_EQ').exists()
 orig=checked(d/'stage1_synthesis_20261226/run.inp','c9b35fe1c448093203e5ba92a5346bb8ad72710997e6057221b8bba3c5575a50')
 alt=checked(root/'WE50_R05_7308_20261229/CONC10/run.inp','e389a8b7768e63cf73ccea592cf9bb39e6c1d75891b3bab087a9a48562f3680c')
 a,n,z=parts(orig);a1,m,z1=parts(alt);assert a==a1 and z==z1
 diff=[]
 for r,t in itertools.zip_longest(n.splitlines(),m.splitlines()):
  if r==t:continue
  label,x,y,q=map(float,r.split(b','));i,x2,y2,q2=map(float,t.split(b','))
  assert i==label and y==y2 and .69<y<2.11 and abs(x*q2-x2*q)<1e-8
  dr=1000*(math.hypot(x,q)-math.hypot(x2,q2));xi=y/2.8
  assert abs(dr-40*xi*(1-xi)*(.5 if dr<6 else 1))<.0001
  diff.append([int(label),dr])
 assert len(diff)==288
 s=orig if name=='A90' else alt
 pr=s[:s.index(b'*Amplitude,')]
 bal=s[s.index(b'*Step, name=PT_BALANCE'):s.index(b'*Step, name=MODAL_30')]
 assert pr.count(b'*End Assembly\n')==1 and b'11761,11904,12994,13026,13458,13668\n' in pr
 # These are output-only sets in the existing mesh.
 pr=pr.replace(b'*End Assembly\n',b'*Elset, elset=VAL_C, instance=CSEG_31-1\n162, 138, 186, 174\n*Elset, elset=VAL_F, instance=FLANGE_SOLID-1\n13452,11761,11904,12994,13026,13458,13668\n*Elset, elset=VAL_S, instance=SSEG_01-1\n1, 97\n*End Assembly\n')
 p=checked(d/'pulse90_20261227/run.inp','6c491bf68b011303a195c90525c05c43e40b2718253e0348f1e6a054477450b6')
 assert bal==p[p.index(b'*Step, name=PT_BALANCE'):p.index(b'*Step, name=MODAL_90')]
 pamp=p[p.index(b'*Amplitude,'):p.index(b'*Step, name=PT_BALANCE')]
 assert pamp.count(b'*Amplitude,')==2 and b'0.,0.,0.005,100.,0.010,0.,240.,0.'in pamp
 data=dict(base=sha(orig),modified=sha(alt),source=sha(s),change_count=len(diff),node_text=sha(parts(s)[1]),reference_pulse=sha(p),balance=sha(bal),winds={},inputs={},increments={})
 dynW={};wd=[]
 for lab,file,hs in [('W11',None,sha(orig)),('W25','W98/phase1_match/U25_1ETM_S05_A100/run.inp','7c3cb6ef32ce8685b24634c3e9ba8d3ba82980cf1d7fa4eb64cefc54e15781b8'),('W50','W98/screen/U50_1EWM50_S02_YM8_A100/run.inp','7159562cbfa567b87cff06a2a98528c4fd81e41c616777395fe458b43b56d11c')]:
  amp,cl,ha,hc=wind(orig if file is None else checked(root/file,hs),lab)
  wd.append(amp);dynW[lab]=cl
  data['winds'][lab]=dict(source=hs,amplitudes=ha,cload=hc,renamed=sha(amp))
 assert len({r['cload'] for r in data['winds'].values()})==1
 pkg=d/'package'
 with (pkg/'input_manifest63.csv').open(encoding='utf-8-sig')as f:rows=list(csv.DictReader(f))
 eq=[]
 for key,tag,t0,hs in [('NEW21_I7D_D07','ED',30000,'b4ad743df8813e704dbee9ecad6a76c30ca781f1d899bca19e75ac00d3ee366a'),('NEW21_I8R_R02','ER',0,'9d3db1c9e0c6f8edddb4a6128fd4b6641ef82e9fbdfe97784cfe0503bd57df89')]:
  r=next(r for r in rows if r['case_id']==key);assert r['input_sha256']==hs and r['status']=='HOLD_RESEARCH_CANDIDATE'
  x=checked(pkg/r['input_file'],hs);head=b'*Amplitude, name=PE_'
  for group,kk in zip(x.split(head)[1:],'XZ'):
   lines=group.splitlines();assert lines[0].startswith(kk.encode()+b',') and len(lines)==1+int(r['npts'])
   out=[head+lines[0]]
   if t0:out.append(b'0.000,0.')
   for i,l in enumerate(lines[1:]):
    stamp,value=l.split(b',')
    assert abs(float(stamp)-i*.005)<1e-9 and (i or float(value)==0.)
    out.append(('%.3f,'%((t0+i*5)/1000)).encode()+value)
   eq.append((b'\n'.join(out)+b'\n').replace(b'name=PE_',b'name='+tag.encode()+b'_'))
  data['inputs'][tag]=dict(id=key,sha256=hs,delay=t0/1000.,npts=int(r['npts']))
 stress=b''.join(b'*Element Output, elset='+group+b', directions=YES\nS\n'for group in [b'SET_CSEG_ALL_ACTIVE',b'SET_SSEG_ALL_ACTIVE',b'FLANGE_SOLID-1.SET_ALL',b'PT_36X15P2-1.SET_PT_ALL_ELEMS'])
 m0=orig[orig.index(b'*Step, name=MODAL_30'):orig.index(b'*Step, name=WE_114_D05')]
 modal=m0.replace(b'MODAL_30',b'MODAL_90').replace(b'\n30,',b'\n90,').replace(b'*Node Output\nU\n',b'*Node Output\nU\n'+stress)
 assert modal.count(stress)==1 and b'normalization=mass\n90,' in modal
 def dynamic(lab,inc,windname=None,gm=None,control=False):
  o=(f'*Step, name={lab}, perturbation\nIndependent linear perturbation of gravity state.\n*Modal Dynamic, CONTINUE=NO\n0.005,{inc*.005:.3f}\n').encode()
  if windname:o+=dynW[windname]
  if gm:
   for ix,num in enumerate([1,3]):
    tag=gm[ix]
    o+=f'*Base Motion, dof={num}, type=ACCELERATION, amplitude={tag}\n'.encode()
  o+=b'*Restart, write, frequency=0\n'
  every=1500 if control else inc
  o+=f'*Output, field, op=NEW, frequency={every}\n'.encode()+b'*Node Output, nset=SET_RNA_RP\nU,A\n'
  if control or windname:o+=stress
  o+=b'*Output, history, op=NEW, frequency=1\n*Node Output, nset=SET_RNA_RP\nU1,U3,A1,A3\n*Modal Output\nGU, GA\n'
  if control:
   o+=b'*Output, history, frequency=10\n'
   for ns in [b'VAL_C',b'VAL_S',b'VAL_F']:o+=b'*Element Output, elset='+ns+b'\nS11,S22,S33,S12,S13,S23\n'
  data['increments'][lab]=inc
  return o+b'*End Step\n'
 end=[dynamic('PX',48000,gm=('PE_X','PE_Z')),dynamic('PZ',48000,gm=('PE_Z','PE_X')),dynamic('ER02',29766,gm=('ER_X','ER_Z'),control=True)]
 for lab in ['W11','W25','W50']:end.append(dynamic(lab,119990,windname=lab))
 end.append(dynamic('W25D07',23979,'W25',('ED_X','ED_Z'),True))
 w.mkdir();(w/'scratch').mkdir()
 h=hashlib.sha256()
 with (w/'run.inp').open('xb')as out:
  for b in [pr,pamp,*wd,*eq,bal,modal,*end]:
   out.write(b);h.update(b)
 data['new_sha256']=h.hexdigest();data['bytes']=(w/'run.inp').stat().st_size
 if name=='B90':
  b0=(P('A90')/'run.inp').read_bytes()
  assert sha(b0)==json.loads(P('A90_input.json').read_text())['new_sha256']
  assert b0.count(n)==1 and b0.replace(n,m,1)==(w/'run.inp').read_bytes()
  data['only_C31_nodes_changed']=True
 with P(name+'_input.json').open('x')as fp:json.dump(data,fp,indent=2)
 print(name,data['new_sha256'],data['bytes'],data['increments'])
if __name__=='__main__':build(P(sys.argv[1]),sys.argv[2])
