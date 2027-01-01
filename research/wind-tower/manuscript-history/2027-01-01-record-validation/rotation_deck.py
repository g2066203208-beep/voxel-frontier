"""Derive the 90-mode diagnostic from the archived refined meshes.
Keep only the two diagnostic impulses and the same 8R02 time history. No new earthquake.
The existing calculation under 11.4 m/s plus D05 is not repeated.
"""
from pathlib import Path as P
import numpy as np,hashlib,sys,io,json,re
def js(f):return json.loads(P(f).read_text(encoding='utf-8-sig'))
def sha(b):return hashlib.sha256(b).hexdigest()
def verify(f,h):
 b=f.read_bytes();assert sha(b)==h,(str(f),sha(b),h);return b
def split(b,key=b'*Part, name=CSEG_31\n'):
 i=b.index(key);j=b.index(b'*End Part',i)
 return b[:i],b[i:j],b[j:]
def mesh(b):
 a=split(b)[1].split(b'*Node\n',1)[1]
 upper,lower=a.split(b'*Element, type=',1)
 t,s=lower.split(b'\n',1)
 x=np.loadtxt(io.BytesIO(upper),delimiter=',');c=np.loadtxt(io.BytesIO(s.split(b'*',1)[0]),delimiter=',',dtype=int)
 for k in [x,c]:assert np.array_equal(k[:,0],np.arange(1,len(k)+1))
 return t.decode(),x[:,1:],c[:,1:]-1
def canonical(pre):
 b=pre
 for h in [b'*Elset, elset=AUDIT_C_TOP, instance=CSEG_31-1',b'*Nset, nset=SET_CSEG_ALL_ACTIVE, instance=CSEG_31-1, generate',b'*Elset, elset=SET_CSEG_ALL_ACTIVE, instance=CSEG_31-1, generate']:
  i=b.index(h);j=b.index(b'\n*',i)
  b=b[:i]+b[j:]
 x,_,z=split(b)
 return x+z
def vols(x,c):
 from sections90 import der
 J=np.einsum('qaj,eak->eqjk',der,x[c]);w=np.linalg.det(J)
 assert w.min()>0
 return w.sum(axis=1)
def make(root,code):
 assert __debug__ and code in ['RA9','IA9','RB9','IB9'] and P.cwd().drive.upper()=='D:'
 path=P(code);d=root/'I8R'/'NEW21_pilot_20261226'
 assert not P('PAUSE').exists()and not(d/'PAUSE_EQ').exists()
 first=code[0]+'4';design=code[1]+'90';donor=first+'B'
 ref=js('../'+donor+'_input.json')
 prior=verify(P('..')/donor/'run.inp',ref['new_sha256'])
 if code[1]=='A':
  a=verify(d/'stage2_joint_20261227'/'localE_20261228'/'balanceA100'/first/'run.inp',ref['parent_sha256'])
  save=d/'stage2_transfer_20261229'/first
  raw=verify(save/'restart.inp',ref['continuation_sha256'])
  hist=a+b'\n'+raw.split(b'*Restart, read, step=1, inc=20\n',1)[1].lstrip(b'\n')
  assert sha(hist)==ref['paired_unmodified_input_sha256']
  assert split(hist)[0]==split(prior)[0] and split(hist)[2]==split(prior)[2]
 else:hist=prior
 h=js(design+'_input.json')
 src=verify(P(design)/'run.inp',h['new_sha256'])
 pre=hist.split(b'*Amplitude,',1)[0]
 original=src.split(b'*Amplitude,',1)[0]
 sets=b'*Elset, elset=VAL_C, instance=CSEG_31-1\n162, 138, 186, 174\n*Elset, elset=VAL_F, instance=FLANGE_SOLID-1\n13452,11761,11904,12994,13026,13458,13668\n*Elset, elset=VAL_S, instance=SSEG_01-1\n1, 97\n'
 assert original.count(sets)==1 and canonical(original.replace(sets,b''))==canonical(pre)
 # Read the child at the same parent corner for each concrete history output.
 labels=np.array([162,138,186,174]);new_labels=4*labels
 s2=sets.replace(b'162, 138, 186, 174',b', '.join(str(n).encode()for n in new_labels))
 first_type,x0,c0=mesh(src);typ,x,c=mesh(pre)
 assert first_type=='C3D8R' and typ=='C3D8'+code[0] and len(c)==4*len(c0)==1536
 assert len(x)==2160 and abs(x[:720]-x0).max()<1e-7
 v0=vols(x0,c0);v1=vols(x,c)
 error=float(abs(v1.reshape(-1,4).sum(1)-v0).max());assert error<1e-8
 assert pre.count(b'*End Assembly\n')==1
 pre=pre.replace(b'*End Assembly\n',s2+b'*End Assembly\n')
 bal=src[src.index(b'*Step, name=PT_BALANCE'):src.index(b'*Step, name=MODAL_90')]
 assert bal==hist[hist.index(b'*Step, name=PT_BALANCE'):hist.index(b'*Step, name=MODAL_30')]
 px=src[src.index(b'*Amplitude, name=PE_X'):src.index(b'*Amplitude, name=W11_')]
 er=src[src.index(b'*Amplitude, name=ER_X'):src.index(b'*Step, name=PT_BALANCE')]
 steps=src[src.index(b'*Step, name=PT_BALANCE'):src.index(b'*Step, name=W11,')]
 body=pre+px+er+steps
 assert body.count(b'*Amplitude,')==4 and body.count(b'*Base Motion')==6 and body.count(b'*Step,')==6
 assert body.endswith(b'*End Step\n') and b'*Cload, op=NEW' not in body
 assert body.count(b'*Modal Dynamic, CONTINUE=NO')==3
 base=dict(case=code,parent=design,parent_sha256=h['new_sha256'],mesh_source=donor,mesh_input_sha256=sha(hist),prior_input_sha256=ref['new_sha256'],only_top_mesh_and_output_sets=True,
  C31_element=typ,C31_nodes=len(x),C31_elements=len(c),C31_reference_volume=float(v0.sum()),C31_new_volume=float(v1.sum()),max_parent_volume_error=error,top_child_labels=new_labels.tolist(),
  unchanged_outside_C31=sha(canonical(original.replace(sets,b''))),unchanged_initial_modal_impulse_ER02_sha256=sha(steps),
  inputs={'ER':h['inputs']['ER']},increments={k:h['increments'][k]for k in ('PX','PZ','ER02')},bytes=len(body),new_sha256=sha(body))
 path.mkdir(exist_ok=True);(path/'scratch').mkdir(exist_ok=True)
 for f,b in [(path/'run.inp',body),(P(code+'_input.json'),(json.dumps(base,indent=1)+'\n').encode())]:
  if f.exists():assert f.read_bytes()==b
  else:
   with f.open('xb')as stream:stream.write(b)
 if code.startswith('I')and P('R'+code[1:]).exists():
  test=P('R'+code[1:]+'/run.inp').read_bytes()
  m,part,z=split(test)
  assert body==m+part.replace(b'*Element, type=C3D8R\n',b'*Element, type=C3D8I\n')+z
 print(code,typ,len(c),error,len(body),sha(body),flush=True)
if __name__=='__main__':
 for c in sys.argv[2:]:make(P(sys.argv[1]),c)
