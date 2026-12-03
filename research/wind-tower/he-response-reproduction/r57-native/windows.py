from pathlib import Path
import numpy as np,pandas as pd
from PIL import Image
from scipy.signal import cont2discrete,ss2tf,lfilter
root=Path('work/he_modal')
# Calibration uses the printed axes of Figure 5-7c and 5-7e. Use the same 200--300 s window in all cases.
he={}
for image,station,x100,x200,y0,px,du in [(2,'San Onofre',92,166,167,35,.2),(4,'Whittier Narrows Dam',103,176,179,51,.05)]:
 r,g,b=np.asarray(Image.open(root/f'eq{image}.png').convert('RGB'),dtype=int).transpose(2,0,1)
 for branch,mask in [('multibody',(b-r>65)&(g-r>28)),('hybrid',(r>210)&(r-g>62)&(g-b>45))]:
  y,x=np.where(mask[:,x200:x200+(x200-x100)+1]);disp=(y0-y)*du/px
  he[station,branch]=[disp.min(),disp.max(),np.ptp(disp),du/px]
print(he)
s=pd.read_csv(root/'modal_sections.csv').query("section=='SSEG_04-1'").sort_values('mode');obs_list=[s.ux.to_numpy(),np.load('outputs/整塔简化研究_V2/simple_modes.npz')['top'][:,0]]
freq=s.freq.to_numpy();gamma=np.loadtxt('outputs/整塔简化研究_V2/participation.txt')[:,0];dt=.02;xi=.01438470;rows=[]
for n,station in [(157,'San Onofre'),(158,'San Onofre'),(202,'Whittier Narrows Dam'),(203,'Whittier Narrows Dam')]:
 lines=Path(f'work/he_stiff/rec{n}').read_text().splitlines();cnt=int(lines[15].split()[0]);v=np.fromstring(' '.join(lines[45:45+(cnt+9)//10]),sep=' ');v*=3.1/max(abs(v))
 for factor in [1.,634.283470008451/(1000/1.1448017564058925)]:
  coeff=[]
  for w,gg in zip(2*np.pi*freq*np.sqrt(factor),gamma):
   a,b,c,d,_=cont2discrete((np.array([[0.,1.],[-w*w,-2*xi*w]]),np.array([[0.],[-gg]]),np.array([[1.,0.]]),np.zeros((1,1))),dt,method='foh')
   num,den=ss2tf(a,b,c,d);coeff.append((num[0],den))
  for j in range(0,len(v)-950,25):
   ground=v[j:j+951];peak=max(abs(ground));inp=np.r_[ground,np.zeros(4050)]
   modal=np.array([lfilter(num,den,inp) for num,den in coeff])
   for label,obs in zip(['tower','RNA'],obs_list):
    u=obs@modal
    for convention,scale in [('full',1.),('segment',3.1/peak)]:
     rows.append([n,station,label,factor,j*dt,convention,peak*scale,u.min()*scale,u.max()*scale,np.ptp(u)*scale,he[station,'hybrid'][2]])
a=pd.DataFrame(rows,columns='id station output stiffness start scaling PGA Umin Umax swing He_swing'.split());a.to_csv(root/'window_test.csv',index=False)
pd.DataFrame([dict(station=k[0],branch=k[1],Umin=v[0],Umax=v[1],swing=v[2],m_per_pixel=v[3]) for k,v in he.items()]).to_csv(root/'figure5-7.csv',index=False)
print(a.query("output=='RNA' and scaling=='full' and PGA>3.0999").groupby(['station','stiffness']).swing.agg(['min','max','count']))

