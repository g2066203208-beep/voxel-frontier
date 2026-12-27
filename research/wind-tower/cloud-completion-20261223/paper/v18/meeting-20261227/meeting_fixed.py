# -*- coding: utf-8 -*-
"""Abaqus/Viewer 2025. Read-only comparison of existing fields. No job submission."""
from abaqus import session
from abaqusConstants import *
import visualization, displayGroupOdbToolset as dg
import os,sys,json,math
from pathlib import Path as P
root=P.cwd()
assert root.drive.upper()=='D:' and not (root.parents[1]/'PAUSE_EQ').exists()
key=os.environ['MEET_VARIANT']
directory={'A100':'operating_20261226','N100':'stage2_material_20261227','C48':'stage1_synthesis_20261226','C96':'stage2_identification_20261226'}[key]
source=root.parents[1]/directory/'run.odb'
assert source.exists() and not source.with_suffix('.lck').exists()
assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in source.with_suffix('.sta').read_text(errors='ignore')
old=(source.stat().st_size,source.stat().st_mtime_ns)
db=session.openOdb(name=str(source),readOnly=True)
v=session.viewports[session.currentViewportName]
v.setValues(displayedObject=db,width=180,height=140)
v.makeCurrent()
session.graphicsOptions.setValues(backgroundStyle=SOLID,backgroundColor='#FFFFFF')
session.printOptions.setValues(rendition=COLOR,vpDecorations=OFF,vpBackground=OFF,reduceColors=False)
session.pngOptions.setValues(imageSize=(1800,1400))
v.viewportAnnotationOptions.setValues(triad=ON,triadColor='#333333',legend=ON,legendDecimalPlaces=2,legendNumberFormat=SCIENTIFIC,legendTextColor='#131B24',state=OFF,title=OFF,annotations=OFF,compass=OFF,legendBox=OFF)
v.odbDisplay.commonOptions.setValues(visibleEdges=NONE)
v.odbDisplay.display.setValues(plotState=(UNDEFORMED,))
def select(inst):
    v.odbDisplay.display.setValues(plotState=(UNDEFORMED,))
    v.odbDisplay.displayGroup.replace(leaf=dg.LeafFromPartInstance(partInstanceName=(inst,)))
def output(name,plate):
    y=112.05 if plate else 110.60
    v.view.setValues(projection=PARALLEL,cameraPosition=(1.2,y+(14 if plate else 4),-8),cameraTarget=(0,y,0),cameraUpVector=(0,1,0))
    v.view.fitView()
    v.view.zoom(zoomFactor=.81)
    v.view.pan(xFraction=.115,yFraction=0.0)
    session.printToFile(fileName=name,format=PNG,canvasObjects=(v,))
    print('SAVED',name,flush=True)
def record(name,inst,step,idx,t,field,scalar,unit):
    vals=scalar.values
    peak=max([(a.data,a.elementLabel,a.integrationPoint)for a in vals])
    assert len(vals)==(55296 if inst[0]=='F' else (768 if key=='C96' else 384))
    assert math.isfinite(peak[0])
    name=key+'_fixed_'+name
    output(name,inst[0]=='F')
    rows.append({'file':name+'.png','variant':key,'source':directory+'/run.odb','instance':inst,'step':step,'frame':idx,'time':t,'field':field,'unit':unit,'peak':peak[0],'label':peak[1],'ip':peak[2],'count':len(vals)})
rows=[]
if key in ('A100','N100'):
    inst='FLANGE_SOLID-1'
    v.odbDisplay.setFrame(step=0,frame=2)
    select(inst)
    obs=db.steps['PT_BALANCE'].frames[2]
    scalar=obs.fieldOutputs['PEEQ'].getSubset(region=db.rootAssembly.instances[inst])
    v.odbDisplay.setPrimaryVariable(variableLabel='PEEQ',outputPosition=INTEGRATION_POINT)
    v.odbDisplay.contourOptions.setValues(maxAutoCompute=OFF,minAutoCompute=OFF,maxValue=.003,minValue=0.,numIntervals=12)
    v.odbDisplay.display.setValues(plotState=(CONTOURS_ON_UNDEF,))
    record('pt',inst,'PT_BALANCE',2,obs.frameValue,'PEEQ',scalar,'1')
v.odbDisplay.display.setValues(plotState=(UNDEFORMED,))
v.odbDisplay.setFrame(step=1,frame=3)
grav=db.steps['Gravity'].frames[-1].fieldOutputs['S']
scratch=session.ScratchOdb(odb=db)
st=scratch.Step(name='Comparisons',description='Read-only matching time controls',domain=TIME,timePeriod=135.)
st.Frame(incrementNumber=0,frameValue=0.0,description='Zero')
tasks=[]
if key=='SKIP':
    tasks.extend([('CSEG_31-1','W_114',87.),('CSEG_31-1','E_D05',57.),('CSEG_31-1','WE_114_D05',87.)])
if key in ('N100','A100'):
    tasks.extend([('FLANGE_SOLID-1','W_114',60.),('FLANGE_SOLID-1','E_D05',30.),('FLANGE_SOLID-1','WE_114_D05',60.)])
else:
    tasks.append(('CSEG_31-1','WE_114_D05',59.25))
    v.odbDisplay.commonOptions.setValues(visibleEdges=ALL,edgeColorFillShade='#313845')
for k,(inst,step,t) in enumerate(tasks,1):
    idx=int(round(t/(1.25 if key=='N100' else .25)))
    f=db.steps[step].frames[idx]
    assert abs(f.frameValue-t)<1.e-6
    part=db.rootAssembly.instances[inst]
    plate=inst[0]=='F'
    inv,iv,lo,hi=(MISES,'Mises',0.,504.) if plate else (MAX_PRINCIPAL,'Max. Principal',-6.,30.)
    total=grav.getSubset(region=part)+f.fieldOutputs['S'].getSubset(region=part)
    # The scratch frame index is just a plot key. Time in the receipt comes from the actual source frame.
    fr=st.Frame(incrementNumber=k,frameValue=float(k),description=step+' real source frame '+str(idx))
    var='F'+str(idx)+step.split('_')[0]+('FL' if plate else 'CC')
    fr.FieldOutput(name=var,description='Gravity plus perturbation, Pa',field=total)
    select(inst)
    v.odbDisplay.setFrame(frame=fr)
    temp=fr.fieldOutputs[var]
    sc=temp.getScalarField(invariant=inv)
    v.odbDisplay.setPrimaryVariable(field=temp,outputPosition=INTEGRATION_POINT,refinement=(INVARIANT,iv))
    v.odbDisplay.contourOptions.setValues(maxAutoCompute=OFF,minAutoCompute=OFF,maxValue=hi*1e6,minValue=lo*1e6,numIntervals=12)
    v.odbDisplay.display.setValues(plotState=(CONTOURS_ON_UNDEF,))
    record(('FL_' if plate else 'C31_')+step,inst,step,idx,f.frameValue,'Gravity.S + modal S, '+iv,sc,'Pa')
db.close()
assert (source.stat().st_size,source.stat().st_mtime_ns)==old
P(key+'_fixed_images.json').write_text(json.dumps(rows,indent=2))
print('PASS_SAVED',key,len(rows),flush=True)
