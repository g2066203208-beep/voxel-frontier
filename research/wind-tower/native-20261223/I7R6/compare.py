import csv,json,sys,hashlib
from pathlib import Path
sys.path.insert(0,'D:/WT52/Pair20261220/runtime/packages')
import numpy as np
import os
os.environ['MPLCONFIGDIR']=str(Path('EQ04_A100/scratch').resolve())
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
data=list(csv.DictReader(open('verified.csv')))
results=[]
labels=[]
for record in ('EQ02','EQ04','EQ05','TCU068'):
 row=[r for r in data if r['record']==record]
 if len(row)!=2:continue
 a,b=row
 assert a['model']=='A100' and b['model']=='IR120'
 folders=[Path('../A100_OneClick'),Path('../IR120_TCU068')] if record=='TCU068' else [Path(record+'_'+m) for m in ['A100','IR120']]
 assert (folders[0]/'base_motion_mps2.csv').read_bytes()==(folders[1]/'base_motion_mps2.csv').read_bytes()
 ja,jb=[np.loadtxt(f/'extracted/joint_frames.csv',skiprows=1,delimiter=',') for f in folders]
 assert np.array_equal(ja[:,0],jb[:,0])
 ix,iy=[np.argmax(j[:,1]) for j in (ja,jb)]
 out={'record':record,'t100':ja[ix,0],'t120':jb[iy,0],'A100_at_t100':ja[ix,1],'IR120_at_t100':jb[ix,1],'A100_at_t120':ja[iy,1],'IR120_at_t120':jb[iy,1]}
 for k in ['U_m','A_mps2','flange_MPa','outer_MPa','plate48_MPa','stress_over_yield']:
  out[k+'_change_pct']=100*(float(b[k])/float(a[k])-1)
 results.append(out);labels.append(record)
with open('pairing.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=results[0]);w.writeheader();w.writerows(results)
fig,axs=plt.subplots(2,2,figsize=(10,6.4),layout='constrained')
for ax,k,title in zip(axs.flat,['U_m','A_mps2','flange_MPa','outer_MPa'],['Top displacement (m)','Top absolute acceleration (m/s²)','Flange stress (MPa)','Outer region stress (MPa)']):
 for i,name,c in [(0,'A100','#23638b'),(1,'IR120','#bb521f')]:
  vals=[float(next(r[k] for r in data if r['record']==rec and r['model']==name)) for rec in labels]
  ax.bar(np.arange(len(labels))+(i-.5)*.37,vals,.36,label=name,color=c)
 ax.set_xticks(np.arange(len(labels)),labels)
 ax.set_title(title,loc='left',fontsize=11)
 ax.spines[['top','right']].set_visible(False)
 ax.grid(axis='y',alpha=.15)
axs[0,0].legend()
fig.suptitle('I7R  /  Paired earthquake records   •   Linearized stress screening',fontweight='bold')
fig.savefig('pairs.png',dpi=200)

