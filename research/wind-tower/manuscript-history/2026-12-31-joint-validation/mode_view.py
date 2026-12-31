# -*- coding: utf-8 -*-
"""abaqus viewer noGUI=mode_view.py in the output directory with MODAL_INPUT set to the existing 90-mode production ODB. No solve."""
from abaqus import session
from abaqusConstants import *
import visualization,os,json,hashlib
from pathlib import Path as P
import numpy as np
root=P.cwd();assert root.drive.upper()=='D:'
p=P(os.environ['MODAL_INPUT']).resolve()
def sha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for y in iter(lambda:f.read(4194304),b''):h.update(y)
 return h.hexdigest()
hs=json.loads((root/'modal_rings.json').read_text(encoding='utf8'))['run.odb']
assert sha(p)==hs and not p.with_suffix('.lck').exists()
z=np.load(str(root/'modal_rings.npz'),allow_pickle=False)
db=session.openOdb(name=str(p),readOnly=True)
v=session.viewports[session.currentViewportName];v.setValues(displayedObject=db,width=150,height=199)
v.makeCurrent()
session.graphicsOptions.setValues(backgroundStyle=SOLID,backgroundColor='#FFFFFF')
session.printOptions.setValues(rendition=COLOR,vpDecorations=OFF,vpBackground=OFF,reduceColors=False)
session.pngOptions.setValues(imageSize=(1500,1990))
v.viewportAnnotationOptions.setValues(triad=ON,triadColor='#333333',legend=ON,legendDecimalPlaces=2,legendNumberFormat=SCIENTIFIC,legendTextColor='#131B24',state=OFF,title=OFF,annotations=OFF,compass=OFF,legendBox=OFF)
v.odbDisplay.commonOptions.setValues(visibleEdges=NONE,deformationScaling=UNIFORM,uniformScaleFactor=1.0)
v.odbDisplay.display.setValues(plotState=(UNDEFORMED,CONTOURS_ON_DEF))
v.odbDisplay.superimposeOptions.setValues(visibleEdges=FEATURE,edgeColorFillShade='#8A8F99',renderStyle=WIREFRAME)
result=[]
assert list(db.steps.keys())[2]=='MODAL_90'
try:
 for i in (1,2,3,4,6,7,10,14,16,19,23,28,46):
  v.odbDisplay.setFrame(step=2,frame=i)
  f=db.steps['MODAL_90'].frames[i]
  assert f.mode==i and abs(float(f.frequency)-z['EIGFREQ'][i-1])<.001
  v.odbDisplay.setDeformedVariable(variableLabel='U')
  v.odbDisplay.setPrimaryVariable(variableLabel='U',outputPosition=NODAL,refinement=(INVARIANT,'Magnitude'))
  u=z['Umode'][i-1,1:,:][:,[0,2]]
  dom=int(np.argmax(np.sum(u*u,axis=0)));peak=np.linalg.norm(u,axis=1).max()
  mx=max(np.linalg.norm(blk.data,axis=1).max() for blk in f.fieldOutputs['U'].bulkDataBlocks)
  scale=float(min(18./peak,42./mx))
  v.odbDisplay.commonOptions.setValues(uniformScaleFactor=scale)
  cam=(68.,125.,585.) if dom==0 else (585.,125.,68.)
  v.view.setValues(projection=PARALLEL,cameraPosition=cam,cameraTarget=(0,125,0),cameraUpVector=(0,1,0))
  v.view.fitView()
  key='m90_mode_%02d'%i
  session.printToFile(fileName=key,format=PNG,canvasObjects=(v,))
  png=root/(key+'.png')
  result.append(dict(mode=i,Hz=float(z['EIGFREQ'][i-1]),scale=scale,dominant_view='XZ'[dom],step='MODAL_90',frame=i,variable='U Magnitude',file=png.name,sha256=sha(png)))
  print('PRINT_OK',key,flush=True)
finally:db.close()
assert sha(p)==hs
(root/'modal_figures.json').write_text(json.dumps(dict(odb_sha256=hs,figures=result),indent=2)+'\n',encoding='utf8')
