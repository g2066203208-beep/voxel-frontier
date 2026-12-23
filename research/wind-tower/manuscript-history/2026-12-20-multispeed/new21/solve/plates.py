# Abaqus Viewer 2025. Adapted from manuscript-history/2026-12-18-native-i9/plates.py.
from abaqus import session
from abaqusConstants import *
import os,sys,json,csv,visualization,displayGroupOdbToolset as dgo
from pathlib import Path
import numpy as np
root=Path(os.environ['FE21'])
group=os.environ['SERIES21']
v=session.viewports[session.currentViewportName];v.setValues(width=205,height=155)
session.pngOptions.setValues(imageSize=(1890,1430));session.printOptions.setValues(vpDecorations=OFF,vpBackground=OFF)
v.viewportAnnotationOptions.setValues(title=OFF,state=OFF,compass=OFF,triad=ON,legendPosition=(2,94),legendDecimalPlaces=2,legendNumberFormat=SCIENTIFIC,legendBox=OFF)
out=Path(os.environ['OUT21'])
out.mkdir(exist_ok=True,parents=True)
name='FLANGE_SOLID-1'
sheet=[]
for tag in [group,group+'120']:
    wd=root/tag
    op=wd/'run.odb'
    a=session.openOdb(name=str(op.resolve()),readOnly=True)
    source=wd/'savedF' if tag=='R' and os.environ['KEY21']=='F11' and (wd/'savedF').is_dir() else wd
    o=session.openOdb(name=str((source/'cont.odb').resolve()),readOnly=True)
    v.setValues(displayedObject=o)
    v.odbDisplay.displayGroup.replace(leaf=dgo.LeafFromPartInstance(partInstanceName=(name,)))
    for key in [os.environ['KEY21']]:
        records=list(csv.DictReader((wd/'post'/(key+'_frames.csv')).open()))
        pk=max([r for r in records if float(r['t_s'])>=30],key=lambda r:float(r['plate_MPa']))
        step=o.steps[key]
        t=float(pk['t_s']);j=min(range(len(step.frames)),key=lambda ii:abs(step.frames[ii].frameValue-t))
        assert abs(step.frames[j].frameValue-t)<.00002
        v.odbDisplay.setFrame(step=list(o.steps.keys()).index(key),frame=j)
        v.odbDisplay.display.setValues(plotState=(CONTOURS_ON_UNDEF,))
        s0=a.steps['Gravity'].frames[-1].fieldOutputs['S'].getSubset(region=a.rootAssembly.instances[name])
        ds=step.frames[j].fieldOutputs['S'].getSubset(region=o.rootAssembly.instances[name])
        total=ds+s0
        blocks=total.bulkDataBlocks
        assert len(blocks)==1
        x=np.asarray(blocks[0].data,dtype=float)*1.e-6
        assert x.shape==(55296,6)
        q=np.sqrt(.5*((x[:,0]-x[:,1])**2+(x[:,1]-x[:,2])**2+(x[:,2]-x[:,0])**2)+3*(x[:,3:]**2).sum(1))
        i=int(q.argmax());code='%d/IP%d'%(blocks[0].elementLabels[i],blocks[0].integrationPoints[i])
        assert abs(q[i]-float(pk['plate_MPa']))<.001 and code==pk['plate_site'],(code,q[i],pk['plate_site'],pk['plate_MPa'])
        v.odbDisplay.setPrimaryVariable(field=total,outputPosition=INTEGRATION_POINT,refinement=(INVARIANT,'Mises'))
        v.odbDisplay.commonOptions.setValues(visibleEdges=FEATURE,deformationScaling=UNIFORM,uniformScaleFactor=1)
        v.odbDisplay.contourOptions.setValues(minAutoCompute=OFF,minValue=0,maxAutoCompute=OFF,maxValue=450.e6)
        v.view.setValues(session.views['Top']);v.view.fitView();v.view.zoom(zoomFactor=.74)
        img=out/((tag if tag.endswith('120') else tag+'100')+'_'+key)
        session.printToFile(fileName=str(img),format=PNG,canvasObjects=(v,))
        sheet.append(dict(file=img.name+'.png',case=key,t_s=t,site=code,max_IP_MPa=float(q[i]),limit_Pa=450.e6,frame=j))
        (out/('plates_'+key+'.json')).write_text(json.dumps(sheet,indent=2))
    o.close();a.close()
