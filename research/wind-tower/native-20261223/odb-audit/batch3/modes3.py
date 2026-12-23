from abaqus import session
from abaqusConstants import *
import visualization, numpy as np, os, csv, json
from collections import Counter
import sys
out='audit_v2/'
db=session.openOdb(name=os.path.abspath(sys.argv[-1]),readOnly=True)
ass=db.rootAssembly
for name in ['CSEG_31-1','SSEG_01-1','FLANGE_SOLID-1','PT_36X15P2-1']:
 ins=ass.instances[name]
 print(name,Counter(e.type for e in ins.elements),ins.elements[0].connectivity,flush=True)
 np.savez_compressed(out+name+'.npz',nodes=np.array([[n.label]+list(n.coordinates) for n in ins.nodes]),elements=np.array([[e.label]+list(e.connectivity) for e in ins.elements]))
with open(out+'ring_nodes.csv','w',newline='') as h:
 w=csv.writer(h);w.writerow(['ring','instance','node','X','Y','Z'])
 for i in range(1,37):
  k='R46_%02d_U'%i
  reg=ass.nodeSets[k]
  for group in reg.nodes:
   for n in group:w.writerow([k,n.instanceName,n.label]+list(n.coordinates))
v=session.Viewport(name='ModeAudit',width=170,height=230)
v.setValues(displayedObject=db)
v.odbDisplay.setPrimaryVariable(variableLabel='U',outputPosition=NODAL,refinement=(INVARIANT,'Magnitude'))
v.odbDisplay.display.setValues(plotState=(CONTOURS_ON_DEF,))
v.odbDisplay.commonOptions.setValues(visibleEdges=FEATURE)
session.printOptions.setValues(vpDecorations=ON,vpBackground=OFF)
session.pngOptions.setValues(imageSize=(1250,1690))
modes=[]
for i in range(1,5):
 fr=db.steps['MODAL_30'].frames[i]
 assert fr.mode==i
 modes.append([i,fr.frequency,1/fr.frequency])
 with open(out+'mode%d.csv'%i,'w',newline='') as h:
  w=csv.writer(h);w.writerow(['instance','node','U1','U2','U3'])
  for b in fr.fieldOutputs['U'].bulkDataBlocks:
   name=b.instance.name if b.instance else 'ASSEMBLY'
   for lab,data in zip(b.nodeLabels,b.data):w.writerow([name,lab]+list(data))
 v.odbDisplay.setFrame(step=2,frame=i)
 for view in ['Front','Right']:
  v.view.setValues(session.views[view]);v.view.fitView()
  session.printToFile(fileName=out+'mode%d_'%i+view,format=PNG,canvasObjects=(v,))
json.dump(modes,open(out+'modes.json','w'))
db.close()

