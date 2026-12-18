from audit import *
import numpy as np,zipfile,io
sys.path.insert(0,str(o/'research/wind-tower/experiments/FLANGE_INNER_RING_20261217'));from prepare import part
assert sha(P('wind.zip'))=='e386c31acaa5c29b0be331b58582f8ed6f3ee6cbac4f41fd17bce3dbdd6d70cc'
z=zipfile.ZipFile('wind.zip');recv=json.load(open('ntm.json'))
def read(f):
 b=z.read('NTM/'+f);assert hashlib.sha256(b).hexdigest()==recv['files'][f]['sha256'];return b.decode()
v=np.loadtxt(io.StringIO(read('external_resultants.csv')),delimiter=',',skiprows=1);t=v[:,0];assert np.allclose(t,np.arange(12001)*.05)
s=files['W'].read_text();assert sha(files['W'])=='66eef2b542e745ea593fbe7d6771911d60f62ebde5a34e42a4c4f09675f48bbb'
assert '1,           0.,         160.,           0.' in s and '*Nset, nset=SET_RNA_RP\n 1,' in s
F=v[:,1:4];M=v[:,4:7];rp=np.array([0,160,0]);Q=M-np.cross(rp,F);T=np.zeros_like(F);L=T.copy();points={};models={}
for name,ins,nums in re.findall(r'\*Nset, nset=(\w+), instance=(\S+)\n([^*]+)',read('tower_assembly_nsets.inc')):
 if ins not in models:models[ins]=part(s[:s.index('*Amplitude,')],ins[:-2])
 mod=models[ins];nodes=[int(i) for i in re.findall(r'\d+',nums)];p=np.array([mod['nodes'][n]+mod['tr'] for n in nodes]);points[name]=(len(nodes),p.mean(0));assert np.ptp(p[:,1])<1e-5
assert len(points)==72
am=read('tower_amplitudes.inc');cl=read('tower_dynamic_cloads.inc');vals={}
for name,data in re.findall(r'\*Amplitude, name=(\w+), time=STEP TIME\n([^*]+)',am):
 x=np.fromstring(data.replace(',',' '),sep=' ').reshape(-1,2);assert np.allclose(x[:,0],t);vals[name]=x[:,1]
for name,node,j,w in re.findall(r'\*Cload, amplitude=(\w+)\n(\w+), (\d), (\S+)',cl):
 n,pos=points[node];assert abs(n*float(w)-1)<1e-12;tf=vals[name][:,None]*np.eye(3)[int(j)-1];T+=tf;L+=np.cross(pos,tf)
err=[float(np.max(abs(a-b))) for a,b in [(T,v[:,7:10]),(L,v[:,10:13]),(T+F,v[:,13:16]),(L+Q+np.cross(rp,F),v[:,16:19])]];print('residual F,M,Fn,Mn',err,'peak moment',abs(L).max(),flush=True);assert err[0]<.01 and err[1]<20 and err[2]<.01 and err[3]<20
for j,x in enumerate(np.column_stack([F,Q]).T):
 am+='*Amplitude, name=HW_RNA%d, time=STEP TIME\n'%(j+1)+''.join('%.3f, %.15e\n'%p for p in zip(t,x));cl+='*Cload, amplitude=HW_RNA%d\nSET_RNA_RP, %d, 1.\n'%(j+1,j+1)
y=s.replace('*End Assembly',read('tower_assembly_nsets.inc')+'*End Assembly');y=re.sub(r'(?im)^\*Amplitude,.*\n[^*]*','',y);y=y.replace('*Step, name=PT_BALANCE',am+'*Step, name=PT_BALANCE');y=re.sub(r'(?im)^\*Cload,.*\n[^*]*','',y).replace('0.005,600.0,1e-7,0.005\n','0.005,110.000\n'+cl.replace('*Cload,','*Cload, op=NEW,')).replace('name=DYN_NTM_PILOT','name=HW22_NTM');assert y.count('*Cload,')==150 and y.count('*Amplitude,')==150 and '1.28e+09' in y and y.count('*Material,')==s.count('*Material,')
d=P('H22');d.mkdir(exist_ok=True);f=d/'run.inp';assert not f.exists();f.write_bytes(y.encode());(d/'source.json').write_text(json.dumps(dict(input_sha256=sha(f),duration=110,dt=.005,archive=sha('wind.zip'),base=sha(files['W']),ref_m=rp.tolist(),errors_N_Nm=err,full_samples=len(t),loads='NTM22 external aero only; 144 native ring CLOAD + 6 at RP, fixed RNA, no reaction, no aero feedback'),indent=2))
