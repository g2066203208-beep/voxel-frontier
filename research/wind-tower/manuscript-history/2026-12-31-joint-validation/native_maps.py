# coding: utf-8
"""Run using abaqus viewer noGUI=native_maps.py from the validation folder.
Use Abaqus native contour rendering. Pressure and contact opening are not represented here.
"""
from abaqus import *
from abaqusConstants import *
import visualization,displayGroupOdbToolset as dg
import os,json,csv,math
from pathlib import Path as P
import numpy as np
work=P.cwd();assert work.drive.upper()=='D:'
archive=work.parent/'I8R'/'NEW21_pilot_20261226'
dest=work/'native';dest.mkdir(exist_ok=True)
vp=session.viewports[session.currentViewportName]
vp.setValues(width=240,height=140)
vp.makeCurrent()
session.graphicsOptions.setValues(backgroundStyle=SOLID,backgroundColor='#FFFFFF')
session.printOptions.setValues(rendition=COLOR,vpDecorations=OFF,vpBackground=OFF,reduceColors=False)
session.pngOptions.setValues(imageSize=(2400,1400))
vp.viewportAnnotationOptions.setValues(triad=ON,triadColor='#333333',legend=ON,legendDecimalPlaces=1,legendNumberFormat=FIXED,legendTextColor='#131B24',state=OFF,title=OFF,annotations=OFF,compass=OFF,legendBox=ON,legendBackgroundStyle=OTHER,legendBackgroundColor='#FFFFFF')
T={'C31':('CSEG_31-1',MAX_PRINCIPAL,'Max. Principal',110.6,-6.,30.),
   'S01':('SSEG_01-1',MISES,'Mises',117.75,0.,156.),
   'outer':('FLANGE_SOLID-1',MISES,'Mises',112.05,0.,180.),
   'inner':('FLANGE_SOLID-1',MISES,'Mises',112.05,0.,420.)}
sources={'G324A':archive/'operating_20261226/run.odb','G324B':work/'G324/run.odb',
         'C96A':archive/'stage2_identification_20261226/run.odb','C96B':work/'C96B/run.odb'}
def batch(code):
 path=sources[code];ident=code[-1];key=code[:-1]
 out=dest/(code+'.json')
 if out.is_file():
  summary=json.loads(out.read_text())
  assert all((dest/d['image']).is_file() for d in summary)
  return
 assert not path.with_suffix('.lck').exists()
 stamp=path.stat()
 db=session.openOdb(name=str(path),readOnly=True)
 vp.setValues(displayedObject=db)
 vp.odbDisplay.commonOptions.setValues(visibleEdges=NONE)
 vp.odbDisplay.display.setValues(plotState=(UNDEFORMED,))
 grav=db.steps['Gravity'].frames[-1].fieldOutputs['S']
 scratch=session.ScratchOdb(odb=db)
 st=scratch.Step(name='JointTotal',description='Total stress in MPa, gravity once plus signed modal increment',domain=TIME,timePeriod=100.)
 st.Frame(incrementNumber=0,frameValue=0.,description='Zero')
 summary=[];j=0
 flange=db.rootAssembly.instances['FLANGE_SOLID-1']
 grid=np.array([v.coordinates for v in flange.nodes],float)
 conn=np.array([v.connectivity for v in flange.elements],int)
 cent=grid[conn-1].mean(1)
 mask=np.hypot(cent[:,0],cent[:,2])<2.35
 for action in (['WE'] if key=='C96' else ['WE','E','W']):
  sname={'WE':'WE_114_D05','E':'E_D05','W':'W_114'}[action]
  source=db.steps[sname];it=list(db.steps.keys()).index(sname)
  vp.odbDisplay.display.setValues(plotState=(UNDEFORMED,));vp.odbDisplay.setFrame(step=it,frame=1)
  marks=list(csv.DictReader((work/(key+'_'+action+'_clock.csv')).open()))
  pos=list(csv.DictReader((work/(key+'_'+action+'_sites.csv')).open()))
  for region in ['C31','outer','S01','inner']:
   select=marks[0 if action=='E' else 120:]
   r=max(select,key=lambda a:float(a[region+'_'+ident]))
   fr=int(r['frame']);ts=float(r['t_s']);value=float(r[region+'_'+ident])
   el=int(pos[fr][region+'_e'+ident]);ip=int(pos[fr][region+'_ip'+ident])
   frame=source.frames[fr]
   assert abs(float(frame.frameValue)-ts)<.00002
   name,inv,title,y,lo,hi=T[region]
   inst=db.rootAssembly.instances[name]
   vp.odbDisplay.display.setValues(plotState=(UNDEFORMED,))
   vp.odbDisplay.displayGroup.replace(leaf=dg.LeafFromPartInstance(partInstanceName=(name,)))
   total=(grav.getSubset(region=inst)+frame.fieldOutputs['S'].getSubset(region=inst))*1.e-6
   j+=1
   sc=st.Frame(incrementNumber=j,frameValue=float(j),description=sname+' frame '+str(fr))
   label='MPa'
   sc.FieldOutput(name=label,description='Total stress in MPa',field=total)
   vp.odbDisplay.setFrame(frame=sc);u=sc.fieldOutputs[label]
   vals=u.getScalarField(invariant=inv).getSubset(region=inst.getElementFromLabel(label=el))
   pt,=[v.data for v in vals.values if v.elementLabel==el and v.integrationPoint==ip]
   assert abs(float(pt)-value)<.001,(name,pt,value)
   vp.odbDisplay.setPrimaryVariable(field=u,outputPosition=INTEGRATION_POINT,refinement=(INVARIANT,title))
   vp.odbDisplay.contourOptions.setValues(maxAutoCompute=OFF,minAutoCompute=OFF,maxValue=hi,minValue=lo,numIntervals=12)
   vp.odbDisplay.display.setValues(plotState=(CONTOURS_ON_UNDEF,))
   if region in ('inner','outer'):
    labels=tuple(int(q+1)for q in np.flatnonzero(mask if region=='inner' else ~mask))
    assert el in labels
    vp.odbDisplay.displayGroup.replace(leaf=dg.LeafFromElementLabels(partInstanceName=name,elementLabels=labels))
    cam=(.15,y+12.,-3.);up=(0.,0.,-1.)
   else:
    lx=np.array([inst.getNodeFromLabel(label=v).coordinates for v in inst.getElementFromLabel(label=el).connectivity]).mean(0)
    angle=math.atan2(lx[2],lx[0])
    cam=(10*math.cos(angle),y+(5. if region=='C31' else 2.),10*math.sin(angle));up=(0.,1.,0.)
   vp.view.setValues(projection=PARALLEL,cameraPosition=cam,cameraTarget=(0.,y,0.),cameraUpVector=up,viewOffsetX=0.,viewOffsetY=0.)
   vp.view.fitView();vp.view.zoom(zoomFactor=.90);vp.view.pan(xFraction=.12,yFraction=0.)
   stem=code+'_'+action+'_'+region
   session.printToFile(fileName=str(dest/stem),format=PNG,canvasObjects=(vp,))
   assert (dest/(stem+'.png')).is_file()
   summary.append(dict(image=stem+'.png',model=code,step=sname,part=name,region=region,frame=fr,time_s=ts,element=el,ip=ip,checked_MPa=float(pt),tabulated_MPa=value,limits_MPa=[lo,hi],variable=title,source='Abaqus Viewer 2025, Gravity.S + signed dynamic S. Undeformed shape.'))
   print(stem,pt,value,flush=True)
 vp.odbDisplay.display.setValues(plotState=(UNDEFORMED,))
 db.close()
 assert stamp.st_size==path.stat().st_size and stamp.st_mtime_ns==path.stat().st_mtime_ns
 out.write_text(json.dumps(summary,indent=2)+'\n')
for name in os.environ.get('WT_PLOT','C96A C96B G324A G324B').split():
 batch(name)
print('verified_native_output',flush=True)
