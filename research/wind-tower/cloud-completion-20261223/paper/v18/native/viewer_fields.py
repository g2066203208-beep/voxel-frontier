# coding: utf-8
"""Open an existing analysis in Viewer read-only. Use native transient field arithmetic on common integration points."""
from abaqus import *
from abaqusConstants import *
import visualization, displayGroupOdbToolset as dg
import os,json,sys,time
from pathlib import Path as P
root=P.cwd()
assert root.drive.upper()=='D:' and not (root.parent/'PAUSE_EQ').exists()
source=(root.parent/'operating_20261226'/'run.odb').resolve()
assert source.is_file() and not source.with_suffix('.lck').exists()
stat=(source.stat().st_size,source.stat().st_mtime_ns)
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
v.odbDisplay.setFrame(step=5,frame=237)
grav=db.steps['Gravity'].frames[-1].fieldOutputs['S']
step=db.steps['WE_114_D05']
req=[('FLANGE_SOLID',MISES,'Mises',112.05,0.,420.),('SSEG_01',MISES,'Mises',117.75,0.,144.),('CSEG_31',MAX_PRINCIPAL,'Max. Principal',110.60,-6.,30.)]
scratch=session.ScratchOdb(odb=db)
st=scratch.Step(name='Readback',description='Total stress comparisons in memory',domain=TIME,timePeriod=135.0)
st.Frame(incrementNumber=0,frameValue=0.0,description='Zero')
frames={}
for idx in [237,374]:
    trial=st.Frame(incrementNumber=idx,frameValue=idx*.25,description='Initial stress plus signed modal perturbation')
    for part,measure,iv,hy,lo,hi in req:
        rgn=db.rootAssembly.instances[part+'-1']
        tg=grav.getSubset(region=rgn)+step.frames[idx].fieldOutputs['S'].getSubset(region=rgn)
        var='J%d%s'%(idx,part.split('_')[0])
        trial.FieldOutput(name=var,description='Gravity and dynamic stress in Pa',field=tg)
    frames[idx]=trial
summ=[]
def out(name):
    session.printToFile(fileName=name,format=PNG,canvasObjects=(v,))
    print('PRINT_OK',name,flush=True)
for part,measure,iv,hy,lo,hi in req:
    inst=part+'-1'
    v.odbDisplay.display.setValues(plotState=(UNDEFORMED,))
    v.odbDisplay.displayGroup.replace(leaf=dg.LeafFromPartInstance(partInstanceName=(inst,)))
    reg=db.rootAssembly.instances[inst]
    for idx in [237,374]:
        v.odbDisplay.display.setValues(plotState=(UNDEFORMED,))
        v.odbDisplay.setFrame(frame=frames[idx])
        frame=step.frames[idx]
        assert abs(frame.frameValue-.25*idx)<1.e-6
        var='J%d%s'%(idx,part.split('_')[0])
        total=frames[idx].fieldOutputs[var]
        fld=total.getScalarField(invariant=measure)
        peak=max([(a.data,a.elementLabel,a.integrationPoint)for a in fld.values])
        assert len(fld.values)=={'FLANGE_SOLID':55296,'SSEG_01':768,'CSEG_31':384}[part]
        v.odbDisplay.setPrimaryVariable(field=total,outputPosition=INTEGRATION_POINT,refinement=(INVARIANT,iv))
        v.odbDisplay.contourOptions.setValues(maxAutoCompute=OFF,minAutoCompute=OFF,maxValue=hi*1.e6,minValue=lo*1.e6,numIntervals=12)
        v.odbDisplay.display.setValues(plotState=(CONTOURS_ON_UNDEF,))
        center=hy
        v.view.setValues(projection=PARALLEL,cameraPosition=(1.2,center+(14 if part=='FLANGE_SOLID' else 4),-8),cameraTarget=(0,center,0),cameraUpVector=(0,1,0))
        v.view.fitView()
        v.view.zoom(zoomFactor=.81)
        v.view.pan(xFraction=.115,yFraction=0.0)
        name='stress_%s_%03d'%(part,idx)
        out(name)
        summ.append(dict(part=part,file=name+'.png',step=step.name,frame=idx,t_s=frame.frameValue,field='Gravity[-1].S + modal increment S',invariant=iv,ip_peak_Pa=peak[0],element=peak[1],integration_point=peak[2],ip_count=len(fld.values)))
v.odbDisplay.display.setValues(plotState=(UNDEFORMED,))
v.odbDisplay.setFrame(step=1,frame=len(db.steps['Gravity'].frames)-1)
v.odbDisplay.commonOptions.setValues(visibleEdges=ALL,renderStyle=SHADED,edgeColorFillShade='#273845')
v.viewportAnnotationOptions.setValues(legend=OFF)
for key,pts,center,dy in [('core',('FLANGE_SOLID-1',),112.05,14.),('junction',('SSEG_01-1','FLANGE_SOLID-1','CSEG_31-1'),114.1,5.5),('model',tuple(db.rootAssembly.instances.keys()),115.,7.)]:
    v.odbDisplay.displayGroup.replace(leaf=dg.LeafFromPartInstance(partInstanceName=pts))
    v.view.setValues(projection=PARALLEL,cameraPosition=(6,center+dy,-10),cameraTarget=(0,center,0),cameraUpVector=(0,1,0))
    v.view.fitView()
    if key=='junction':
        v.view.setValues(cameraPosition=(6,114.1+dy,-10),cameraTarget=(0,114.1,0),cameraUpVector=(0,1,0),width=12.5,height=9.72)
    if key=='model':
        v.view.setValues(projection=PARALLEL,cameraPosition=(410,130,605),cameraTarget=(0,130,0),cameraUpVector=(0,1,0))
        v.view.fitView()
    out('mesh_'+key)
db.close()
assert stat==(source.stat().st_size,source.stat().st_mtime_ns)
with open('stress_view.json','w')as f:json.dump(summ,f,indent=2)
print('PASS_NATIVE',len(summ),flush=True)