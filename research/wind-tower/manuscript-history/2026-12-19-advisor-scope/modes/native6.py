"""python native6.py <repository> <output> ; place modes.json / R4_mode{1..4}.png alongside this file. Matplotlib + numpy + Pillow."""
from pathlib import Path as P
import csv,json,sys,hashlib,math,re
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
repo=P(sys.argv[1]);out=P(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
src=P(__file__).parent; ff='C:/Windows/Fonts/msyh.ttc'
font=ImageFont.truetype(ff,52)
m=json.loads((src/'modes.json').read_text())
sheet=Image.new('RGB',(2340,3210),'white')
for n,a in enumerate(m):
 img=Image.open(src/('R4_mode%d.png'%(n+1))).convert('RGB')
 x=(n%2)*1170;y=(n//2)*1605
 sheet.paste(img,(x,y))
 ImageDraw.Draw(sheet).text((x+584,y+1534),'（%s）第%d阶　%.4f Hz'%(chr(97+n),n+1,a['frequency_Hz']),anchor='mm',fill='#151a20',font=font)
sheet.save(out/'R4_modes.png')
d=repo/'research/wind-tower/he-response-reproduction'
files=[d/'mass-and-stiffness/native_translation.npz',d/'r57-native/modal_sections.csv',repo/'public/thesis-studio/inp-archive/R57_NATIVE_REPAIR/R57_NTM_PILOT.inp']
mod=np.load(files[0]);t=files[2].read_text().split('*Part, name=RNA_FLEX_DPM')[1].split('*End Part')[0].split('*Element')[0]
xyz={int(a[0]):list(map(float,a[1:])) for a in [x.split(',') for x in t.splitlines() if len(x.split(','))==4 and x.split(',')[0].strip().isdigit()]}
nod=mod['node'];co=np.array([xyz[i] for i in nod]);assert all(np.diff(nod[:153].reshape(3,51),axis=1).flat==1)
A=list(csv.DictReader(files[1].open(encoding='utf-8-sig')))
results={'SHA256':{p.name:sha(p) for p in files},'mass_kg':float(mod['mass'].sum()),'R57':[]}
mpl.rcParams.update({'font.family':'Microsoft YaHei','font.size':10,'axes.unicode_minus':False})
fig,axs=plt.subplots(2,2,figsize=(7,9.1),dpi=320)
fp=(out/'mode_points.csv').open('w',newline='',encoding='utf8')
w=csv.writer(fp);w.writerow(['mode','group','point','x_m','y_m','z_m','Ux','Uy','Uz','plot_factor'])
for j,ax in enumerate(axs.flat):
 U=mod['u'][j].astype(float);f=float(mod['freq'][j]);mass=mod['mass']
 tower=[a for a in A if int(a['mode'])==j+1];tower.sort(key=lambda v:float(v['height']));assert len(tower)==35
 h=np.array([float(a['height']) for a in tower]); V=np.array([[float(a['ux']),0.,float(a['uz'])] for a in tower]);rms=np.sqrt(np.average(np.sum(U[:153]**2,axis=1),weights=mass[:153]))
 ratio=100*np.sum(mass[:153]*np.sum(U[:153]**2,axis=1))/np.sum(mass*np.sum(U**2,axis=1))
 sc=24/max(np.linalg.norm(U,axis=1))
 results['R57'].append(dict(mode=j+1,freq=f,projection='x-z',eta_pct=ratio,blade_to_top=rms/np.linalg.norm(mod['ring'][j]),display_scale=sc,top_error=float(np.max(abs(V[-1,[0,2]]-mod['ring'][j,[0,2]])))))
 def draw(p,u,c,lw):
  # orientation is a horizontal 45-degree projection, +Y is vertical
  for a,b,color,style,width in [(p,0,'#818b98','--',1.05),(p+u*sc,1,c,'-',lw)]:
   ax.plot((a[:,0]-a[:,2])/np.sqrt(2),a[:,1],linestyle=style,color=color,lw=width,zorder=2+b)
 coords=np.column_stack([h*0,h,h*0]);draw(np.vstack([[0,0,0],coords]),np.vstack([[0,0,0],V]),'#143f66',2)
 for i in range(3):draw(co[i*51:i*51+51],U[i*51:i*51+51],'#b54119',1.6)
 for q,p,u in zip(tower,coords,V):w.writerow([j+1,'ring',q['section'],*p,u[0],'',u[2],sc])
 for q,p,u in zip(nod,co,U):w.writerow([j+1,'RNA',q,*p,*u,sc])
 ax.set(xlim=(-104,104),ylim=(-3,279),yticks=[0,56,112,158,210,260],xticks=[-80,-40,0,40,80])
 ax.set_aspect('equal');ax.grid(axis='y',color='#e4e8eb',lw=.6);ax.spines[['right','top']].set_visible(False)
 ax.set_title('（%s）第%d阶   %.4f Hz'%(chr(97+j),j+1,f),fontsize=12)
 if j%2==0:ax.set_ylabel('高程 / m')
 if j>=2:ax.set_xlabel('水平投影位置 / m')
fp.close()
from matplotlib.lines import Line2D
fig.legend([Line2D([],[],color=c,ls=l,lw=2) for c,l in [('#818b98','--'),('#143f66','-'),('#b54119','-')]],['初始轴线','塔筒顶环中心连线','叶片质量点连线'],ncol=3,loc='upper center',frameon=False)
fig.subplots_adjust(top=.917,bottom=.072,hspace=.28,wspace=.22,left=.103,right=.978)
fig.savefig(out/'R57_observations.png',bbox_inches='tight',pad_inches=.09)
(out/'modal_evidence.json').write_text(json.dumps(results,indent=2),'utf8')
print(results)


