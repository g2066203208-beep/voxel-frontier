from pathlib import Path
import re,hashlib,json,numpy as np
sha=lambda b:hashlib.sha256(b).hexdigest()
base=Path('baseline_source/R57_EQ04.inp').read_bytes(); bs=base.decode('ascii').replace('\r\n','\n')
for t,h in [(100,'c51650b7ba732546e45d0152399954793ea7962b6b29a08b9edcde844eb1eef5'),(120,'d588624d342e0a0ee02edbba8bf7dc7fd1025a12ecac34f407d605bfe0108766'),(140,'43456910b5f424a487da1500b3ddc782a3f3a0dd3c816f54194959f83028833c')]:
 data=base if t==100 else next(Path('prepared_candidates').glob('IR%d_*.inp'%t)).read_bytes();assert sha(data)==h
 s=data.decode('ascii').replace('\r\n','\n'); assert s[s.index('*Step, name=PT_BALANCE'):]==bs[bs.index('*Step, name=PT_BALANCE'):]
 amps=re.findall(r'(?im)^\*Amplitude,[^\n]*\n([^*]+)',s);assert amps==re.findall(r'(?im)^\*Amplitude,[^\n]*\n([^*]+)',bs)
 a,b=[np.fromstring(x.strip().replace('\n',','),sep=',').reshape(-1,2) for x in amps]; i=5600; assert a[i,0]==b[i,0]==28
 ax,az=-a[i,1],-b[i,1];g=np.linalg.norm([ax,9.81,az]);z=s[:s.index('*Step, name=MODAL_30')];start=z.index('*Step, name=GRAVITY_CHECK');probe=z[start:z.index('*End Step',start)+9].replace('name=GRAVITY_CHECK','name=STATIC_EQ04_VECTOR_28').replace('Check equilibrium without artificial contact damping.','Monotonic body force probe, not time history.').replace(', GRAV, 9.81, 0., -1., 0.',', GRAV, %.14g, %.14g, %.14g, %.14g'%(g,ax/g,-9.81/g,az/g));assert '9.81, 0.' not in probe
 out=(z+probe+'\n').replace('*Restart, write, overlay, frequency=50','*Restart, write, frequency=0').encode('ascii');assert out.count(b'*Step,')==4 and out.count(b'*End Step')==4
 d=Path('native')/('B%d'%t);d.mkdir(parents=True,exist_ok=True);f=d/'probe.inp';assert not f.exists();f.write_bytes(out);info=dict(source_sha=h,probe_sha=sha(out),screen='static proportional ramp after GRAVITY_CHECK',accel_m_s2=[ax,-9.81,az],EQ04_sample_s=28);(d/'source.json').write_text(json.dumps(info,indent=2));print(info)
