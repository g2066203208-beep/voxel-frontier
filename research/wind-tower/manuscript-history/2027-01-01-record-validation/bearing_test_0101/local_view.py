from abaqus import *
from abaqusConstants import *
import visualization,displayGroupOdbToolset as dg
import os,json,sys
from pathlib import Path as P
w=P.cwd();case=os.environ['PT_CASE']
folder=P(os.environ.get('INPUT_FOLDER',str(P.cwd()/case)))
source=folder/'run.odb'
assert source.is_file() and not source.with_suffix('.lck').exists()
out=P('detail')/case;out.mkdir(parents=True,exist_ok=True)
db=session.openOdb(name=str(source),readOnly=True)
v=session.viewports[session.currentViewportName]
v.setValues(displayedObject=db,width=185,height=111);v.makeCurrent()
session.graphicsOptions.setValues(backgroundStyle=SOLID,backgroundColor='#FFFFFF')
session.printOptions.setValues(rendition=COLOR,vpDecorations=OFF,vpBackground=OFF,reduceColors=False)
session.pngOptions.setValues(imageSize=(2000,1200))
v.viewportAnnotationOptions.setValues(triad=ON,triadColor='#333333',legend=ON,legendDecimalPlaces=2,legendNumberFormat=SCIENTIFIC,legendTextColor='#131B24',state=OFF,title=OFF,annotations=OFF,compass=OFF,legendBox=OFF)
v.odbDisplay.commonOptions.setValues(visibleEdges=EXTERIOR,deformationScaling=UNIFORM,uniformScaleFactor=1.0)
s=db.steps['PT_BALANCE']
v.odbDisplay.display.setValues(plotState=(UNDEFORMED,))
items=[]
for k in ['FLANGE_SOLID-1','CSEG_31-1','SSEG_01-1']:
 inst=db.rootAssembly.instances[k]
 coords={n.label:n.coordinates for n in inst.nodes}
 labs=[]
 for e in inst.elements:
  xx=[coords[i] for i in e.connectivity]
  if min(a[0] for a in xx)>1.25 and max(a[2]for a in xx)<1.e-5 and max(a[2]for a in xx)>-0.00001 and min(a[2]for a in xx)<-1.e-5 and max(a[1] for a in xx)>=111.54 and min(a[1] for a in xx)<112.49:
   labs.append(str(e.label))
 print('SELECTED',k,len(labs),flush=True)
 assert len(labs)>0
 items.append((k,tuple(labs)))
for j,(instance,els) in enumerate(items):
 leaf=dg.LeafFromElementLabels(partInstanceName=instance,elementLabels=els)
 if j==0:v.odbDisplay.displayGroup.replace(leaf=leaf)
 else:v.odbDisplay.displayGroup.add(leaf=leaf)
def render(i):
 v.odbDisplay.setFrame(step=0,frame=i)
 v.odbDisplay.setPrimaryVariable(variableLabel='U',outputPosition=NODAL,refinement=(COMPONENT,'U2'))
 v.odbDisplay.contourOptions.setValues(maxAutoCompute=OFF,minAutoCompute=OFF,maxValue=0.,minValue=-.096,numIntervals=12)
 v.odbDisplay.display.setValues(plotState=(CONTOURS_ON_DEF,))
 v.view.setValues(projection=PARALLEL,cameraPosition=(1.718,112.006,5.),cameraTarget=(1.718,112.006,0.),cameraUpVector=(0,1,0),width=.520,height=.312,nearPlane=1.,farPlane=12.)
 v.view.setValues(viewOffsetX=0.,viewOffsetY=0.)
 session.printToFile(fileName=str(out/('section_%03d'%i)),format=PNG,canvasObjects=(v,))
for i in ([14,20,30,200,229] if case=='RB606' else [14,len(s.frames)-1]):
 assert s.frames[i].incrementNumber==i
 render(i)
db.close()
(out/'section.json').write_text(json.dumps(dict(case=case,concluded=case!='RB606',variable='U2 (m)',deformed_scale=1,cut='Elements adjoining Z=0 from negative Z, X positive',sets=items),indent=2))
print('SECTION_OK',case,flush=True)

