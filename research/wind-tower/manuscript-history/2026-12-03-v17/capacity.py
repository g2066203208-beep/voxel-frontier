from pathlib import Path
import runpy,pandas as pd,numpy as np
from scipy.optimize import brentq
w=Path('work/v17');ns=runpy.run_path(str(w/'source_loss.py'));make=ns['make_branch'];glob=make.__globals__;geom=ns['read_csv'](w/'geometry.csv');lengths=ns['segment_lengths'](geom)
def capacity(n,jack):
 glob['SIGMA_CON']=jack
 return make(n,geom,lengths,2.0,.75)[0]['Pe_MN']
target=39.75355895461417;g=pd.read_csv(w/'designs.csv');cap=[];jacks=[]
for n in g.strands:
 a=capacity(n,1280);cap.append(a);jacks.append(brentq(lambda x:capacity(n,x)-target,930,1280,xtol=1e-10) if a>=target-1e-10 and n!=8 else 1280 if n==8 else None)
assert abs(cap[2]-target)<1e-9
g['capacity_MN_at1280']=cap;g['required_jack_MPa']=jacks;g['force_feasible']=g.required_jack_MPa.notna();g.to_csv(w/'screen.csv',index=False);print(g[['strands','capacity_MN_at1280','required_jack_MPa','force_feasible']].to_string(index=False))

