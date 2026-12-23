from abaqus import session
from abaqusConstants import *
import os,sys,json,visualization,math
from pathlib import Path
import numpy as np
path=os.environ["TOWER_K05"]
v=session.viewports[session.currentViewportName]
v.setValues(width=175,height=224)
session.pngOptions.setValues(imageSize=(1170,1500))
session.printOptions.setValues(vpDecorations=OFF,vpBackground=OFF)
v.viewportAnnotationOptions.setValues(title=OFF,state=OFF,compass=OFF,triad=ON,legendPosition=(1,97),legendDecimalPlaces=2,legendNumberFormat=SCIENTIFIC,legendBox=OFF)
o=session.openOdb(name=path,readOnly=True);v.setValues(displayedObject=o)
s=o.steps['MODAL_30']
m=[]
for i in range(1,5):
 f=s.frames[i]
 U=f.fieldOutputs['U']; mx=0.; parts={}
 for block in U.bulkDataBlocks:
  t=np.asarray(block.data); q=float(np.max(np.sqrt((t**2).sum(axis=1))))
  p=block.instance.name if block.instance else "Assembly"
  parts[p]=max(q,parts.get(p,0))
  mx=max(mx,q)
 info={'mode':i,'frame':f.description,'frequency_Hz':f.frequency,'max_raw_U':mx,'scale':23./mx,'parts':parts}
 m.append(info);print(i,f.description,mx,sorted(parts.items(),key=lambda x:-x[1])[:6])
 v.odbDisplay.setFrame(step=list(o.steps.keys()).index('MODAL_30'),frame=i)
 v.odbDisplay.display.setValues(plotState=(CONTOURS_ON_DEF,UNDEFORMED))
 v.odbDisplay.setPrimaryVariable(variableLabel='U',outputPosition=NODAL,refinement=(INVARIANT,'Magnitude'))
 v.odbDisplay.commonOptions.setValues(visibleEdges=NONE,deformationScaling=UNIFORM,uniformScaleFactor=23./mx)
 v.odbDisplay.superimposeOptions.setValues(visibleEdges=FEATURE,renderStyle=WIREFRAME)
 v.odbDisplay.contourOptions.setValues(minAutoCompute=OFF,minValue=0,maxAutoCompute=ON,numIntervals=8)
 v.view.setValues(session.views['Front']);v.view.setProjection(projection=PARALLEL)
 v.view.setValues(cameraPosition=(375,125,365),cameraTarget=(0,125,0),cameraUpVector=(0,1,0))
 v.view.fitView();v.view.zoom(zoomFactor=.90)
 session.printToFile(fileName='R4_mode'+str(i),format=PNG,canvasObjects=(v,))
open('modes.json','w').write(json.dumps(m,indent=2))
o.close()

