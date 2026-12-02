from pathlib import Path
import numpy as np,pandas as pd,json,hashlib,shutil,re
from matplotlib import pyplot as plt,font_manager
o=Path(__file__).resolve().parent;z=np.load(o/'all_native_rings.npz')
s=pd.read_csv(o/'transfer_cases.csv');R=z['radii_m'].max(axis=(1,2))[s.upper-2];mom=np.hypot(s.Mx_MNm,s.Mz_MNm);pr=json.loads((o/'prestress_receipt.json').read_text())
s['e_over_R_low']=mom/(s.N_MN*R);s['e_over_R_design_conditional']=mom/((s.N_MN+pr['central_increment_MN'])*R);s.to_csv(o/'admissibility.csv',index=False)
T=pd.read_csv(o/'native_area_traces.csv');l=[]
for i,v in T.groupby('odb'):
 a=v.pivot(index='time',columns='upper',values='CAREA_m2');loss=100*(1-a/a.iloc[0])
 for ratio in (1,5,10,20,30,40):
  for j in loss:
   ss=loss[j][loss[j]>=ratio];l.append(dict(odb=i,threshold_pct=ratio,upper=j,first_time=ss.index[0] if len(ss) else None))
pd.DataFrame(l).to_csv(o/'first_crossings.csv',index=False)
a=pd.read_csv(o/'all_native_joints.csv');x=a.query('time==5');bb=pd.concat([pd.read_csv(o/f'bench_{n}.csv') for n in [48,96]])
base=bb.query("step=='CENTER'").set_index(['mesh','upper']).CAREA_m2
bb['area_pct']=[100*v.CAREA_m2/base.loc[(v.mesh,v.upper)] for _,v in bb.iterrows()];bb.to_csv(o/'joint_benchmark.csv',index=False)
fig,axes=plt.subplots(1,3,figsize=(12,3.7),layout='constrained')
font_manager.fontManager.addfont('C:/Windows/Fonts/msyh.ttc');plt.rcParams['font.family']='Microsoft YaHei'
plt.close(fig);fig,axes=plt.subplots(1,3,figsize=(12,3.7),layout='constrained')
for j in [2,17,18]:
 f=T.query('odb==1 and upper==@j');axes[0].plot(f.time,100*(1-f.CAREA_m2/f.CAREA_m2.iloc[0]),label=f"{z['height_m'][j-2]:.2f} m")
axes[0].set(xlim=(3.75,5.02),xlabel='纯风试算时间（s）',ylabel='接触面积损失（%）');axes[0].legend(fontsize=8)
axes[1].plot(100*(1-x.CAREA_over_initial),x.elevation_m,'o-',markersize=3);axes[1].set(xlabel='5 s 接触面积损失（%）',ylabel='接缝高度（m）')
ix=np.arange(4);block=bb.query('mesh==96')
for k,(f,label) in enumerate([('LOW_PRELOAD','低预压'),('DESIGN_FIXED_DEMAND','增加设计预压')]):
 v=block[block.step==f];axes[2].bar(ix+(k-.5)*.34,v.area_pct,width=.34,label=label)
axes[2].set_xticks(ix,['3.64','58.24','61.88','109.20']);axes[2].set(xlabel='接缝高度（m）',ylabel='定内力局部试件接触面积（%）',ylim=(0,115));axes[2].legend(fontsize=8)
for ax in axes:ax.grid(axis='y',alpha=.2)
fig.savefig(o/'joint_evidence.png',dpi=200);plt.close(fig)
for mesh in [48,96]:
 for ext in ['sta','msg','dat','odb']:
  f=Path('work/section_native')/f'joint{mesh}.{ext}';shutil.copyfile(f,o/f.name) if f.is_file() else None
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(2**20),b''):h.update(chunk)
 return h.hexdigest()
native=[Path(dir)/(name+'.'+ext) for dir,name in [('D:/temp/R57_native_bporgqk5','R57_PT_RETRY'),('D:/temp/R57_EQ_budget_A','R57_IMPACT_A')] for ext in ('inp','odb')]
if all(p.is_file() for p in native): (o/'input_digests.json').write_text(json.dumps({p.name:sha(p) for p in native},indent=2))
assert len(a)==330 and s.query("window=='common' and load=='combined' and upper==18").e_over_R_low.min()>1.95
print(bb[['mesh','upper','step','area_pct']].tail(8).to_string(index=False))
