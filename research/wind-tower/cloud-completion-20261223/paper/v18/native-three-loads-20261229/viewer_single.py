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
assert list(db.steps.keys())[-3:]==['E_D05','W_114','WE_114_D05']
v.odbDisplay.setFrame(step=4,frame=237)
grav=db.steps['Gravity'].frames[-1].fieldOutputs['S']
case={237:('W','W_114',0.),242:('WE','WE_114_D05',0.),254:('E','E_D05',30.)}
assert not (root/'stress_view.json').exists() and not list(root.glob('stress_*.png'))
req=[('FLANGE_SOLID',MISES,'Mises',112.05,0.,420.),('SSEG_01',MISES,'Mises',117.75,0.,144.),('CSEG_31',MAX_PRINCIPAL,'Max. Principal',110.60,-6.,30.)]
scratch=session.ScratchOdb(odb=db)
st=scratch.Step(name='Readback',description='Total stress comparisons in memory',domain=TIME,timePeriod=135.0)
st.Frame(incrementNumber=0,frameValue=0.0,description='Zero')
frames={}
for idx in [237,242,254]:
    tag,stepname,shift=case[idx]
    step=db.steps[stepname]
    trial=st.Frame(incrementNumber=idx,frameValue=idx*.25,description='Initial stress plus signed modal perturbation')
    for part,measure,iv,hy,lo,hi in req:
        if idx==242 and part!='FLANGE_SOLID':continue
        rgn=db.rootAssembly.instances[part+'-1']
        tg=grav.getSubset(region=rgn)+step.frames[idx].fieldOutputs['S'].getSubset(region=rgn)
        var='%s%d%s'%(tag,idx,part.split('_')[0])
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
    for idx in [237,242,254]:
        if idx==242 and part!='FLANGE_SOLID':continue
        tag,stepname,shift=case[idx]
        step=db.steps[stepname]
        v.odbDisplay.display.setValues(plotState=(UNDEFORMED,))
        v.odbDisplay.setFrame(frame=frames[idx])
        frame=step.frames[idx]
        assert abs(frame.frameValue-.25*idx)<1.e-6
        var='%s%d%s'%(tag,idx,part.split('_')[0])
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
        name='stress_%s_%s_%03d'%(tag,part,idx)
        out(name)
        summ.append(dict(part=part,file=name+'.png',step=step.name,load=tag,frame=idx,t_s=frame.frameValue,common_s=frame.frameValue+shift,limits_Pa=[lo*1.e6,hi*1.e6],field='Gravity[-1].S + modal increment S',invariant=iv,ip_peak_Pa=peak[0],element=peak[1],integration_point=peak[2],ip_count=len(fld.values)))
v.odbDisplay.display.setValues(plotState=(UNDEFORMED,))
db.close()
assert stat==(source.stat().st_size,source.stat().st_mtime_ns)
with open('stress_view.json','w')as f:json.dump(summ,f,indent=2)
print('PASS_NATIVE',len(summ),flush=True)
