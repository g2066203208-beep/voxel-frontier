"""A100, NTM 11.4 + I7D D05. Circumferential bisection of each steel segment; straight chords, no geometry change."""
from pathlib import Path as P
import numpy as np,re,hashlib,io,json,sys
sys.path.insert(0,str(P('../mesh_20261226').resolve()))
import os
wd=P.cwd();os.chdir('../mesh_20261226')
from compare_mesh import D
os.chdir(wd)
def sha(x):return hashlib.sha256(x).hexdigest()
p=P('../mesh_20261226/run.inp')
assert __debug__ and P.cwd().drive.upper()=='D:' and not P('run.inp').exists()
b=p.read_bytes()
assert sha(b)=='8ab1d5e0b41feef7b76d86917f24855029f011f8552e96ad72bbcd3819f1559b'
head,tail=b.split(b'*Amplitude',1)
s=head.decode('ascii');results=[]
def volumes(x,e):
 j=np.linalg.det(np.einsum('iak,eac->eikc',D,x[e[:,1:]-1,1:]))
 assert j.min()>0
 return j.sum(1)
for n in range(1,5):
 key='SSEG_%02d'%n
 i=s.index('*Node\n',s.index('*Part, name='+key+'\n'))+6;j=s.index('*Element, type=C3D8I\n',i);k=s.index('*Nset',j);l=s.index('*End Part',k)
 a=np.loadtxt(io.StringIO(s[i:j]),delimiter=',');e=np.loadtxt(io.StringIO(s[j:k].split('\n',1)[1]),delimiter=',',dtype=int)
 assert a.shape==(240,4) and e.shape==(96,9) and np.array_equal(e[:,5:],(e[:,1:5]+9)%240+1)
 assert np.array_equal(a[:,0],np.arange(1,241)) and np.array_equal(e[:,0],np.arange(1,97))
 x=a.copy();x[:,0]+=240;x[:,1:]=(a[:,1:]+np.roll(a[:,1:],-10,axis=0))/2
 y=np.vstack([a,x])
 left=e.copy();right=e.copy();right[:,0]+=96
 left[:,5:]=e[:,1:5]+240;right[:,1:5]=left[:,5:]
 ee=np.vstack([left,right])
 assert np.array_equal(ee[:,5:][ee[:,0]<=96],ee[96:,1:5])
 v=volumes(a,e);w=volumes(y,ee)
 assert np.allclose(w[:96]+w[96:],v,rtol=1.e-10,atol=1.e-14)
 for z in [0,4]:
  assert np.array_equal(y[z:240:5],a[z::5])
  assert np.allclose(y[240+z::5,2],a[z::5,2])
 st=io.StringIO();np.savetxt(st,x,fmt=['%d','%.14g','%.14g','%.14g'],delimiter=', ')
 st.write('*Element, type=C3D8I\n');np.savetxt(st,ee,fmt='%d',delimiter=', ')
 sets=s[k:l]
 def expand(lines):
  for old,new in [(240,480),(96,192),(236,476),(93,189)]:
   lines=re.sub(r'(?m)^(\s*\d+,\s*)'+str(old)+r'(?=,)',lambda x:x.group(1)+str(new),lines)
  return lines
 new=expand(sets)
 assert new.count('192')==3 and new.count('189')==2 and new.count('480')==2
 s=s[:j]+st.getvalue()+new+s[l:]
 rg=r'(?m)^\*(?:Nset|Elset), [^\n]*?(?:SET_SSEG_ALL_ACTIVE|SET_TOWER_TOP), instance='+key+r'-1, generate\n[^\n]+'
 s,num=re.subn(rg,lambda x:expand(x.group(0)),s)
 assert num==(4 if n==4 else 2)
 results.append(dict(part=key,volumes_m3=[v.sum(),w.sum()],max_parent_volume_difference_m3=abs(v-w[:96]-w[96:]).max()))
def relevant(t):
 return re.findall(r'(?m)^\*(?:Tie,|Coupling,|Nset, nset=R46_)[^\n]*\n[^\n]+',t)
assert relevant(s)==relevant(head.decode('ascii'))
out=s.encode('ascii')+b'*Amplitude'+tail
assert out.count(b'*Cload, op=NEW')==150 and out.count(b'*Base Motion')==2 and out.count(b'*Modal Dynamic')==1
with open('run.inp','xb') as f:f.write(out)
m=dict(baseline_sha256=sha(b),new_sha256=sha(out),common_from_first_amplitude_sha256=sha(b'*Amplitude'+tail),steel_segments=results,steel_element_count=[384,768],sectors=[24,48],layers=6,original_load_nodes_preserved=True,unchanged_ties=True)
P('circ_input.json').write_text(json.dumps(m,indent=2)+'\n')
print(sha(out))
