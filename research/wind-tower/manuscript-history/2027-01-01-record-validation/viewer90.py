# coding: utf-8
"""Run using abaqus viewer noGUI=native_maps.py from the validation folder.
Use Abaqus native contour rendering. Pressure and contact opening are not represented here.
"""
from abaqus import *
from abaqusConstants import *
import visualization,displayGroupOdbToolset as dg
import os,json,csv,math
from pathlib import Path as P
import numpy as np
work=P.cwd();assert work.drive.upper()=='D:'

dest=work/'solver_images';dest.mkdir(exist_ok=True)
vp=session.viewports[session.currentViewportName]
vp.setValues(width=240,height=140)
vp.makeCurrent()
session.graphicsOptions.setValues(backgroundStyle=SOLID,backgroundColor='#FFFFFF')
session.printOptions.setValues(rendition=COLOR,vpDecorations=OFF,vpBackground=OFF,reduceColors=False)
session.pngOptions.setValues(imageSize=(2400,1400))
vp.viewportAnnotationOptions.setValues(triad=ON,triadColor='#333333',legend=ON,legendDecimalPlaces=1,legendNumberFormat=FIXED,legendTextColor='#131B24',state=OFF,title=OFF,annotations=OFF,compass=OFF,legendBox=ON,legendBackgroundStyle=OTHER,legendBackgroundColor='#FFFFFF')
def batch(code,step):
 out=dest/(code+'_'+step+'.json')
 todo=json.loads((work/('maps_'+code+'_'+step+'.json')).read_text())
 if out.is_file():
  prev=json.loads(out.read_text())
  assert len(prev)==len(todo)and all((dest/x['image']).is_file()for x in prev)
  return
 path=work/code/'run.odb'
 assert code=='A90'or not path.with_suffix('.lck').exists()
 if code=='A90':assert path.stat().st_size==775946240
 stamp=path.stat();db=session.openOdb(name=str(path),readOnly=True)
 vp.setValues(displayedObject=db)
 vp.odbDisplay.commonOptions.setValues(visibleEdges=NONE)
 vp.odbDisplay.display.setValues(plotState=(UNDEFORMED,))
 grav=db.steps['Gravity'].frames[-1].fieldOutputs['S']
 scratch=session.ScratchOdb(odb=db)
 st=scratch.Step(name='JointTotal',description='Total stress in MPa in original ODB geometry',domain=TIME,timePeriod=100.)
 st.Frame(incrementNumber=0,frameValue=0.,description='Zero')
 summary=[];j=0
 flange=db.rootAssembly.instances['FLANGE_SOLID-1']
 grid=np.array([v.coordinates for v in flange.nodes],float)
 conn=np.array([v.connectivity for v in flange.elements],int)
 cent=grid[conn-1].mean(1)
 mask=np.hypot(cent[:,0],cent[:,2])<2.35
 source=db.steps[step];it=list(db.steps.keys()).index(step)
 modes=db.steps['MODAL_90']
 gu=source.historyRegions['Assembly ASSEMBLY'].historyOutputs
 for row in todo:
   name=row['instance'];inst=db.rootAssembly.instances[name]
   label='MPa';tick=row['tick'];el,ip=row['element'],row['ip'];value=row['value_MPa']
   region=row['quantity'];title='Max. Principal' if region=='Ct'else 'Mises'
   inv=MAX_PRINCIPAL if region=='Ct' else MISES
   y={'S':117.75,'Ct':110.60,'Fi':112.05,'Fo':112.05}[region]
   lo,hi=row['min_MPa'],row['max_MPa']
   vp.odbDisplay.display.setValues(plotState=(UNDEFORMED,))
   vp.odbDisplay.setFrame(step=it,frame=1)
   vp.odbDisplay.displayGroup.replace(leaf=dg.LeafFromPartInstance(partInstanceName=(name,)))
   G=grav.getSubset(region=inst)
   if row['field']=='saved':
    fr=source.frames[row['frame']]
    assert fr.incrementNumber==tick and abs(fr.frameValue-row['time_s'])<.0001
    dynamic=fr.fieldOutputs['S'].getSubset(region=inst)
    method='Gravity + directly saved signed S increment from native ODB field frame'
   else:
    dynamic=None
    for r in range(1,91):
     pt,fac=gu['GU'+str(r)].data[tick]
     assert abs(pt-row['time_s'])<.0001
     one=modes.frames[r].fieldOutputs['S'].getSubset(region=inst)*float(fac)
     dynamic=one if dynamic is None else dynamic+one
    method='Gravity + sum of 90 native stress modes times native GU at indicated output tick (Viewer scratch field)'
   total=(G+dynamic)*1.e-6
   j+=1;sc=st.Frame(incrementNumber=j,frameValue=float(j),description=row['plot'])
   sc.FieldOutput(name=label,description='Total stress in MPa',field=total)
   vp.odbDisplay.setFrame(frame=sc);u=sc.fieldOutputs[label]
   vals=u.getScalarField(invariant=inv).getSubset(region=inst.getElementFromLabel(label=el))
   pt,=[v.data for v in vals.values if v.elementLabel==el and v.integrationPoint==ip]
   assert abs(float(pt)-value)<.001,(name,pt,value)
   vp.odbDisplay.setPrimaryVariable(field=u,outputPosition=INTEGRATION_POINT,refinement=(INVARIANT,title))
   vp.odbDisplay.contourOptions.setValues(maxAutoCompute=OFF,minAutoCompute=OFF,maxValue=hi,minValue=lo,numIntervals=12)
   vp.odbDisplay.display.setValues(plotState=(CONTOURS_ON_UNDEF,))
   if region in ('Fi','Fo'):
    labels=tuple(int(q+1)for q in np.flatnonzero(mask if region=='Fi' else ~mask))
    assert el in labels
    vp.odbDisplay.displayGroup.replace(leaf=dg.LeafFromElementLabels(partInstanceName=name,elementLabels=labels))
    cam=(.15,y+12.,-3.);up=(0.,0.,-1.)
   else:
    lx=np.array([inst.getNodeFromLabel(label=v).coordinates for v in inst.getElementFromLabel(label=el).connectivity]).mean(0)
    angle=math.atan2(lx[2],lx[0])
    cam=(10*math.cos(angle),y+(5. if region=='Ct' else 2.),10*math.sin(angle));up=(0.,1.,0.)
   vp.view.setValues(projection=PARALLEL,cameraPosition=cam,cameraTarget=(0.,y,0.),cameraUpVector=up,viewOffsetX=0.,viewOffsetY=0.)
   vp.view.fitView();vp.view.zoom(zoomFactor=.90);vp.view.pan(xFraction=.12,yFraction=0.)
   stem=row['plot']
   session.printToFile(fileName=str(dest/stem),format=PNG,canvasObjects=(vp,))
   assert (dest/(stem+'.png')).is_file()
   summary.append(dict(**row,image=stem+'.png',checked_MPa=float(pt),variable=title,source='Abaqus Viewer 2025: '+method+'. Undeformed shape.'))
   print(stem,pt,value,flush=True)
 vp.odbDisplay.display.setValues(plotState=(UNDEFORMED,))
 db.close()
 assert stamp.st_size==path.stat().st_size and stamp.st_mtime_ns==path.stat().st_mtime_ns
 out.write_text(json.dumps(summary,indent=2)+'\n')
for label in os.environ['WT_MAP'].split():
 batch(*label.split('_'))
print('verified_native_output',flush=True)
