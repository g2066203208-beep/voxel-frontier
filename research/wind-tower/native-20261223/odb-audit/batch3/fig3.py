from abaqus import session
from abaqusConstants import *
import visualization,displayGroupOdbToolset as dgo
import os,sys,json
p=os.path.abspath(sys.argv[-1])
root=os.path.join(os.path.dirname(p),'audit_v1')
m=json.load(open(os.path.join(root,'verified.json')))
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
v.odbDisplay.setFrame(step=1,frame=len(db.steps['Gravity'].frames)-1)
show('gravity_PEEQ','PEEQ')
show('gravity_VM_Pa','S','Mises')
for key in ['flange','outer']:
 v.odbDisplay.setFrame(step=3,frame=m['events'][key])
 show(key+'_increment_VM_Pa','S','Mises')
scratch=session.ScratchOdb(odb=db)
step=scratch.Step(name='LINEAR_TOTAL',description='Gravity plus modal increment in Pa',domain=TIME,timePeriod=300.0)
inst=db.rootAssembly.instances[F]
g=db.steps['Gravity'].frames[-1].fieldOutputs['S'].getSubset(region=inst)
for i,key in enumerate(['flange','outer']):
 d=db.steps[m['step']].frames[m['events'][key]].fieldOutputs['S'].getSubset(region=inst)
 fr=step.Frame(incrementNumber=i,frameValue=m['event_seconds'][key],description=key)
 fr.FieldOutput(name='STOTAL',description='Linear total stress Pa',field=g+d)
 v.odbDisplay.setFrame(frame=fr)
 show(key+'_linear_total_VM_Pa','STOTAL','Mises')
for key,part,ref in [('concrete_tension','CSEG_31-1','Max. Principal'),('steel','SSEG_01-1','Mises')]:
 ins=db.rootAssembly.instances[part]
 init=db.steps['Gravity'].frames[-1].fieldOutputs['S'].getSubset(region=ins)
 delta=db.steps[m['step']].frames[m['events'][key]].fieldOutputs['S'].getSubset(region=ins)
 newstep=scratch.Step(name=key.upper(),description='Linear total Pa',domain=TIME,timePeriod=300.0)
 fr=newstep.Frame(incrementNumber=1,frameValue=m['event_seconds'][key],description=key)
 fr.FieldOutput(name='STOTAL',description='Linear total Pa',field=init+delta)
 v.odbDisplay.setFrame(frame=fr)
 show(key+'_linear_total_Pa','STOTAL',ref,part)
db.close()

