"""Through-thickness bisection of every C3D8I in A100. Original face vertices and IDs are retained."""
from pathlib import Path as P
import numpy as np, hashlib, json, io, re
def sha(b):return hashlib.sha256(b).hexdigest()
assert __debug__ and P.cwd().drive.upper()=='D:' and not P('run.inp').exists()
b=P('../operating_20261226/run.inp').read_bytes()
assert sha(b)=='5b650a41fc013712024e51d50e030fb96a6232293e33d6ffcb366c7e9cabebf7'
i=b.index(b'*Part, name=FLANGE_SOLID\n*Node\n')+len(b'*Part, name=FLANGE_SOLID\n*Node\n')
j=b.index(b'*Element, type=C3D8I\n',i);k=b.index(b'*Elset',j);l=b.index(b'*End Part',k)
a=np.loadtxt(io.BytesIO(b[i:j]),delimiter=',');e=np.loadtxt(io.BytesIO(b[j:k].split(b'\n',1)[1]),delimiter=',',dtype=int)
np0=2592;ne=2304
assert a.shape==(4*np0,4) and e.shape==(3*ne,9)
assert np.array_equal(a[:,0],np.arange(1,len(a)+1)) and np.array_equal(e[:,0],np.arange(1,len(e)+1))
assert np.array_equal(e[:,5:],e[:,1:5]+np0)
assert np.all(a.reshape(4,np0,4)[:,:,[1,3]]==a[:np0,[1,3]])
mid=a[:-np0].copy();mid[:,0]+=len(a);mid[:,2]=(a[:-np0,2]+a[np0:,2])*.5
aa=np.vstack([a,mid])
# Child labels 1..6912 are the lower halves. Upper halves have a 6912 offset.
ec=e.copy();ec[:,5:]=e[:,1:5]+len(a)
ed=e.copy();ed[:,0]+=len(e);ed[:,1:5]=ec[:,5:]
ee=np.vstack([ec,ed])
assert np.array_equal(ee[:ne,1:5],e[:ne,1:5])
assert np.array_equal(ee[-ne:,5:],e[-ne:,5:]) and np.array_equal(ee[:len(e),5:],ee[len(e):,1:5])
assert len(np.unique(ee[:,1:]))==len(aa)
def vols(x,el):
 c=x[el[:,1:5]-1,1:];f=x[el[:,5:]-1,1:]
 assert np.array_equal(c[:,:,[0,2]],f[:,:,[0,2]])
 ar=np.sum(c[:,:,2]*np.roll(c[:,:,0],-1,axis=1)-c[:,:,0]*np.roll(c[:,:,2],-1,axis=1),axis=1)/2
 h=f[:,0,1]-c[:,0,1]
 assert np.all(h>0) and np.all(ar>0)
 return ar*h
v=vols(a,e);vv=vols(aa,ee);assert np.allclose(v,vv[:len(e)]+vv[len(e):],rtol=1e-10,atol=1e-15)
ds=io.StringIO();np.savetxt(ds,mid,fmt=['%d','%.12g','%.12g','%.12g'],delimiter=', ')
ds.write('*Element, type=C3D8I\n');np.savetxt(ds,ee,fmt='%d',delimiter=', ')
sets=b[k:l].decode().replace('    1,  6912,     1','    1, 13824,     1').replace(' 4609,  6912,     1','11521, 13824,     1')
assert sets.count('11521')==2 and sets.count('13824')==3 and sets.count('1225')==2
start=b.index(b'*Step, name=E_D05,');end=b.index(b'*Step, name=WE_114_D05,')
s=b[l:start];pts=b'4849,4992,6082,6114,6546,6756'
assert s.count(pts)==1
p0=[int(t) for t in pts.split(b',')];p1=[x+len(e) for x in p0]
s=s.replace(pts,(','.join(map(str,p1))).encode())
deck=b[:j]+ds.getvalue().encode()+sets.encode()+s+b[end:]
assert deck.count(b'*Modal Dynamic, CONTINUE=NO')==1 and deck.count(b'*Cload, op=NEW')==150 and deck.count(b'*Base Motion')==2
assert deck[deck.index(b'*Step, name=WE_114_D05,'):]==b[end:]
assert deck[deck.index(b'*Amplitude'):deck.index(b'*Step, name=WE_114_D05,')]==b[b.index(b'*Amplitude'):start]
for step in ['PT_BALANCE','Gravity','MODAL_30']:
 assert deck.count(('*Step, name='+step+',').encode())==1
with P('run.inp').open('xb') as out:out.write(deck)
info=dict(source_sha256=sha(b),refined_sha256=sha(deck),same_combination_step_sha256=sha(b[end:]),same_amplitudes_prestress_gravity_modal_sha256=sha(b[b.index(b'*Amplitude'):start]),plate_elements=[len(e),len(ee)],plate_nodes=[len(a),len(aa)],volume_m3=[v.sum(),vv.sum()],layers=[3,6],original_top_samples=p0,refined_top_samples=p1,lower_child_offset=0,upper_child_offset=len(e),top_bottom_connectivity_unchanged=True)
P('mesh_input.json').write_text(json.dumps(info,indent=2)+'\n')
print(sha(deck))
