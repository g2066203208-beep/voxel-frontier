# coding: utf-8
"""Abaqus Viewer read-only representation of reconstructed stress and changes.
Use Abaqus native contour rendering. Pressure and contact opening are not represented here.
"""
from abaqus import *
from abaqusConstants import *
import visualization,displayGroupOdbToolset as dg
import os,json,csv,math
from pathlib import Path as P
import numpy as np
work=P.cwd();assert work.drive.upper()=='D:'

dest=work/'solver_images'/'ring';dest.mkdir(exist_ok=True)
vp=session.viewports[session.currentViewportName]
vp.setValues(width=240,height=140)
vp.makeCurrent()
session.graphicsOptions.setValues(backgroundStyle=SOLID,backgroundColor='#FFFFFF')
session.printOptions.setValues(rendition=COLOR,vpDecorations=OFF,vpBackground=OFF,reduceColors=False)
session.pngOptions.setValues(imageSize=(2400,1400))
vp.viewportAnnotationOptions.setValues(triad=ON,triadColor='#333333',legend=ON,legendDecimalPlaces=1,legendNumberFormat=FIXED,legendTextColor='#131B24',state=OFF,title=OFF,annotations=OFF,compass=OFF,legendBox=ON,legendBackgroundStyle=OTHER,legendBackgroundColor='#FFFFFF')

def view(c):
 todo=json.loads((work/('maps_'+c+'_pairs.json')).read_text())
 path=work/c/'run.odb'
 assert c=='A90'or not path.with_suffix('.lck').exists()
 stamp=path.stat();db=session.openOdb(name=str(path),readOnly=True)
 vp.setValues(displayedObject=db);o=vp.odbDisplay
 o.commonOptions.setValues(visibleEdges=NONE)
 o.display.setValues(plotState=(UNDEFORMED,))
 inst=db.rootAssembly.instances['FLANGE_SOLID-1']
 grav=db.steps['Gravity'].frames[-1].fieldOutputs['S'].getSubset(region=inst)
 modes=db.steps['MODAL_90']
 scratch=session.ScratchOdb(odb=db)
 st=scratch.Step(name='Recovered',description='Signed modal stress recovery, MPa',domain=TIME,timePeriod=100.)
 st.Frame(incrementNumber=0,frameValue=0.,description='Zero')
 xy=np.array([v.coordinates for v in inst.nodes]);cn=np.array([v.connectivity for v in inst.elements])
 m=xy[cn-1].mean(1)
 labels=tuple(int(q+1)for q in np.flatnonzero(np.hypot(m[:,0],m[:,2])>=2.35));assert len(labels)==2592
 results=[]
 for i,row in enumerate(todo):
  rc=row['step'][2:]
  o.display.setValues(plotState=(UNDEFORMED,));o.setFrame(step=list(db.steps.keys()).index('Gravity'),frame=1)
  o.displayGroup.replace(leaf=dg.LeafFromPartInstance(partInstanceName=(inst.name,)))
  incr=None
  for j,v in enumerate(row['coordinates']):
   add=modes.frames[j+1].fieldOutputs['S'].getSubset(region=inst)*float(v)
   incr=add if incr is None else incr+add
  total=(grav+incr)*1.e-6
  sc=st.Frame(incrementNumber=i+1,frameValue=i+1.,description=row['plot'])
  sc.FieldOutput(name='MPa',description='Recovered total stress in MPa',field=total)
  if 'increment_field'in row:
   delta=np.load(str(work/row['increment_field']),allow_pickle=False)
   change=sc.FieldOutput(name='Delta_MPa',description='Mises difference modified minus original, MPa',type=SCALAR)
   change.addData(position=INTEGRATION_POINT,instance=inst,labels=tuple(range(1,len(cn)+1)),data=tuple((float(z),)for z in delta))
  o.setFrame(frame=sc);val=sc.fieldOutputs['MPa']
  for metric in (['MPa','Delta_MPa']if 'increment_field'in row else ['MPa']):
   limit=(420. if rc=='8D07' else 240.) if metric=='MPa'else 2.4
   bottom=0. if metric=='MPa'else -limit
   if metric=='MPa':
    fld=val.getScalarField(invariant=MISES)
    o.setPrimaryVariable(field=val,outputPosition=INTEGRATION_POINT,refinement=(INVARIANT,'Mises'))
   else:
    fld=sc.fieldOutputs[metric]
    o.setPrimaryVariable(field=fld,outputPosition=INTEGRATION_POINT)
   checks=[]
   for q in row['ip_checks']:
    el,k=q['element'],q['ip']
    subset=fld.getSubset(region=inst.getElementFromLabel(label=el))
    z,=[float(v.data) for v in subset.values if v.elementLabel==el and v.integrationPoint==k]
    target=q['value_MPa']if metric=='MPa'else float(delta[(el-1)*8+k-1])
    assert abs(z-target)<.001,(z,target)
    checks.append(dict(element=el,ip=k,azimuth_deg=q['azimuth'],expected_MPa=target,viewer_MPa=z))
   o.contourOptions.setValues(maxAutoCompute=OFF,minAutoCompute=OFF,maxValue=limit,minValue=bottom,numIntervals=12)
   o.display.setValues(plotState=(CONTOURS_ON_UNDEF,))
   o.displayGroup.replace(leaf=dg.LeafFromElementLabels(partInstanceName=inst.name,elementLabels=labels))
   vp.view.setValues(projection=PARALLEL,cameraPosition=(0.,124.,0.),cameraTarget=(0.,112.05,0.),cameraUpVector=(0.,0.,-1.),viewOffsetX=0.,viewOffsetY=0.)
   vp.view.fitView();vp.view.zoom(zoomFactor=.98);vp.view.pan(xFraction=.105,yFraction=0.)
   name=row['plot'] if metric=='MPa'else rc+'_change_outer'
   session.printToFile(fileName=str(dest/name),format=PNG,canvasObjects=(vp,))
   assert (dest/(name+'.png')).is_file()
   results.append(dict(image=name+'.png',model=c,record=rc,field=metric,flange_midplane_m=112.05,frame_time_s=row['time_s'],lower=bottom,upper=limit,readback=checks,
    description='Abaqus Viewer. Top view. Undeformed. Native modes times reconstructed coordinates plus gravity. Difference is subtracting Mises at matching integration points. Nodal contour values are visual only.'))
  print(row['plot'],len(results),flush=True)
 o.display.setValues(plotState=(UNDEFORMED,))
 db.close()
 assert path.stat().st_size==stamp.st_size and path.stat().st_mtime_ns==stamp.st_mtime_ns
 (dest/(c+'_rivals.json')).write_text(json.dumps(results,indent=2)+'\n')
for c in ('A90','B90'):
 view(c)
