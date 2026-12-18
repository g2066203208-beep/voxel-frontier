from odbAccess import openOdb
from audit import *
import numpy as np,gzip
for k in sys.argv[1:]:
 p=files[k[0]].with_suffix('.odb') if k.endswith('100') else P(k)/'run.odb';db=openOdb(path=str(p.resolve()),readOnly=True);d=db.steps[list(db.steps.keys())[-1]];history=d.historyRegions;rp=history['Node ASSEMBLY.1'].historyOutputs;stop=min(d.timePeriod,110) if not k.startswith('K') else d.timePeriod
 def load(r,key):
  x=np.array(r[key].data);return x[x[:,0]<=stop+1e-4]
 time=load(rp,'U1')[:,0];a=np.column_stack([load(rp,j)[:,1] for j in ('U1','U3','A1','A3')]);g=np.zeros((len(time),2));assert abs(time[-1]-stop)<.0001 and np.max(np.diff(time))<.0051
 if k.startswith(('C','K')):
  s=p.with_suffix('.inp').read_text();parts=re.findall(r'(?im)^\*Amplitude, name=EQ\d+_[XZ],.*\n([^*]+)',s);assert len(parts)==2
  for j,b in enumerate(parts):
   z=np.fromstring(b.replace(',',' '),sep=' ').reshape(-1,2);assert np.max(abs(time-np.round(time/.005)*.005))<.00002;g[:,j]=np.interp(np.round(time/.005)*.005,z[:,0],z[:,1])
 shear=np.zeros_like(g);m=np.zeros_like(g);nr=0
 for name in history.keys():
  if not name.startswith(('Node CSEG_01-1.','Node PT_36X15P2-1.')):continue
  reg=history[name].historyOutputs
  if 'RF1' not in reg.keys():continue
  force=np.column_stack([load(reg,'RF%d'%j)[:,1] for j in (1,2,3)]);ins,n=name[5:].split('.');pos=db.rootAssembly.instances[ins].getNodeFromLabel(int(n)).coordinates;shear+=force[:,[0,2]];m+=np.cross(pos,force)[:,[0,2]];nr+=1
 assert nr>36;out=np.column_stack([time,a,g,a[:,2:]+g,shear,m]);assert np.isfinite(out).all();msg={}
 for label,i in [('rp_U_m',1),('rp_Arel_ms2',3),('rp_Aabs_ms2',7),('base_RF_N',9),('base_RM_Nm',11)]:
  v=np.linalg.norm(out[:,i:i+2],axis=1);j=int(v.argmax());msg[label]=[float(v[j]),float(time[j])]
 msg.update(nodes=nr,samples=len(time));print(k,msg,flush=True);P('data/'+k+'_history.json').write_text(json.dumps(msg,indent=2));np.savetxt('data/'+k+'.csv.gz',out,delimiter=',',header='time,U1,U3,A1,A3,agX,agZ,absA1,absA3,RF1,RF3,M1,M3',comments='',fmt='%.10g');db.close()
