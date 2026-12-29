# coding: utf-8
"""Abaqus/Viewer 2025. Export original final-frame contact fields. No ODB writes."""
from abaqus import *
from abaqusConstants import *
import visualization, displayGroupOdbToolset as dg
import csv, json, hashlib
from pathlib import Path as P
here=P.cwd()
base=here.parent/'stage2_joint_20261227'/'seam_screen'/'single_joint'
assert here.drive.upper()=='D:' and not (here/'viewer_native.json').exists()
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''): h.update(b)
    return h.hexdigest()
v=session.viewports[session.currentViewportName]
v.setValues(width=180,height=140)
v.makeCurrent()
session.graphicsOptions.setValues(backgroundStyle=SOLID,backgroundColor='#FFFFFF')
session.printOptions.setValues(rendition=COLOR,vpDecorations=OFF,vpBackground=OFF,reduceColors=False)
session.pngOptions.setValues(imageSize=(1800,1400))
outs=[]
for speed in ('56','70'):
    label='GAP'+speed
    folder=base/label
    odb=folder/'run.odb'
    meta=json.loads((folder/'ramp/details.json').read_text('utf-8-sig'))
    assert not odb.with_suffix('.lck').exists() and sha(odb)==meta['source_sha']
    assert sha(folder/'run.inp')==meta['input_sha']
    assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (folder/'run.sta').read_text()
    stat=(odb.stat().st_size,odb.stat().st_mtime_ns)
    db=session.openOdb(name=str(odb),readOnly=True)
    try:
        step='S'+speed+'_F_CONTROL'
        assert list(db.steps.keys())==['PT_BALANCE','Gravity',step]
        frames=db.steps[step].frames
        idx=len(frames)-1
        frm=frames[idx]
        assert idx==22 and abs(frm.frameValue-1.)<1.e-7
        reg=db.rootAssembly.instances['CSEG_31-1']
        nodes=reg.nodeSets['FACE_BOTTOM'].nodes
        pp={n.label:n.coordinates for n in nodes}
        assert len(pp)==144 and max([abs(pt[1]-109.2) for pt in pp.values()])<.00002
        v.setValues(displayedObject=db)
        v.viewportAnnotationOptions.setValues(triad=ON,triadColor='#333333',legend=ON,legendDecimalPlaces=2,legendNumberFormat=SCIENTIFIC,legendTextColor='#131B24',state=OFF,title=OFF,annotations=OFF,compass=OFF,legendBox=OFF)
        v.odbDisplay.commonOptions.setValues(visibleEdges=ALL)
        v.odbDisplay.display.setValues(plotState=(UNDEFORMED,))
        v.odbDisplay.setFrame(step=2,frame=idx)
        v.odbDisplay.displayGroup.replace(leaf=dg.LeafFromPartInstance(partInstanceName=('CSEG_31-1',)))
        scratch=session.ScratchOdb(odb=db)
        visstep=scratch.Step(name='Joint109',description='Copy final nodal fields without changes',domain=TIME,timePeriod=1.0)
        visstep.Frame(incrementNumber=0,frameValue=0.,description='Zero')
        trial=visstep.Frame(incrementNumber=idx,frameValue=1.,description=step)
        data={}
        info=dict(job=label,step=step,frame=idx,load_fraction=frm.frameValue,odb_sha256=meta['source_sha'],inp_sha256=meta['input_sha'],fields=[])
        for fld,low,high,bins,unit in [('COPEN',-.003,.033,12,'m'),('CPRESS',0.,45.e6,9,'Pa')]:
            field_key,=[k for k in frm.fieldOutputs.keys() if k.split()[0]==fld and 'CSEG_31-1_SURF_BOTTOM' in k and 'CSEG_30-1_SURF_TOP' in k]
            field=frm.fieldOutputs[field_key]
            print('VARIABLE',field_key,field.values[0].position,flush=True)
            assert field.values[0].position==NODAL
            vals={a.nodeLabel:float(a.data) for a in field.values if a.instance.name=='CSEG_31-1'}
            assert sorted(vals)==sorted(pp) and min(vals.values())>=low and max(vals.values())<=high
            data[fld]=vals
            v.odbDisplay.display.setValues(plotState=(UNDEFORMED,))
            # Preserve the contact-pair field unchanged with a short name in session memory.
            pairkeys=[k for k in frm.fieldOutputs.keys() if k.split()[0]==fld]
            assert pairkeys==[field_key],pairkeys
            var=fld+'_'+unit
            v.odbDisplay.setFrame(step=2,frame=idx)
            try:
                v.odbDisplay.setPrimaryVariable(variableLabel=fld,outputPosition=ELEMENT_NODAL)
                method='Consolidated native field, one contact pair, ELEMENT_NODAL display'
            except Exception as why:
                print('AVAILABLE_METHOD',str(why),flush=True)
                var={'COPEN':'GAP_m','CPRESS':'PRESS_Pa'}[fld]
                displayed=trial.FieldOutput(name=var,description='Original final nodal values in '+unit,type=SCALAR)
                ids=tuple(sorted(vals))
                displayed.addData(position=NODAL,instance=reg,labels=ids,data=tuple((vals[i],) for i in ids))
                assert {a.nodeLabel:float(a.data) for a in displayed.values if a.instance.name=='CSEG_31-1'}==vals
                v.odbDisplay.setFrame(frame=trial)
                v.odbDisplay.setPrimaryVariable(field=displayed,outputPosition=NODAL)
                method='Session scalar, 144 unchanged original values, no extrapolation, NODAL display'
            print('DISPLAY',method,flush=True)
            v.odbDisplay.contourOptions.setValues(maxAutoCompute=OFF,minAutoCompute=OFF,maxValue=high,minValue=low,numIntervals=bins)
            v.odbDisplay.display.setValues(plotState=(CONTOURS_ON_UNDEF,))
            v.view.setValues(projection=PARALLEL,cameraPosition=(0.,95.,0.),cameraTarget=(0.,109.2,0.),cameraUpVector=(0.,0.,1.))
            v.view.fitView()
            v.view.zoom(zoomFactor=.84)
            v.view.pan(xFraction=.115,yFraction=0.)
            name=label+'_'+fld+'_022'
            assert not P(name+'.png').exists()
            session.printToFile(fileName=name,format=PNG,canvasObjects=(v,))
            print('PRINT_OK',name,flush=True)
            info['fields'].append(dict(method=method,key=field_key,file=name+'.png',unit=unit,limits=[low,high],minimum=min(vals.values()),maximum=max(vals.values()),peak_node=int(max(vals,key=vals.get)),count=len(vals)))
        info['nodes']=[dict(node=i,X_m=float(pp[i][0]),Y_m=float(pp[i][1]),Z_m=float(pp[i][2]),COPEN_m=data['COPEN'][i],CPRESS_Pa=data['CPRESS'][i]) for i in sorted(pp)]
        info['open_zero_pressure']=len([i for i in pp if data['COPEN'][i]>0 and data['CPRESS'][i]==0])
        assert info['open_zero_pressure']=={'56':0,'70':91}[speed]
        outs.append(info)
        v.odbDisplay.display.setValues(plotState=(UNDEFORMED,))
    finally:
        db.close()
    assert stat==(odb.stat().st_size,odb.stat().st_mtime_ns)
with open('viewer_native.json','x') as f: json.dump(outs,f,indent=2,allow_nan=False)
print('PASS_NATIVE_CONTACT',len(outs),flush=True)
