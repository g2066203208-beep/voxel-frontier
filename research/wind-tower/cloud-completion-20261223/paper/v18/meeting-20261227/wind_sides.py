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
source=root/(key+'_EWM.odb')
assert source.exists() and not source.with_suffix('.lck').exists()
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
    y=117.75 if steel else 110.60
    v.view.setValues(projection=PARALLEL,cameraPosition=(1.2,y+(14 if plate else 4),-8),cameraTarget=(0,y,0),cameraUpVector=(0,1,0))
    v.view.fitView()
    v.view.zoom(zoomFactor=.81)
    v.view.pan(xFraction=.115,yFraction=0.0)
    session.printToFile(fileName=name,format=PNG,canvasObjects=(v,))
    print('SAVED',name,flush=True)
keys=list(db.steps.keys())
print('STEPS',keys,flush=True)
step='S70_F_CONTROL'
gi=[x for x in keys if 'GRAV' in x.upper()][-1]
g=db.steps[gi].frames[-1]
f=db.steps[step].frames[-1]
scratch=session.ScratchOdb(odb=db)
st=scratch.Step(name='TotalSC',description='Stress in Pa',domain=TIME,timePeriod=2.)
rows=[]
for i,short in enumerate(('S01','C31'),1):
    steel=short=='S01'
    inst='SSEG_01-1' if steel else 'CSEG_31-1'
    want={'S01':{'A100':197.129,'IR120':196.304},'C31':{'A100':37.019,'IR120':36.321}}[short][key]
    inv,iv,lo,hi,ips=(MISES,'Mises',0.,216.e6,8) if steel else (MAX_PRINCIPAL,'Max. Principal',-8.e6,40.e6,1)
    p=db.rootAssembly.instances[inst]
    import numpy as np
    npz=P('D:/WT52/W98/static/strain/DMP')/(key+'_SOLVE')/'verified'/'stress_base_and_increment.npz'
    data=np.load(str(npz))
    ids=data[inst+'_element_ip']
    x=(data[inst+'_base_S_MPa']+data[step+'_'+inst+'_delta_S_MPa'])*1.e6
    labs=np.unique(ids[:,0])
    assert np.array_equal(ids[:,0],np.repeat(labs,ips))
    assert np.array_equal(ids[:,1],np.tile(np.arange(1,1+ips),len(labs)))
    v.odbDisplay.setFrame(step=keys.index(step),frame=len(db.steps[step].frames)-1)
    
    
    fr=st.Frame(incrementNumber=i,frameValue=float(i),description=step)
    total=fr.FieldOutput(name='ACT70'+short,description='Base and static perturbation in Pa',type=TENSOR_3D_FULL,validInvariants=(MISES,MAX_PRINCIPAL,MIN_PRINCIPAL))
    total.addData(position=INTEGRATION_POINT,instance=p,labels=tuple(map(int,labs)),data=tuple(map(tuple,x.tolist())))
    select(inst)
    v.odbDisplay.setFrame(frame=fr)
    field=fr.fieldOutputs['ACT70'+short]
    sc=field.getScalarField(invariant=inv)
    peak=max([(a.data,a.elementLabel,a.integrationPoint) for a in sc.values])
    assert len(sc.values)==(768 if steel else 384)
    print('PEAK',peak,flush=True)
    assert abs(peak[0]/1e6-want)<.01
    v.odbDisplay.setPrimaryVariable(field=field,outputPosition=INTEGRATION_POINT,refinement=(INVARIANT,iv))
    v.odbDisplay.contourOptions.setValues(maxAutoCompute=OFF,minAutoCompute=OFF,maxValue=hi,minValue=lo,numIntervals=12)
    v.odbDisplay.basicOptions.setValues(averageElementOutput=OFF)
    v.odbDisplay.display.setValues(plotState=(CONTOURS_ON_UNDEF,))
    name=key+'_static_'+short
    output(name,False)
    rows.append(dict(file=name+'.png',variant=key,source=source.name,instance=inst,step=step,frame=len(db.steps[step].frames)-1,time='static',field=gi+' + static, '+iv,unit='Pa',peak=peak[0],label=peak[1],ip=peak[2],count=len(sc.values)))
    
db.close()

assert (source.stat().st_size,source.stat().st_mtime_ns)==old
P(key+'_static_SC_images.json').write_text(json.dumps(rows,indent=2))
print('PASS_SAVED',key,len(rows),flush=True)
