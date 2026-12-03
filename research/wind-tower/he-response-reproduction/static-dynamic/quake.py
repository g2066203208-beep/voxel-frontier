from pathlib import Path
import re,json,numpy as np,pandas as pd
from scipy.linalg import eigh
from scipy.signal import cont2discrete, lfilter
import hashlib
w=Path('work/he_stiff')
# Reuse the frozen assembly and static calibration. Frequency and seismic response are withheld.
s=(w/'static.py').read_text(encoding='utf-8-sig');s=s[:s.index('rows_out=[]')]
exec(s);src=src[:src.index('  for cutoff,ks')]
exec(src.replace('for steel_factor in (1,2):','for steel_factor in [1]:'))
ev,V=eigh(k0*(slopes[.5]*1000/kt),m0,subset_by_index=[0,29]);om=np.sqrt(ev);influence=np.tile([1.,0.],len(k0)//2);gamma=V.T@m0@influence
dt=.02;xi=.01438470;results=[];mdata=[]
for id,station,comp in [(157,'San Onofre','N33E'),(158,'San Onofre','N57W'),(202,'Whittier Narrows Dam','S37E'),(203,'Whittier Narrows Dam','S53W')]:
 path=w/f'rec{id}';b=path.read_bytes();lines=b.decode('ascii').splitlines()
 count=int(lines[15].split()[0]);nums=np.fromstring(' '.join(lines[45:45+(count+9)//10]),sep=' ');assert len(nums)==count
 assert abs(dt-float(re.search(r'INTERVALS OF\s+([.0-9]+)',lines[16])[1]))<1e-10
 hdr=float(re.search(r'%\s*([-\d.]+)',lines[17])[1]);tm=float(re.search(r'AT\s*([\d.]+)',lines[17])[1])
 # Convert to physical units using the archive peak; normalized response is invariant to a constant multiplier.
 acc=nums*abs(hdr)/100/max(abs(nums));assert abs(abs(acc[round(tm/dt)])-abs(hdr)/100)<.005
 mdata.append(dict(station=station,component=comp,file=id,sha256=hashlib.sha256(b).hexdigest(),duration=(count-1)*dt,peak_header_cm_s2=hdr,dt=dt,url='https://www.ngdc.noaa.gov/hazard/data/cdroms/EQ_StrongMotion_v1/data/usaca13/records/usaca13.'+str(id)))
 for convention in ['scale_full_then_cut','cut_then_scale']:
  a=acc[:951];a=a*3.10/max(abs(acc) if convention.startswith('scale_full') else abs(a));ag=np.r_[a,np.zeros(5000)]
  asum=np.zeros_like(ag);disp=asum.copy()
  for i,omega in enumerate(om):
   A=[[0.,1.],[-omega**2,-2*xi*omega]];B=[[0.],[-gamma[i]]]
   Ad,Bd,C,D,_=cont2discrete((np.array(A),np.array(B),np.eye(2),np.zeros((2,1))),dt,method='foh')
   from scipy.signal import ss2tf
   num,den=ss2tf(Ad,Bd,C,D);q,v=[lfilter(nu,den,ag) for nu in num];disp+=V[-2,i]*q
   asum+=V[-2,i]*(-gamma[i]*ag-omega**2*q-2*xi*omega*v)
   if i+1 in [10,20,30]:results.append([id,station,comp,convention,i+1,max(abs(a)),max(abs(disp)),max(abs(asum)),max(abs(asum+ag))])
pd.DataFrame(results,columns='id station component scaling modes input_PGA U_m rel_A abs_A'.split()).to_csv(w/'earthquake.csv',index=False)
(w/'sources.json').write_text(json.dumps(mdata,indent=2))
print(pd.read_csv(w/'earthquake.csv').query("modes==30 and scaling=='scale_full_then_cut'").round(3).to_string(index=False))

