from pathlib import Path
import numpy as np,pandas as pd
from scipy.signal import lfilter
base=Path('work/v18')
def newmark(force,w,xi,dt):
 # Average-acceleration Newmark = trapezoidal update for the first-order state.
 h=dt/2;A=np.array([[0,1],[-w*w,-2*xi*w]]);H=np.eye(2)-h*A/2;T=np.linalg.solve(H,np.eye(2)+h*A/2);c=np.linalg.solve(H,[0,h/2])
 p=np.empty(2*len(force)-1);p[::2]=force;p[1::2]=(force[1:]+force[:-1])/2;f=p[1:]+p[:-1];out=[]
 for i in (0,1):
  k=1-i;out.append(np.r_[0,lfilter([c[i],T[i,k]*c[k]-T[k,k]*c[i]], [1,-np.trace(T),np.linalg.det(T)],f)][::2])
 return np.column_stack(out)
phase_source=(base/'phase.py').read_text(encoding='utf8')
for data in ['base','external']:
 import sys;sys.argv=['check.py']
 dest=base/('check_'+data);dest.mkdir(exist_ok=True)
 if data=='external':exec((base/'holdout.py').read_text(encoding='utf-8-sig').split('s=(base/')[0])
 assignment="s['state']=newmark"+(";s['quake']=suite" if data=='external' else "")
 s=phase_source.replace("histories={};exec(v);w=Path('work/v18')","v=v.replace('for n in [8,9,10]:',"+repr(assignment+'\nfor n in [8,9,10]:')+");histories={};exec(v);w=dest")
 exec(s)


