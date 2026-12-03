from pathlib import Path
import numpy as np,pandas as pd
w=Path('work/he_modal');d=pd.read_csv(w/'modal_sections.csv')
assert len(d)==30*35
s=d.query("section=='SSEG_04-1'").sort_values('mode');omega=2*np.pi*s.freq.to_numpy();ux=s.ux.to_numpy()
rna=np.load('outputs/整塔简化研究_V2/simple_modes.npz')['top'][:,0]
dk=d.query('mode==1').sort_values('height');h=dk.height/158;ref=-.99689*h**6+3.31473*h**5-4.57971*h**4+3.08299*h**3+.17888*h**2;ref/=ref.iloc[-1];v=dk.ux/dk.ux.iloc[-1];dk.assign(R57=v,He=ref).to_csv(w/'mode-shape.csv',index=False)
print('MAC',(ref@v)**2/(ref@ref)/(v@v),'maxdiff',max(abs(v-ref)))
rows=[]
for n in [1,2,5,10,20,30]:
 U=np.column_stack([ux,rna])[:n]/omega[:n,None];C=U.T@U;rows.append([n,*C.flatten(),1e-3/C[0,0],1e-3/C[1,1]])
pd.DataFrame(rows,columns='n ring_ring ring_rna rna_ring rna_rna ring_kN_m rna_kN_m'.split()).to_csv(w/'flexibility.csv',index=False)
# Compare frozen candidate motions; maintain identical loading and numerical method for all variants.
q=Path('work/he_stiff/replay.py').read_text(encoding='utf8')
q=q[q.index('dt=.02;'):];q=q.replace("V[-2,i]","observation[i]").replace("path=w/f'rec{id}'","path=Path('work/he_stiff')/f'rec{id}'").replace("w/'earthquake.csv'","w/(model+'.csv')").split("(w/'sources.json')")[0]
import re,hashlib
from scipy.signal import cont2discrete,lfilter
gamma=np.loadtxt('outputs/整塔简化研究_V2/participation.txt')[:,0]
for model,scale,observation in [('native_ring',1.,ux),('native_rna',1.,rna),('scaled_ring',634.283470008451/rows[-1][-2],ux),('scaled_rna',634.283470008451/rows[-1][-2],rna)]:
 om=omega*np.sqrt(scale);exec(q, dict(globals()))
print(pd.read_csv(w/'scaled_ring.csv').query("modes==30 and scaling=='scale_full_then_cut'").to_string(index=False))

