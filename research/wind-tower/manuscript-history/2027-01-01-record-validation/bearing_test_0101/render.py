from abaqus import *
from abaqusConstants import *
import visualization,displayGroupOdbToolset as dg
import os,json,sys
from pathlib import Path as P
case=os.environ['PT_CASE']
folder=P(os.environ.get('INPUT_FOLDER',str(P.cwd()/case)))
source=folder/'run.odb'
assert source.is_file() and not source.with_suffix('.lck').exists()
out=P('native')/case;out.mkdir(parents=True,exist_ok=True)
db=session.openOdb(name=str(source),readOnly=True)
v=session.viewports[session.currentViewportName]
v.setValues(displayedObject=db,width=180,height=140);v.makeCurrent()
session.graphicsOptions.setValues(backgroundStyle=SOLID,backgroundColor='#FFFFFF')
session.printOptions.setValues(rendition=COLOR,vpDecorations=OFF,vpBackground=OFF,reduceColors=False)
session.pngOptions.setValues(imageSize=(1800,1400))
v.viewportAnnotationOptions.setValues(triad=ON,triadColor='#333333',legend=ON,legendDecimalPlaces=2,legendNumberFormat=SCIENTIFIC,legendTextColor='#131B24',state=OFF,title=OFF,annotations=OFF,compass=OFF,legendBox=OFF)
v.odbDisplay.commonOptions.setValues(visibleEdges=NONE,deformationScaling=UNIFORM,uniformScaleFactor=1.0)
s=db.steps['PT_BALANCE']; nf=len(s.frames)-1
ll=[]
fl='FLANGE_SOLID-1'
scratch=session.ScratchOdb(odb=db)
tmp=scratch.Step(name='Readback',description='Nodal scalar copies, original units',domain=TIME,timePeriod=1.0)
tmp.Frame(incrementNumber=0,frameValue=0.0,description='Zero')
frames={}
def copyContact(i):
    fr=s.frames[i]
    outfr=tmp.Frame(incrementNumber=i,frameValue=fr.frameValue,description='From original contact pair, no missing value imputation')
    inst=db.rootAssembly.instances[fl]
    for name in ('COPEN','CPRESS'):
        label,=[k for k in fr.fieldOutputs.keys() if k.split()[0]==name]
        data=sorted([(z.nodeLabel,float(z.data)) for z in fr.fieldOutputs[label].values if z.instance.name==fl and abs(z.data)<1.e25])
        assert 1<=len(data)<=1296 and len(set([k for k,value in data]))==len(data)
        scalar=outfr.FieldOutput(name=name+'_RAW',description='Original contact pair data on steel face',type=SCALAR)
        scalar.addData(position=NODAL,instance=inst,labels=tuple(k for k,value in data),data=tuple((value,)for k,value in data))
        assert sorted([(z.nodeLabel,float(z.data)) for z in scalar.values])==data
    return outfr
def plot(i,name,part=fl,ref=None,lo=None,hi=None,side=False):
    f=s.frames[i]
    k,=[key for key in f.fieldOutputs.keys() if key.split()[0]==name]
    v.odbDisplay.display.setValues(plotState=(UNDEFORMED,))
    v.odbDisplay.displayGroup.replace(leaf=dg.LeafFromPartInstance(partInstanceName=(part,)))
    v.odbDisplay.setFrame(step=0,frame=i)
    kw=dict(field=f.fieldOutputs[k],outputPosition=NODAL if name in ('CPRESS','COPEN','U') else INTEGRATION_POINT)
    if ref is not None:kw['refinement']=ref
    if name in ('COPEN','CPRESS'):
        if i not in frames:frames[i]=copyContact(i)
        v.odbDisplay.setFrame(frame=frames[i])
        v.odbDisplay.setPrimaryVariable(field=frames[i].fieldOutputs[name+'_RAW'],outputPosition=NODAL)
    else:v.odbDisplay.setPrimaryVariable(**kw)
    if lo is not None:
        v.odbDisplay.contourOptions.setValues(maxAutoCompute=OFF,minAutoCompute=OFF,maxValue=hi,minValue=lo,numIntervals=12)
    else:v.odbDisplay.contourOptions.setValues(maxAutoCompute=ON,minAutoCompute=ON,numIntervals=12)
    v.odbDisplay.display.setValues(plotState=(CONTOURS_ON_DEF if side else CONTOURS_ON_UNDEF,))
    h=112.05 if part==fl else (110.6 if part=='CSEG_31-1' else 117.75)
    cam=(0,h-14,0) if part==fl and not side else ((2,h+9,-8) if part!=fl else (1,h-4,-13))
    up=(0,0,1) if part==fl and not side else (0,1,0)
    v.view.setValues(projection=PARALLEL,cameraPosition=cam,cameraTarget=(0,h,0),cameraUpVector=up)
    v.view.fitView();v.view.zoom(zoomFactor=.80);v.view.pan(xFraction=.115,yFraction=0.0)
    stem='%s_%s_%03d%s'%(part.split('_')[0],name,i,'_actual' if side else '')
    dest=out/stem
    if not dest.with_suffix('.png').exists():session.printToFile(fileName=str(dest),format=PNG,canvasObjects=(v,))
    ll.append(dict(instance=part,step=s.name,frame=i,progress=f.frameValue,variable=k,file=dest.name+'.png',bounds=[lo,hi],refinement=str(ref),state='deformed x1' if side else 'undeformed'))
    print('PRINT_OK',dest,flush=True)
for i in [20]:
    plot(i,'COPEN',lo=0.,hi=.018)
    plot(i,'CPRESS',lo=0.,hi=144.e6)
if 'U' in s.frames[-1].fieldOutputs.keys():
    plot(nf,'U',ref=(COMPONENT,'U2'),side=True)
    plot(nf,'S',ref=(INVARIANT,'Mises'),lo=0.,hi=330.e6)
    if not case.endswith('elastic'):plot(nf,'PEEQ',lo=0.,hi=.005,side=True)
    plot(nf,'S','CSEG_31-1',(INVARIANT,'Max. Principal'),lo=-12.e6,hi=12.e6)
    plot(nf,'S','SSEG_01-1',(INVARIANT,'Mises'),lo=0.,hi=120.e6)
db.close()
(out/'views.json').write_text(json.dumps(ll,indent=2))
print('PASS_NATIVE',len(ll),flush=True)



from abaqus import *
from abaqusConstants import *
import visualization,displayGroupOdbToolset as dg
import os,json,sys
from pathlib import Path as P
w=P.cwd();case=os.environ['PT_CASE']
folder=P(os.environ.get('INPUT_FOLDER',str(P.cwd()/case)))
source=folder/'run.odb'
assert source.is_file() and not source.with_suffix('.lck').exists()
out=P('native')/case;out.mkdir(parents=True,exist_ok=True)
db=session.openOdb(name=str(source),readOnly=True)
v=session.viewports[session.currentViewportName]
v.setValues(displayedObject=db,width=185,height=111);v.makeCurrent()
session.graphicsOptions.setValues(backgroundStyle=SOLID,backgroundColor='#FFFFFF')
session.printOptions.setValues(rendition=COLOR,vpDecorations=OFF,vpBackground=OFF,reduceColors=False)
session.pngOptions.setValues(imageSize=(2000,1200))
v.viewportAnnotationOptions.setValues(triad=ON,triadColor='#333333',legend=ON,legendDecimalPlaces=2,legendNumberFormat=SCIENTIFIC,legendTextColor='#131B24',state=OFF,title=OFF,annotations=OFF,compass=OFF,legendBox=OFF)
v.odbDisplay.commonOptions.setValues(visibleEdges=EXTERIOR,deformationScaling=UNIFORM,uniformScaleFactor=1.0)
s=db.steps['PT_BALANCE']
v.odbDisplay.display.setValues(plotState=(UNDEFORMED,))
items=[]
for k in ['FLANGE_SOLID-1','CSEG_31-1','SSEG_01-1']:
 inst=db.rootAssembly.instances[k]
 coords={n.label:n.coordinates for n in inst.nodes}
 labs=[]
 for e in inst.elements:
  xx=[coords[i] for i in e.connectivity]
  if min(a[0] for a in xx)>1.25 and max(a[2]for a in xx)<1.e-5 and max(a[2]for a in xx)>-0.00001 and min(a[2]for a in xx)<-1.e-5 and max(a[1] for a in xx)>=111.54 and min(a[1] for a in xx)<112.49:
   labs.append(str(e.label))
 print('SELECTED',k,len(labs),flush=True)
 assert len(labs)>0
 items.append((k,tuple(labs)))
for j,(instance,els) in enumerate(items):
 leaf=dg.LeafFromElementLabels(partInstanceName=instance,elementLabels=els)
 if j==0:v.odbDisplay.displayGroup.replace(leaf=leaf)
 else:v.odbDisplay.displayGroup.add(leaf=leaf)
def render(i):
 v.odbDisplay.setFrame(step=0,frame=i)
 v.odbDisplay.setPrimaryVariable(variableLabel='U',outputPosition=NODAL,refinement=(COMPONENT,'U2'))
 v.odbDisplay.contourOptions.setValues(maxAutoCompute=OFF,minAutoCompute=OFF,maxValue=0.,minValue=-.048,numIntervals=12)
 v.odbDisplay.display.setValues(plotState=(CONTOURS_ON_DEF,))
 v.view.setValues(projection=PARALLEL,cameraPosition=(1.925,112.01,5.),cameraTarget=(1.925,112.01,0.),cameraUpVector=(0,1,0),width=1.37,height=.822,nearPlane=1.,farPlane=12.)
 v.view.setValues(viewOffsetX=0.,viewOffsetY=0.)
 session.printToFile(fileName=str(out/('section_%03d'%i)),format=PNG,canvasObjects=(v,))
for i in [20]:render(i)
db.close()
(out/'section.json').write_text(json.dumps(dict(case=case,variable='U2 (m)',deformed_scale=1,cut='Elements adjoining Z=0 from negative Z, X positive',sets=items),indent=2))
print('SECTION_OK',case,flush=True)

