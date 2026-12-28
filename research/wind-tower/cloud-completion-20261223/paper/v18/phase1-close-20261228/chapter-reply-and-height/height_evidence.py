"""Read paired D05 native tables. Peaks are independent at each section, never a simultaneous load pattern."""
from pathlib import Path as P
import csv,json,math,hashlib
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
B=P('../../../operating_20261226')
F={}
def add(f):
 F[f.name if f.parent==B else f.parent.name+'/'+f.name]=dict(sha256=hashlib.sha256(f.read_bytes()).hexdigest(),bytes=f.stat().st_size)
def data(f):
 add(f)
 with f.open(encoding='utf-8-sig',newline='')as h:yield from csv.DictReader(h)
def write(f,a):
 with P(f).open('w',encoding='utf-8-sig',newline='')as h:
  out=csv.DictWriter(h,list(a[0]),lineterminator='\n');out.writeheader();out.writerows(a)
def gather():
 r=[]
 for k,b in [('W','W_114'),('E','E_D05'),('WE','WE_114_D05')]:
  f=B/b/'summary.json';add(f)
  s=json.loads(f.read_text('utf-8-sig'));assert s['case_id']==s['step']==b and s['status']=='EXTRACTED'and s['model']=='A100'and s['missing_RF_frames']==0
  start=0 if k=='E'else 120
  assert s['field_frames']==421+start
  for tab,field,n in [('ring_history.csv','ring',72),('section_resultants.csv','cut',143)]:
   lines={}
   for z in data(B/b/tab):
    j=int(z['frame'])-start
    if j<0:continue
    t=min(j*.25,104.995)
    assert abs(float(z['t_s'])-start*.25-t)<.00005
    h=float(z['height_m']);point=z[field]
    if field=='ring':
     comps={'U':(float(z['U1_rel_m']),float(z['U3_rel_m'])),'A':(float(z['A1_abs']),float(z['A3_abs']))}
    else:
     comps={'M':(float(z['delta_Mx_Nm'])*1e-6,float(z['delta_Mz_Nm'])*1e-6)}
    for m,(x,y)in comps.items():
     acc=lines.setdefault((point,m),[])
     assert len(acc)==j
     v=math.hypot(x,y);assert math.isfinite(v)
     acc.append((v,h,t,x,y))
   assert len(lines)==n*(2 if field=='ring' else 1)
   for (point,m),vals in lines.items():
    assert len(vals)==421 and len(set(l[1]for l in vals))==1
    value,h,t,x,y=max(vals,key=lambda w:w[0])
    r.append(dict(step=k,case=b,measure=m,site=point,y_m=h,peak=value,unit=dict(U='m',A='m/s²',M='MN·m')[m],global_s=round(t+30,3),elapsed_s=t,X=x,Z=y,frame_count=421))
 assert len(r)==861
 ref={(v['step'],v['key']):v for v in data(B/'native_events.csv')};checks=[]
 for v in r:
  name={('U','R46_36_U'):'T158_U',('A','R46_36_U'):'T158_A',('M','CUT123'):'C31_dM',('M','CUT125'):'FL_dM',('M','CUT127'):'S01_dM'}.get((v['measure'],v['site']))
  if name:
   t=ref[(v['step'],name)]
   assert abs(float(t['value'])-v['peak'])<2e-7 and float(t['global_s'])==v['global_s'],(v,t)
   checks.append(dict(**v,legacy_key=name,difference=v['peak']-float(t['value'])))
 assert len(checks)==15
 write('D05_profiles.csv',r);write('D05_15checks.csv',checks)
 P('D05_sources.json').write_text(json.dumps(F,indent=2)+'\n','utf-8')
 high=[max((x for x in r if x['step']==k and x['measure']==m),key=lambda x:x['peak'])for k in ('W','E','WE')for m in 'UAM']
 write('D05_controls.csv',high)
 for a in high:print(a['step'],a['measure'],a['site'],round(a['y_m'],3),round(a['peak'],4),a['global_s'])
 return r
def plot(r):
 mpl.rcParams.update({'font.family':['Arial','Microsoft YaHei','SimSun','DejaVu Sans'],'font.size':14,'axes.linewidth':.8,'axes.spines.right':False,'axes.spines.top':False,'xtick.direction':'out','ytick.direction':'out','pdf.fonttype':42,'path.simplify':False,'text.color':'#173752','axes.labelcolor':'#173752','axes.edgecolor':'#70879B','xtick.color':'#40586D','ytick.color':'#40586D'})
 fig,axs=plt.subplots(1,3,figsize=(13.0,5.03),sharey=True)
 fig.subplots_adjust(left=.075,right=.98,bottom=.171,top=.835,wspace=.24)
 for j,(m,lab)in enumerate([('U','水平相对位移 / m'),('A','水平绝对加速度 / (m/s²)'),('M','截面弯矩增量 / (MN·m)')]):
  ax=axs[j];ax.xaxis.set_major_locator(MaxNLocator(nbins=5,steps=[1,2,2.5,5,10]))
  for k,name,c,sty,z in [('WE','风与地震组合作用','#B83B0B','-',2),('E','单震','#098477',(0,(2,2)),3),('W','单风','#124F96',(0,(6,2)),4)]:
   track=sorted((x for x in r if x['step']==k and x['measure']==m),key=lambda x:(x['y_m'],x['site']))
   ax.plot([t['peak']for t in track],[t['y_m']for t in track],color=c,lw=3.15 if k=='WE'else 2.15,ls=sty,label=name,zorder=z)
  ax.set_xlabel(lab,labelpad=7,fontsize=14);ax.set_xlim(left=0);ax.set_ylim(0,162);ax.set_yticks([0,40,80,112,158])
  ax.tick_params(axis='both',labelsize=13);ax.grid(axis='x',lw=.65,color='#D4DFE8',zorder=0)
  for y in [40,80,158]:ax.axhline(y,lw=.65,color='#D4DFE8',zorder=0)
  ax.axhline(112,color='#566979',lw=1.1,linestyle=(0,(3.5,3.5)),zorder=0)
  if not j:
   ax.set_ylabel('高程 / m',labelpad=5)
   ax.text(.04,117,'钢混交界',color='#415D76',fontsize=12)
 handles,labels=axs[0].get_legend_handles_labels()
 fig.legend([handles[2],handles[1],handles[0]],[labels[2],labels[1],labels[0]],loc='upper center',frameon=False,ncols=3,columnspacing=3,handlelength=3.5,bbox_to_anchor=(.51,1.003),fontsize=14.5)
 fig.savefig('tower_D05_profile.png',dpi=180);fig.savefig('tower_D05_profile.pdf')
if __name__=='__main__':plot(gather())
