from pathlib import Path
import pandas as pd,numpy as np,subprocess
w=Path('work/he_parameters').resolve();o=Path('outputs/何原型参数与复现');peaks=pd.read_csv('outputs/何泽瑜动力响应复现/原图蓝线正峰.csv');train=peaks.iloc[:8];t=train.peak_t_s.to_numpy();y=train.peak_m.to_numpy();rate=-np.polyfit(t,np.log(y),1)[0]
f=.139;om=2*np.pi*f;xi=rate/om
# Start at the first digitized positive crest, with unit modal mass and zero velocity.
s=f"""*Heading
He 8DOF first-mode free-decay surrogate, unit modal mass
*Node
1,0.,0.,0.
*Element,type=MASS,elset=M
1,1
*Mass,elset=M
1.
*Element,type=SPRING1,elset=K
2,1
*Spring,elset=K
1
{om**2:.12g}
*Element,type=DASHPOT1,elset=C
3,1
*Dashpot,elset=C
1
{2*rate:.12g}
*Nset,nset=RP
1
*Boundary
1,2,3
*Step,name=Initialize
*Static
1.,1.
*Boundary
1,1,1,{y[0]}
*End Step
*Step,name=Release,inc=10000,nlgeom=NO
*Dynamic,direct,alpha=0
0.05,160.
*Boundary,op=NEW
1,2,3
*Cload
1,1,0.
*Output,history,frequency=1
*Node Output,nset=RP
U1
*End Step
"""
# Abaqus implicit dynamics releases BC reaction by a step change using explicit amplitude below.
s=s.replace('*Step,name=Release,inc=10000,nlgeom=NO','*Step,name=Release,inc=10000,nlgeom=NO,amplitude=STEP')
(w/'HeDecay.inp').write_text(s);(o/'标定参数.txt').write_text(f'He table 3-4: f={f} Hz; first 8 digitized crests: decay={rate:.8f}/s, xi={xi:.8f}; start t={t[0]}, u={y[0]} m',encoding='utf8')
with (w/'abaqus.log').open('w') as log:subprocess.run(['cmd','/c','abaqus','job=HeDecay','cpus=1','interactive'],cwd=w,stdout=log,stderr=subprocess.STDOUT,check=True)
