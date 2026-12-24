from pathlib import Path
import csv,hashlib,json,zipfile
import numpy as np
z=zipfile.ZipFile('../I8source.zip')
q=list(csv.DictReader(z.read('63_input_manifest.csv').decode().splitlines()))
d=json.loads(z.read('exact_spectrum_summary.json'))
for g in d['groups']:
 if g['scenario'] in ('I7R','I8R'):
  t=np.array(g['target_mps2']);a=np.array(g['actual_mean_mps2'])
  print(g['scenario'],len(t),max(abs(a/t-1))*100)
  if g['scenario']=='I7R':old=t
  else:assert np.allclose(t/old,1.8)
def motion(p):
 lines=p.read_text(encoding='latin1').splitlines()
 def channel(k):
  i=next(i for i,l in enumerate(lines) if l.lower().startswith('*amplitude, name='+k.lower()+','))
  j=next(j for j in range(i+1,len(lines)) if lines[j].startswith('*'))
  return np.fromstring(','.join(lines[i+1:j]),sep=',').reshape(-1,2)
 keys=[l.split('amplitude=')[-1] for l in lines if l.lower().startswith('*base motion')]
 x,y=map(channel,keys[-2:]);assert np.allclose(x[:,0],y[:,0])
 return np.c_[x,y[:,1]]
with open('scale_check.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow('record,k7,k8,ratio,relative_residual,source'.split(','))
 for r in q:
  if r['scenario']!='I8R':continue
  k=r['record_id'];v=next((a for a in q if a['scenario']=='I7R' and a['record_id']==k),None)
  if not v:continue
  ratio=float(r['scale'])/float(v['scale'])
  if k=='EQ04':
   assert r['member_sha256']==v['member_sha256'];w.writerow([k,v['scale'],r['scale'],ratio,'','frozen file SHA256']);continue
  err=[]
  for m in ['A100','IR120']:
   x=motion(Path('../I7R6')/(k+'_'+m)/'run.inp');y=motion(Path('I8R_'+k+'_'+m)/'run.inp')
   assert np.allclose(x[:,0],y[:,0])
   err.append(np.max(abs(x[:,1:]*ratio-y[:,1:]))/np.max(abs(y[:,1:])))
  w.writerow([k,v['scale'],r['scale'],ratio,max(err),'both INP pairs'])

