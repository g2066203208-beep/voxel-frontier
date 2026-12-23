import sys,os,csv,json,hashlib,zipfile
from pathlib import Path
sys.path.insert(0,'D:/WT52/Pair20261220/runtime/packages')
import numpy as np
os.environ['MPLCONFIGDIR']=os.path.abspath('scratch')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
o=Path('audit_v2');v=Path('audit_v1')
def check(ok,msg):
 if not ok:raise ValueError(msg)
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return np.loadtxt(p,delimiter=',',skiprows=1)
def write(n,h,a):
 with (o/n).open('w',newline='') as f:
  w=csv.writer(f);w.writerow(h.split(','));w.writerows(a)
def plot(name,items):
 fig,axs=plt.subplots(1,len(items),figsize=(4.2*len(items),4.2),layout='constrained')
 for ax,(x,y,xl,yl) in zip(axs,items):
  ax.plot(x,y,'.-',lw=1,color='#116984',ms=4);ax.grid(alpha=.2);ax.set_xlabel(xl);ax.set_ylabel(yl)
  ax.spines[['top','right']].set_visible(False)
 fig.savefig(o/(name+'.png'),dpi=220);plt.close(fig)
m=json.loads((v/'verified.json').read_bytes())
check(m['sha256']==(Path('odb.sha256').read_text().strip().lower()),'ODB')
modes=json.loads((o/'modes.json').read_bytes())
write('frequency.csv','mode,Hz,period_s',modes)
check(np.allclose(np.array(modes)[:,1],json.loads(Path('extracted/summary.json').read_bytes())['initial']['modal_frequencies_Hz'][:4]),'modes')
for i in range(1,5):
 for angle in ['Front','Right']:
  with Image.open(o/('mode%d_%s.png'%(i,angle))) as im:im.load();check(im.width>900 and im.convert('L').getextrema()[0]<150,'image')
j=read('extracted/joint_frames.csv')
rs=list(csv.reader(open(o/'ring_nodes.csv')))[1:];rings=[]
for row in list(csv.reader(open(v/'rings.csv')))[1:]:
 y=[float(x[4]) for x in rs if x[0]==row[0]]
 check(len(y)==int(row[1]) and np.ptp(y)<.001,'height')
 rings.append([row[0],np.mean(y)]+list(map(float,row[1:])))
write('height.csv','ring,Y_m,n,U_m,tU_s,A_mps2,tA_s',rings)
y,n,u,tu,a,ta=np.array([r[1:] for r in rings]).T
check(len(y)==36 and min(np.diff(y))>0,'36 levels')
plot('height',[(u,y,'Relative displacement (m)','Elevation (m)'),(a,y,'Absolute acceleration (m/s²)','Elevation (m)')])
def mesh(k):
 f=np.load(o/(k+'.npz'));nodes=f['nodes'];el=f['elements']
 check(np.array_equal(nodes[:,0],np.arange(1,len(nodes)+1)),'node labels')
 return {int(i):p for i,*p in nodes},{int(i):np.array([nodes[l-1,1:] for l in ls]) for i,*ls in el}
def coords(k,ids):
 nodes,el=mesh(k)
 # Abaqus brick convention
 b=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])
 ip=b[[0,1,3,2,4,5,7,6]]/np.sqrt(3) if ids[:,1].max()==8 else np.zeros((1,3))
 wt=np.prod(1+ip[:,None,:]*b[None,:,:],axis=2)/8
 return np.array([wt[int(q)-1]@el[int(e)] for e,q in ids])
def vm(s):
 a,b,c,d,e,f=s.T
 return np.sqrt(.5*((a-b)**2+(a-c)**2+(b-c)**2)+3*(d*d+e*e+f*f))
def princ(s):return np.linalg.eigvalsh(s[:,[0,3,4,3,1,5,4,5,2]].reshape(-1,3,3))
z=np.load('extracted/section_fields.npz')
t=read(v/'tendons.csv');sig=t[:,1:];mean=sig.mean(1);cv=sig.std(1)/abs(mean)
check(np.allclose(t[:,0],j[:,0]) and np.allclose(sig.sum(1)*.00112,j[:,-1]),'PT')
_,el=mesh('PT_36X15P2-1')
labels=[int(x.split('_E')[1].split('_')[0]) for x in (v/'tendons.csv').read_text().splitlines()[0].split(',')[1:]]
pt=[]
for lab,x in zip(labels,sig.T):
 pt.append([lab,*el[lab].ravel(),x.min(),t[x.argmin(),0],x.max(),t[x.argmax(),0],np.ptp(x),x.max()*.00112])
write('PT36.csv','element,X1,Y1,Z1,X2,Y2,Z2,Smin_MPa,tmin_s,Smax_MPa,tmax_s,range_MPa,Nmax_MN',pt)
write('PT_uniformity.csv','t_s,min_MPa,mean_MPa,max_MPa,CV_pct,spread_MPa',np.c_[t[:,0],sig.min(1),mean,sig.max(1),100*cv,np.ptp(sig,axis=1)])
plot('PT',[(labels,sig.max(0),'Tendon element','Peak S11 (MPa)'),(t[:,0],100*cv,'Time (s)','Population CV (%)')])
head='element,ip,X_m,Y_m,Z_m,r_m,theta_deg'
def pos(ids,xyz):return np.c_[ids,xyz,np.hypot(xyz[:,0],xyz[:,2]),np.degrees(np.arctan2(xyz[:,2],xyz[:,0]))%360]
meta=np.load(v/'mesh_and_gravity.npz');ids=meta['ids']
xyz=coords('FLANGE_SOLID-1',ids);p=pos(ids,xyz);env=read(v/'flange_envelope.csv')
check(np.array_equal(env[:,:2],ids),'order')
write('flange_all.csv',head+',max_MPa,t_s,PEEQ0',np.c_[p,env[:,2:]])
ix=m['events']['flange'];s=np.load(v/('stress_%04d.npz'%ix))['total_MPa'];stress=vm(s);i=stress.argmax()
check(abs(stress[i]-j[ix,1])<1e-4 and np.all(ids[i]==j[ix,2:4]) and abs(p[i,5]-j[ix,4])<1e-4,'location')
r,th=p[:,5:7].T;h=xyz[:,1];da=abs((th-th[i]+180)%360-180)
# Nearest samples to target rays on a structured annulus; use actual coordinates
paths=[]
for name,axis,dist,targets in [('radial',r,da*r*np.pi/180+abs(h-h[i]),np.linspace(r.min(),r.max(),60)),('circumference',th,abs(r-r[i])+abs(h-h[i]),np.arange(0,360,.5)),('thickness',h,abs(r-r[i])+da*r*np.pi/180,np.unique(h.round(6)))]:
 rows=set()
 for val in targets:
  diff=(abs((axis-val+180)%360-180)*r[i]*np.pi/180 if name=='circumference' else abs(axis-val))
  rows.add(int(np.argmin(diff+dist)))
 rows.add(int(i));idx=np.array(sorted(rows,key=lambda k:axis[k]))
 write(name+'.csv',head+',VM_MPa,S11,S22,S33,S12,S13,S23,t_s',np.c_[p[idx],stress[idx],s[idx],j[ix,0]*np.ones(len(idx))])
 paths.append((axis[idx],stress[idx],{'radial':'Radius (m)','circumference':'Angle (deg)','thickness':'Elevation (m)'}[name],'Mises (MPa)'))
plot('paths',paths)
report={'mode_Hz':[row[1] for row in modes],'peak_flange':p[i].tolist(),'max_CV_pct':100*max(cv),'t_CV_s':t[cv.argmax(),0],'path_point_counts':[len(x[0]) for x in paths],'peak_flange_MPa':stress[i],'field_time_s':j[ix,0]}
for k,part in [('C','CSEG_31-1'),('S','SSEG_01-1')]:
 id2=z[k+'_ids'];pp=pos(id2,coords(part,id2));ds=z[k];g=z['g_'+k]
 val=np.array([princ(g+d)[:,2] if k=='C' else vm(g+d) for d in ds])
 check(np.allclose(val.max(1),j[:,8 if k=='C' else 10],rtol=1e-5,atol=1e-4),part)
 peak,ip=np.unravel_index(val.argmax(),val.shape)
 report[part]=[float(val.max()),float(j[peak,0]),*pp[ip].tolist()]
 write(k+'_envelope.csv',head+',max_MPa,t_s',np.c_[pp,val.max(0),j[val.argmax(0),0]])
 for f in sorted(set(m['events'].values())):
  write(k+'_field_%04d.csv'%f,head+',S11,S22,S33,S12,S13,S23,metric_MPa,t_s',np.c_[pp,g+ds[f],val[f],np.full(len(pp),j[f,0])])
print(report)
(o/'report.json').write_text(json.dumps(report,indent=2))


