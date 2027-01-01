"""Read only saved, converged increments. The last row is never substituted for step completion."""
import sys,os,csv,json,re
from pathlib import Path as P
from odbAccess import openOdb
import numpy as np
tag=sys.argv[1];maxinc=int(sys.argv[2]);where=P(tag)
dest=P('distortion');dest.mkdir(exist_ok=True)
db=openOdb(path=str((where/'run.odb').resolve()),readOnly=True)
out=[];tn=[];n=0
try:
 st=db.steps['PT_BALANCE']
 fl=db.rootAssembly.instances['FLANGE_SOLID-1'];pt=db.rootAssembly.instances['PT_36X15P2-1']
 xyz=np.array([v.coordinates for v in fl.nodes],float)
 el=np.asarray([v.connectivity for v in fl.elements],dtype=int)-1
 group=np.array([list(map(int,r['nodes'].split())) for r in csv.DictReader(open('transfer.csv'))if r['case']=='RB606'and r['dof']=='2'])-1
 assert group.shape==(36,6)
 idx=group[:,5];assert abs(np.min(np.hypot(xyz[idx,0],xyz[idx,2]))-1.825)<1e-5
 touch=np.isin(el,idx).any(1)
 for f in st.frames:
  i=f.incrementNumber
  if not i or i>maxinc:continue
  n=i
  if i not in (1,14,15,16,17,18,19,20,30,50,100,150,200,maxinc):continue
  def read(label,part=fl):
   name,=[k for k in f.fieldOutputs.keys() if k.split()[0]==label]
   b,=[v for v in f.fieldOutputs[name].bulkDataBlocks if v.instance and v.instance.name==part.name]
   return np.array(b.data,dtype=float),b
  uu,b=read('U');assert np.array_equal(np.array(b.nodeLabels),np.arange(len(xyz))+1)
  p,c=read('PEEQ');p=p[:,0]
  assert np.array_equal(np.array(c.elementLabels),np.repeat(np.arange(len(el))+1,8))
  j=int(np.argmax(p))
  cnt=read('COPEN')[0].ravel();rf=read('RF',pt)[0][:,1].sum()
  nf=read('CNORMF')[0][:,1].sum();sf=read('CSHEARF')[0][:,1].sum()
  tp=uu[group,1]*1e3
  diff=tp[:,5]-0.5*(tp[:,2]+tp[:,3])
  rec=dict(case=tag,accepted=i,step_time=f.frameValue,peak_PEEQ=p[j],element=j//8+1,ip=j%8+1,outer_midpoint_adjacent=int(touch[j//8]),outer_midpoint_PEEQ=p[np.repeat(touch,8)].max(),other_max_PEEQ=p[np.repeat(~touch,8)].max(),mid_dy_min_mm=tp[:,5].min(),midpoint_below_two_neighbours_mm=-diff.mean(),midpoint_delta_max_abs_mm=abs(diff).max(),copen_max_mm=1e3*np.max(cnt),tendon_base_MN=-rf/1e6,net_MN=(nf+sf)/1e6,vertical_residual_N=rf+nf+sf)
  # Signed projection between the two displaced upper aperture midpoints. No hole self-contact here.
  ref=xyz[idx]-xyz[group[:,4]];edge=np.linalg.norm(ref,axis=1)
  proj=((ref+uu[idx]-uu[group[:,4]])*ref).sum(1)/edge*1e3
  radial=(np.linalg.norm((xyz+uu)[idx][:,[0,2]],axis=1)-np.linalg.norm((xyz+uu)[group[:,4]][:,[0,2]],axis=1))*1000
  rec.update(initial_projected_width_mm=edge.mean()*1e3,mean_signed_width_mm=proj.mean(),min_signed_width_mm=proj.min(),inverted_planview=int((proj<0).sum()),mean_radial_width_mm=radial.mean())
  out.append(rec)
  if i in (14,30,200,maxinc):print(tag,i,round(proj.mean(),5),'step',round(f.frameValue,8),'peak',round(p[j],6),'midpoint',touch[j//8],'mean local depression / mm',round(-diff.mean(),5),'gap / mm',round(rec['copen_max_mm'],4),flush=True)
 assert out and n==maxinc
finally:db.close()
file=dest/(tag+'_accepted_'+str(maxinc)+'.csv')
with file.open('w',newline='')as x:
 w=csv.DictWriter(x,list(out[0]),lineterminator='\n');w.writeheader();w.writerows(out)
