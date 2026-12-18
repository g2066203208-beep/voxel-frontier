from abaqus import session
from abaqusConstants import *
import os,sys,json,visualization,displayGroupOdbToolset as dgo
from pathlib import Path
sys.path.insert(0,os.getcwd());from audit import files
v=session.viewports[session.currentViewportName];v.setValues(width=205,height=155)
session.pngOptions.setValues(imageSize=(1890,1430));session.printOptions.setValues(vpDecorations=OFF,vpBackground=OFF)
v.viewportAnnotationOptions.setValues(title=OFF,state=OFF,compass=OFF,triad=ON,legendPosition=(2,94),legendDecimalPlaces=2,legendNumberFormat=SCIENTIFIC,legendBox=OFF)
Path('plates').mkdir(exist_ok=True)
for k in ['C','W','C100','W100','K03','K05','H22']:
 p=files[k[0]].with_suffix('.odb') if k.endswith('100') else Path(k)/'run.odb';o=session.openOdb(name=str(p.resolve()),readOnly=True);v.setValues(displayedObject=o);info=json.load(open('data/'+k+'.json'));dyn=o.steps[info['step']]
 for mode in ['flange','U13']:
  j=min(range(len(dyn.frames)),key=lambda i:abs(dyn.frames[i].frameValue-info['peak'][mode][1]));sel=('FLANGE_SOLID-1',) if mode=='flange' else tuple(n for n in o.rootAssembly.instances.keys() if n.startswith(('CSEG_','SSEG_','FLANGE_SOLID')))
  v.odbDisplay.displayGroup.replace(leaf=dgo.LeafFromPartInstance(partInstanceName=sel));v.odbDisplay.setFrame(step=3,frame=j)
  if mode=='flange':
   v.odbDisplay.display.setValues(plotState=(CONTOURS_ON_UNDEF,));a=o.steps['Gravity'].frames[-1].fieldOutputs['S'];b=dyn.frames[j].fieldOutputs['S'];ins=o.rootAssembly.instances['FLANGE_SOLID-1'];total=a.getSubset(region=ins)+b.getSubset(region=ins);v.odbDisplay.setPrimaryVariable(field=total,outputPosition=INTEGRATION_POINT,refinement=(INVARIANT,'Mises'));limit=350e6;view='Top'
  else:
   v.odbDisplay.display.setValues(plotState=(CONTOURS_ON_DEF,));v.odbDisplay.setPrimaryVariable(variableLabel='U',outputPosition=NODAL,refinement=(INVARIANT,'Magnitude'));limit=2.;view='Iso'
  v.odbDisplay.commonOptions.setValues(visibleEdges=FEATURE,deformationScaling=UNIFORM,uniformScaleFactor=1);v.odbDisplay.contourOptions.setValues(minAutoCompute=OFF,minValue=0,maxAutoCompute=OFF,maxValue=limit);v.view.setValues(session.views[view]);v.view.fitView();v.view.zoom(zoomFactor=0.74 if mode=='flange' else 1.0);session.printToFile(fileName='plates/'+k+'_'+mode,format=PNG,canvasObjects=(v,))
 o.close()
