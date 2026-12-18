from abaqus import session
from abaqusConstants import *
import os,visualization
v=session.viewports[session.currentViewportName];v.setValues(width=205,height=155)
session.pngOptions.setValues(imageSize=(1890,1430));session.printOptions.setValues(vpDecorations=OFF,vpBackground=OFF)
v.viewportAnnotationOptions.setValues(title=OFF,state=OFF,compass=OFF,triad=ON,legendPosition=(2,94),legendDecimalPlaces=2,legendNumberFormat=SCIENTIFIC,legendBox=OFF)
for k in ['J03','J05']:
 o=session.openOdb(name=os.path.abspath(k+'/run.odb'),readOnly=True);v.setValues(displayedObject=o)
 for j in [1,2]:
  v.odbDisplay.setFrame(step=j,frame=len(o.steps[list(o.steps.keys())[j]].frames)-1);v.odbDisplay.display.setValues(plotState=(CONTOURS_ON_UNDEF,))
  for key in ['DAMAGET','DAMAGEC']:
   v.odbDisplay.setPrimaryVariable(variableLabel=key,outputPosition=INTEGRATION_POINT);v.odbDisplay.commonOptions.setValues(visibleEdges=FEATURE);v.odbDisplay.contourOptions.setValues(minAutoCompute=OFF,minValue=0,maxAutoCompute=OFF,maxValue=1 if key=='DAMAGET' else .15);v.view.setValues(session.views['Iso']);v.view.fitView();v.view.zoom(zoomFactor=.86);session.printToFile(fileName='plates/'+k+'_'+key+str(j),format=PNG,canvasObjects=(v,))
 o.close()
