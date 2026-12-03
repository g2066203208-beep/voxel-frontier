from pathlib import Path
import re,subprocess,io,json
import numpy as np,pandas as pd
from scipy.linalg import eigh
o=Path('outputs/何泽瑜动力响应复现')
deck=Path('work/v16/formal/ETM_EQ04/ETM_EQ04.inp').read_text()
geom=pd.read_csv(io.BytesIO(subprocess.check_output(['git','-C','work/r57repo','show','origin/main:research/wind-tower/references/extracts/REF008-he2024-geometry.tsv'])),sep='\t')
results=[]
for steel_factor in (1,2):
 for k in [1,2,4]:
  nd=2*(35*k+1);K=np.zeros((nd,nd));M=K.copy();zlast=0;rows=list(geom.itertuples())
  for j,r in enumerate(rows):
   steel=j>=31
   material='Q355_TOWER_T16_40' if steel else re.search(r'^\*Part, name=CSEG_%02d\s*\n[\s\S]*?\*Solid Section, elset=SET_ALL, material=(C\d+)'%(j+1),deck,re.M|re.I)[1]
   mb=deck.split('*Material, name='+material+'\n')[1].split('*Material,')[0];E=float(re.search(r'\*Elastic\s*\n\s*([^,]+)',mb)[1]);rho=float(re.search(r'\*Density\s*\n\s*([^,]+)',mb)[1])
   factor=steel_factor if steel else 1
   prev=r if j in [0,31] else rows[j-1];L=(r.z_top_m-zlast)/k;zlast=r.z_top_m
   for sub in range(k):
    t=(sub+.5)/k;D=factor*((1-t)*prev.size_m+t*r.size_m);th=((1-t)*prev.thickness_mm+t*r.thickness_mm)*.001
    A=np.pi/4*(D**2-(D-2*th)**2);I=np.pi/64*(D**4-(D-2*th)**4)
    ke=E*I/L**3*np.array([[12,6*L,-12,6*L],[6*L,4*L**2,-6*L,2*L**2],[-12,-6*L,12,-6*L],[6*L,2*L**2,-6*L,4*L**2]])
    me=rho*A*L/420*np.array([[156,22*L,54,-13*L],[22*L,4*L**2,13*L,-3*L**2],[54,13*L,156,-22*L],[-13*L,-3*L**2,-22*L,4*L**2]])
    ix=slice(2*(j*k+sub),2*(j*k+sub)+4);K[ix,ix]+=ke;M[ix,ix]+=me
  M[-2,-2]+=446006+105520+3*41692.855
  om2=eigh(K[2:,2:],M[2:,2:],subset_by_index=[0,0],eigvals_only=True)[0];f=np.sqrt(om2)/(2*np.pi);results.append([steel_factor,k,f,100*(f/.1361-1)])
df=pd.DataFrame(results,columns=['steel_size_to_diameter','elements_per_segment','first_Hz','difference_vs_He_Abaqus_pct']);df.to_csv(o/'原型梁频率核查.csv',index=False);print(df.to_string(index=False))
