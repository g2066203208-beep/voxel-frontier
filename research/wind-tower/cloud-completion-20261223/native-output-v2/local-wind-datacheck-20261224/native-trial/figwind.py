from abaqus import session
from abaqusConstants import *
import visualization,displayGroupOdbToolset as dgo
import os,sys,json
p=os.path.abspath(sys.argv[-1])
root=os.path.join(os.path.dirname(p),'wind_figures');os.makedirs(root,exist_ok=True)
db=session.openOdb(name=p,readOnly=True)
v=session.Viewport(name='Review',width=260,height=180)
v.setValues(displayedObject=db)
session.printOptions.setValues(vpDecorations=ON,vpBackground=OFF)
session.pngOptions.setValues(imageSize=(2100,1454))
F='FLANGE_SOLID-1'
def show(n,label,ref=None,part=F):
 v.odbDisplay.displayGroup.replace(leaf=dgo.LeafFromPartInstance(partInstanceName=(part,)))
 if ref:v.odbDisplay.setPrimaryVariable(variableLabel=label,outputPosition=INTEGRATION_POINT,refinement=(INVARIANT,ref))
 else:v.odbDisplay.setPrimaryVariable(variableLabel=label,outputPosition=INTEGRATION_POINT)
 v.odbDisplay.display.setValues(plotState=(CONTOURS_ON_UNDEF,))
 v.odbDisplay.commonOptions.setValues(visibleEdges=FEATURE)
 v.odbDisplay.basicOptions.setValues(averageElementOutput=OFF)
 v.view.setValues(session.views['Front' if n.startswith('outer') else 'Iso'])
 v.view.fitView()
 session.printToFile(fileName=os.path.join(root,n),format=PNG,canvasObjects=(v,))
import numpy as np
data=np.load(os.path.join(os.path.dirname(p),'verified','stress_base_and_increment.npz'))
scratch=session.ScratchOdb(odb=db)
for key in list(db.steps.keys())[-4:]:
 st=scratch.Step(name='TOTAL_'+key,description='Linear total MPa',domain=TIME,timePeriod=1.)
 fr=st.Frame(incrementNumber=1,frameValue=1.,description=key)
 total=fr.FieldOutput(name='STOTAL',description='Base plus static increment MPa',type=TENSOR_3D_FULL,validInvariants=(MISES,MAX_PRINCIPAL,MIN_PRINCIPAL))
 for part in (F,'SSEG_01-1','CSEG_31-1'):
  ids=data[part+'_element_ip'];x=data[part+'_base_S_MPa']+data[key+'_'+part+'_delta_S_MPa']
  labs=np.unique(ids[:,0]);assert np.array_equal(ids[:,0],np.repeat(labs,len(ids)//len(labs)))
  total.addData(position=INTEGRATION_POINT,instance=db.rootAssembly.instances[part],labels=tuple(map(int,labs)),data=tuple(map(tuple,x.tolist())))
 v.odbDisplay.setFrame(frame=fr)
 for part,ref in [(F,'Mises'),('SSEG_01-1','Mises'),('CSEG_31-1','Max. Principal'),('CSEG_31-1','Min. Principal')]:
  show(key+'_'+part+'_'+ref.split('.')[0]+'_MPa','STOTAL',ref,part)
db.close()

