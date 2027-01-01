# coding: utf-8
"""Abaqus Viewer read-only representation of reconstructed stress and changes.
A signed, derived scalar on the undeformed reference mesh. MPa. Not an increment of the invariant tensor.
"""
from abaqus import *
from abaqusConstants import *
import visualization,displayGroupOdbToolset as dg
import os,json,csv,math
from pathlib import Path as P
import numpy as np
work=P.cwd();assert work.drive.upper()=='D:'

dest=work/'solver_images'/'alterations';dest.mkdir(exist_ok=True)
vp=session.viewports[session.currentViewportName]
vp.setValues(width=240,height=140)
vp.makeCurrent()
session.graphicsOptions.setValues(backgroundStyle=SOLID,backgroundColor='#FFFFFF')
session.printOptions.setValues(rendition=COLOR,vpDecorations=OFF,vpBackground=OFF,reduceColors=False)
session.pngOptions.setValues(imageSize=(2400,1400))
vp.viewportAnnotationOptions.setValues(triad=ON,triadColor='#333333',legend=ON,legendDecimalPlaces=2,legendNumberFormat=FIXED,legendTextColor='#131B24',state=OFF,title=OFF,annotations=OFF,compass=OFF,legendBox=ON,legendBackgroundStyle=OTHER,legendBackgroundColor='#FFFFFF')

import hashlib
def main():
 path=work/'AW90'/'run.odb'
 assert not path.with_suffix('.lck').exists()
 stamp=path.stat()
 db=session.openOdb(name=str(path),readOnly=True)
 vp.setValues(displayedObject=db);o=vp.odbDisplay
 o.commonOptions.setValues(visibleEdges=NONE)
 sc=session.ScratchOdb(odb=db)
 st=sc.Step(name='Paired',description='Paired scalar stress difference, MPa',domain=TIME,timePeriod=30.)
 st.Frame(incrementNumber=0,frameValue=0.,description='Zero')
 it=list(db.steps.keys()).index('Gravity');seq=0
 for key in os.environ['WT_DIFF'].split():
  assert key in ['S90','B90','T90']
  rows=json.loads((dest/(key+'_comparison.json')).read_text());out=[]
  for row in rows:
   seq+=1;comp=row['component'];ni=row['nip'];stem=row['stem']
   assert row['design']==key
   inst=db.rootAssembly.instances[row['instance']]
   file=dest/(stem+'.csv')
   assert hashlib.sha256(file.read_bytes()).hexdigest()==row['csv_sha256']
   x=np.loadtxt(str(file),delimiter=',',skiprows=1)
   assert x.shape==(row['points'],5)
   np.testing.assert_allclose(x[:,3]-x[:,2],x[:,4],atol=1.e-8,rtol=0)
   assert np.array_equal(x[:,1].astype(int),np.arange(len(x))%ni+1)
   labels=tuple(int(q)for q in x[::ni,0])
   assert np.array_equal(np.repeat(labels,ni),x[:,0]) and len(labels)==len(set(labels))
   o.display.setValues(plotState=(UNDEFORMED,));o.setFrame(step=it,frame=1)
   o.displayGroup.replace(leaf=dg.LeafFromPartInstance(partInstanceName=(inst.name,)))
   frame=st.Frame(incrementNumber=seq,frameValue=float(seq),description=stem)
   var=frame.FieldOutput(name='Delta_MPa',description='Change in max principal stress'if comp=='Ct' else 'Change in von Mises stress',type=SCALAR)
   var.addData(position=INTEGRATION_POINT,instance=inst,labels=labels,data=tuple((float(z),)for z in x[:,4]))
   o.setFrame(frame=frame);val=frame.fieldOutputs['Delta_MPa']
   o.setPrimaryVariable(field=val,outputPosition=INTEGRATION_POINT)
   actual=np.array([(a.elementLabel,a.integrationPoint,float(a.data))for a in val.values])
   assert np.array_equal(actual[:,:2],x[:,:2])
   err=float(np.max(abs(actual[:,2]-x[:,4])));assert err<1.e-5
   limit={'S':4.2,'Ct':.42,'Fi':1.8,'Fo':4.2}[comp]
   peak=max(abs(row['delta_min']),abs(row['delta_max']))
   while limit<peak:limit*=1.5
   o.contourOptions.setValues(minAutoCompute=OFF,maxAutoCompute=OFF,minValue=-limit,maxValue=limit,numIntervals=12)
   o.display.setValues(plotState=(CONTOURS_ON_UNDEF,))
   o.displayGroup.replace(leaf=dg.LeafFromElementLabels(partInstanceName=inst.name,elementLabels=labels))
   y={'S':117.75,'Ct':110.60,'Fi':112.05,'Fo':112.05}[comp]
   q=row['original_position'];angle=math.atan2(q[2],q[0])
   if comp in ('Fi','Fo'):cam=(.15,y+12.,-3.);up=(0.,0.,-1.)
   else:cam=(10*math.cos(angle),y+(5. if comp=='Ct'else 2.),10*math.sin(angle));up=(0.,1.,0.)
   vp.view.setValues(projection=PARALLEL,cameraPosition=cam,cameraTarget=(0.,y,0.),cameraUpVector=up,viewOffsetX=0.,viewOffsetY=0.)
   vp.view.fitView();vp.view.zoom(zoomFactor=.90);vp.view.pan(xFraction=.12,yFraction=0.)
   session.printToFile(fileName=str(dest/stem),format=PNG,canvasObjects=(vp,))
   pic=dest/(stem+'.png')
   assert pic.stat().st_size>10000
   out.append(dict(image=pic.name,png_sha256=hashlib.sha256(pic.read_bytes()).hexdigest(),csv_sha256=row['csv_sha256'],
    instance=inst.name,region=comp,time_s=row['time_s'],points=len(x),limit=limit,readback_max_abs_MPa=err,
    interpretation='Abaqus Viewer on the undeformed reference mesh. Signed scalar from integration points using matching element and Gauss labels, native GU and equilibrium S. Altered minus original at the original peak time. Nodal contours are for display only.'))
   print(stem,len(x),err,limit,flush=True)
  (dest/(key+'_viewer.json')).write_text(json.dumps(out,indent=1)+'\n')
 o.display.setValues(plotState=(UNDEFORMED,));db.close()
 assert path.stat().st_size==stamp.st_size and path.stat().st_mtime_ns==stamp.st_mtime_ns
main()
