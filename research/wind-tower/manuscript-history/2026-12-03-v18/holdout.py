from pathlib import Path
import json,io,zipfile
import pandas as pd,numpy as np
base=Path('work/v18');external=base/'external'; suite={};meta=[]
for p in sorted(external.glob('*.zip')):
 z=zipfile.ZipFile(p);a=pd.read_csv(io.BytesIO(z.read('acceleration_SI.csv')));q=json.loads(z.read('QC.json'));station=q['station']
 if station=='DSLC':
  ang=np.deg2rad(63);en=a.iloc[:,1].to_numpy();nn=a.iloc[:,2].to_numpy();east=en*np.sin(ang)-nn*np.cos(ang);north=en*np.cos(ang)+nn*np.sin(ang)
 else:east=a.E_m_s2;north=a.N_m_s2
 t=a.iloc[:,0].to_numpy();t=t-t[0];ts=np.arange(round(t[-1]/.005)+1)*.005;assert abs(t[-1]-ts[-1])<1e-6
 suite[station]=(ts,np.stack([np.interp(ts,t,east),-np.interp(ts,t,north)]));meta.append([station,q['event'],t[-1],float(np.max(np.abs(east))),float(np.max(np.abs(north)))])
pd.DataFrame(meta,columns=['station','event','duration','east_PGA','north_PGA']).to_csv(external/'records.csv',index=False)
s=(base/'phase.py').read_text(encoding='utf8')
s=s.replace('histories={};exec(v);w=Path(\'work/v18\')','v=v.replace("for n in [8,9,10]:","s[\'quake\']=suite\\nfor n in [8,9,10]:");histories={};exec(v);w=Path(\'work/v18/external\')')
exec(s)
