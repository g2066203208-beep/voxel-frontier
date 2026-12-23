from pathlib import Path as P
import re,json,csv,hashlib,zipfile,sys
sys.path.insert(0,'D:/WT52/Pair20261220/runtime/packages')
import numpy as np
sha=lambda b:hashlib.sha256(b).hexdigest()
q=P('../quake'); z=zipfile.ZipFile(next(q.glob('*.zip')))
rs=json.loads((q/'seismic-inp/receipt.json').read_bytes())['records']
def amp(s,n):
 b=s.split('*Amplitude, name='+n+',')[1].split('\n',1)[1].split('*')[0]
 return np.fromstring(b.replace(',',' '),sep=' ').reshape(-1,2)
for row in csv.DictReader(open('selection.csv',encoding='utf-8-sig')):
 k=row['record_id']
 if not k.startswith('EQ'):continue
 rec=next(r for r in rs if r['case']==k and r['scenario']=='K4_CAP5')
 raw=z.read('K4_CAP5/R57_K4_CAP5_'+k+'.inp')
 assert sha(raw)==rec['new_inp_sha256']
 w=[amp(raw.decode(),n) for n in ('EQ_X_EAST_SI','EQ_Z_MINUS_NORTH_SI')]
 t=np.arange(int(row['npts']))*.005
 assert all(np.allclose(a[:,0],t,rtol=0,atol=1e-8) for a in w)
 v=np.array([a[:,1] for a in w])*float(row['scale'])/rec['candidate_raw_scale']
 peaks=np.max(abs(v),axis=1)
 print(k,peaks,rec['candidate_raw_scale'])
 assert np.allclose(peaks,[float(row['adjusted_PGA_'+n+'_mps2']) for n in 'XZ'],atol=1e-9,rtol=1e-8)
 if k=='EQ07':
  for f in ('A','A120'):
   old=P('../FE21',f,'run.inp').read_text()
   u=np.array([amp(old,'PE_'+n)[:,1] for n in 'XZ'])
   print(f,np.max(abs(u),axis=1),np.max(abs(u-v)))

 for name,sub,expected in [('A100','A100_OneClick','b55eedcd9487cb97cefb800ca1942846f477cf571935a2390595789213cc508d'),('IR120','IR120_TCU068','b6b828a4903ce12893ac8eeda5acdbdce68e15f507551a7288aac33e3cafd98c')]:
  base=P('..',sub)
  parent=(base/(name+'_I7R.inp')).read_bytes()
  assert sha(parent)==expected
  s=parent.decode('ascii').replace('\r','')
  for n,a in zip('XZ',v):
   body=''.join('%.3f,%.16e\n'%(i,j) for i,j in zip(t,a))
   s,c=re.subn(r'(\*Amplitude, name=TCU068_'+n+r', time=STEP TIME\n)[^*]+',lambda m:m[1]+body,s)
   assert c==1
  s=s.replace('TCU068',k).replace('0.005,94.995\n','0.005,%.3f\n'%t[-1])
  assert '0.005,%.3f\n'%t[-1] in s and s.count('*Base Motion')==2 and s.count('*Step,')==4 and '*Cload' not in s
  folder=P(k+'_'+name);folder.mkdir()
  (folder/'scratch').mkdir()
  (folder/'run.inp').write_bytes(s.encode())
  np.savetxt(folder/'base_motion_mps2.csv',np.c_[t,v.T],delimiter=',',header='t_s,A_X_mps2,A_Z_mps2',comments='',fmt=['%.3f','%.16e','%.16e'])
  meta=dict(source=row,archive=rec,parent=expected,deck_sha256=sha(s.encode()),ring_output_sets=json.loads((base/'preflight.json').read_bytes())['ring_output_sets'])
  (folder/'preflight.json').write_text(json.dumps(meta,ensure_ascii=True,indent=2))
  for script in ('extract.py','plate.py'):
   code=(base/script).read_text().replace('TCU068',k).replace('94.995','%.3f'%t[-1]).replace('19000',str(len(t))).replace(name+'_I7R.odb','run.odb')
   (folder/script).write_text(code,encoding='utf8')


