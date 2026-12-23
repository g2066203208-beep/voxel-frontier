import sys,os,json,csv,pathlib
from pathlib import Path
sys.path.insert(0,'D:/WT52/Pair20261220/runtime/packages')
os.environ['MPLCONFIGDIR']=os.path.abspath('scratch')
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
p=Path('../A100_OneClick'),Path('.')
assert (p[0]/'base_motion_mps2.csv').read_bytes()==(p[1]/'base_motion_mps2.csv').read_bytes()
fig,axes=plt.subplots(3,1,figsize=(11,7),sharex=True,layout='constrained')
res={}
for d,name,color,fy in zip(p,['A100','IR120'],['#345f8a','#c54d23'],[315,295]):
 s=json.loads((d/'extracted/summary.json').read_text())
 q=json.loads((d/'plate_peaks_MPa_s_el_ip.json').read_text())
 r,j=[np.loadtxt(d/('extracted/'+k+'.csv'),delimiter=',',skiprows=1) for k in ['RNA_reference','joint_frames']]
 assert s['ring_output_complete'] and len(q)==48 and len(r)==19000 and len(j)==1901
 assert np.isfinite(j).all() and np.isfinite(r).all()
 with open(d/'extracted/ring_outputs.csv') as f:
  sets={}
  for row in csv.DictReader(f):sets.setdefault(row['set'],[]).append(float(row['t_s']))
  assert len(sets)==36 and all(np.allclose(t,j[:,0]) for t in sets.values())
 i=int(j[:,1].argmax())
 res[name]=dict(f1=s['initial']['modal_frequencies_Hz'][0],PT_MN=s['initial']['PT_MN'],PEEQ0=s['initial']['flange_PEEQ_max'],yield_MPa=fy,plate48_MPa=q[0][0],plate_t=q[0][1],flange_MPa=j[i,1],flange_t=j[i,0],element=int(j[i,2]),ip=int(j[i,3]),radius_m=j[i,4],outer_MPa=max(j[:,5]),U_m=max(r[:,9]),A_mps2=max(r[:,10]),screening_ratio=j[i,1]/fy)
 for ax,(a,k,title,unit) in zip(axes,[(r,9,'RNA horizontal relative displacement','m'),(r,10,'RNA horizontal absolute acceleration','m/s²'),(j,1,'Flange maximum linearized total Mises stress, 0.05 s sampling','MPa')]):
  ax.plot(a[:,0],a[:,k],color=color,lw=1.2 if name=='A100' else .85,ls='-' if name=='A100' else '--',label=name)
  ax.set_title(title,loc='left',fontsize=10);ax.set_ylabel(unit);ax.set_xlim(0,95);ax.grid(alpha=.15)
  ax.spines[['top','right']].set_visible(False)
axes[0].legend(ncol=2)
axes[-1].set_xlabel('Time (s)')
fig.suptitle('TCU068  /  Two horizontal components  /  Earthquake only')
fig.savefig('pair.png',dpi=200)
res['change_percent']={k:100*(res['IR120'][k]/res['A100'][k]-1) for k in ['f1','PT_MN','PEEQ0','plate48_MPa','flange_MPa','outer_MPa','U_m','A_mps2','screening_ratio']}
print(res);Path('pair.json').write_text(json.dumps(res,indent=2))

