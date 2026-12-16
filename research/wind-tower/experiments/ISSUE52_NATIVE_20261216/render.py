from abaqus import session
from abaqusConstants import *
import visualization
import displayGroupOdbToolset as dgo
import os
root=os.environ['SHAFT_DIR']; case=os.environ['SHAFT_JOB']; output=os.path.join(root,case)
o=session.openOdb(name=output+'.odb',readOnly=True);v=session.viewports[session.currentViewportName];v.setValues(displayedObject=o,width=230,height=170)
instance=o.rootAssembly.instances['RNA_FLEX_DPM-1'];labels=[str(e.label) for e in instance.elements if e.type=='B31'];assert len(labels)==150
v.odbDisplay.displayGroup.replace(leaf=dgo.LeafFromElementLabels(partInstanceName=instance.name,elementLabels=tuple(labels)))
v.odbDisplay.display.setValues(plotState=(DEFORMED,));v.odbDisplay.commonOptions.setValues(deformationScaling=UNIFORM,uniformScaleFactor=1.0,edgeLineThickness=MEDIUM)
v.viewportAnnotationOptions.setValues(triad=ON,title=ON,state=ON,legend=OFF,compass=OFF)
session.graphicsOptions.setValues(backgroundStyle=SOLID,backgroundColor='#263442');session.printOptions.setValues(vpDecorations=ON,vpBackground=ON,reduceColors=False);session.pngOptions.setValues(imageSize=(1800,1350))
v.view.setValues(session.views['Front']);v.odbDisplay.setFrame(step=list(o.steps.keys()).index('SPIN_TEST'),frame=0);v.view.fitView();v.view.zoom(zoomFactor=0.72)
for tag,idx in [('start',0),('end',len(o.steps['SPIN_TEST'].frames)-1)]:
    v.odbDisplay.setFrame(step=list(o.steps.keys()).index('SPIN_TEST'),frame=idx);session.printToFile(fileName=output+'_'+tag,format=PNG,canvasObjects=(v,))
o.close()



