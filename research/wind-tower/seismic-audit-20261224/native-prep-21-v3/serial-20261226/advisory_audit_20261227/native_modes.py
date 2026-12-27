# -*- coding: utf-8 -*-
"""Abaqus/Viewer 2025. Four actual A100 mode shapes. No synthetic contours."""
from abaqus import session
from abaqusConstants import *
import visualization
import os,json
os.chdir(os.path.dirname(os.path.abspath('native_modes.py')))
p=os.path.abspath('../operating_20261226/run.odb')
db=session.openOdb(name=p,readOnly=True)
v=session.viewports[session.currentViewportName]
v.setValues(displayedObject=db,width=142,height=183)
v.makeCurrent()
session.graphicsOptions.setValues(backgroundStyle=SOLID,backgroundColor='#FFFFFF')
session.printOptions.setValues(rendition=COLOR,vpDecorations=OFF,vpBackground=OFF,reduceColors=False)
session.pngOptions.setValues(imageSize=(1350,1800))
v.viewportAnnotationOptions.setValues(triad=ON,triadColor='#333333',legend=ON,legendDecimalPlaces=2,legendNumberFormat=SCIENTIFIC,legendTextColor='#131B24',state=OFF,title=OFF,annotations=OFF,compass=OFF,legendBox=OFF)
v.odbDisplay.commonOptions.setValues(visibleEdges=NONE,deformationScaling=UNIFORM,uniformScaleFactor=1.0)
v.odbDisplay.display.setValues(plotState=(UNDEFORMED,CONTOURS_ON_DEF))
v.odbDisplay.superimposeOptions.setValues(visibleEdges=FEATURE,edgeColorFillShade='#8A8F99',renderStyle=WIREFRAME)
result=[]
for i,scale in enumerate([8000.,8000.,1350.,1100.],start=1):
 v.odbDisplay.setFrame(step=2,frame=i)
 f=db.steps['MODAL_30'].frames[i]
 assert f.mode==i
 v.odbDisplay.setDeformedVariable(variableLabel='U')
 v.odbDisplay.setPrimaryVariable(variableLabel='U',outputPosition=NODAL,refinement=(INVARIANT,'Magnitude'))
 v.odbDisplay.commonOptions.setValues(uniformScaleFactor=scale)
 v.view.setValues(projection=PARALLEL,cameraPosition=(410,130,605),cameraTarget=(0,130,0),cameraUpVector=(0,1,0))
 v.view.fitView()
 key='A100_mode_%02d'%i
 session.printToFile(fileName=key,format=PNG,canvasObjects=(v,))
 result.append(dict(mode=i,Hz=float(f.frequency),scale=scale,step='MODAL_30',frame=i,variable='U Magnitude',file=key+'.png'))
 print('PRINT_OK',key)
db.close()
with open('mode_figures.json','w') as f:json.dump(result,f,indent=2)
