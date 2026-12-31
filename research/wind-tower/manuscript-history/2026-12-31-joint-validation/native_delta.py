# coding: utf-8
"""Run after interaction.py using abaqus viewer noGUI=native_delta.py from the validation folder.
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
vp.viewportAnnotationOptions.setValues(triad=ON,triadColor='#333333',legend=ON,legendDecimalPlaces=2,legendNumberFormat=FIXED,legendTextColor='#131B24',state=OFF,title=OFF,annotations=OFF,compass=OFF,legendBox=ON,legendBackgroundStyle=OTHER,legendBackgroundColor='#FFFFFF')
T={'C31':('CSEG_31-1',MAX_PRINCIPAL,'Max. Principal',110.6,-6.,30.),
   'S01':('SSEG_01-1',MISES,'Mises',117.75,0.,156.),
   'outer':('FLANGE_SOLID-1',MISES,'Mises',112.05,0.,180.),
   'inner':('FLANGE_SOLID-1',MISES,'Mises',112.05,0.,420.)}
sources={'G324A':archive/'operating_20261226/run.odb','G324B':work/'G324/run.odb',
         'C96A':archive/'stage2_identification_20261226/run.odb','C96B':work/'C96B/run.odb'}
def draw_pair(code,acts):
 path=sources[code+'A']
 stamp=path.stat()
 db=session.openOdb(name=str(path),readOnly=True)
 vp.setValues(displayedObject=db)
 vp.odbDisplay.commonOptions.setValues(visibleEdges=NONE)
 vp.odbDisplay.display.setValues(plotState=(UNDEFORMED,))
 scratch=session.ScratchOdb(odb=db)
 st=scratch.Step(name='Paired',description='Design difference of stress invariants at matched points',domain=TIME,timePeriod=100.)
 st.Frame(incrementNumber=0,frameValue=0.,description='Zero')
 j=0
 flange=db.rootAssembly.instances['FLANGE_SOLID-1']
 grid=np.array([v.coordinates for v in flange.nodes],float)
 conn=np.array([v.connectivity for v in flange.elements],int)
 cent=grid[conn-1].mean(1)
 mask=np.hypot(cent[:,0],cent[:,2])<2.35
 for action in acts:
  tag=code+'_'+action
  out=dest/(tag+'_delta.json')
  if out.exists():continue
  summary=[]
  m=np.load(tag+'_delta.npz')
  fr=int(m['frame']);clock=float(m['time'])
  pos=list(csv.DictReader((work/(tag+'_sites.csv')).open()))[fr]
  timing=list(csv.DictReader((work/(tag+'_clock.csv')).open()))[fr]
  assert abs(float(pos['t_s'])-clock)<1e-5
  for region,k,lim in [('C31','C',.30),('S01','S',.60),('inner','F',1.8),('outer','F',1.8)]:
   e=int(pos[region+'_eA']);ip=int(pos[region+'_ipA'])
   name,inv,title,y,lo,hi=T[region]
   inst=db.rootAssembly.instances[name]
   els=np.array([v.label for v in inst.elements])
   assert np.array_equal(els,np.arange(1,len(els)+1))
   assert np.array_equal(m[k+'_conn'],np.array([v.connectivity for v in inst.elements],int))
   data=m[k]
   nip=len(data)//len(els)
   assert nip==(1 if k=='C' else 8) and abs(data).max()<lim
   loc=(e-1)*nip+ip-1
   assert abs(data[loc]-float(timing[region+'_fixed_d']))<1.e-6
   vp.odbDisplay.display.setValues(plotState=(UNDEFORMED,))
   vp.odbDisplay.displayGroup.replace(leaf=dg.LeafFromPartInstance(partInstanceName=(name,)))
   j+=1
   sc=st.Frame(incrementNumber=j,frameValue=float(j),description=tag+' frame '+str(fr))
   fld=sc.FieldOutput(name='dMPa',description='Design minus original, stress invariant',type=SCALAR)
   fld.addData(position=INTEGRATION_POINT,instance=inst,labels=tuple(int(x)for x in els),data=tuple((float(x),)for x in data))
   vp.odbDisplay.setFrame(frame=sc)
   seq=fld.values;assert len(seq)==len(data)
   assert seq[loc].elementLabel==e and seq[loc].integrationPoint==ip and abs(seq[loc].data-data[loc])<1e-6
   z=np.concatenate([np.asarray(b.data).reshape(-1) for b in fld.bulkDataBlocks])
   mx=float(np.max(abs(z-data)));assert mx<1e-6
   vp.odbDisplay.setPrimaryVariable(field=fld,outputPosition=INTEGRATION_POINT)
   vp.odbDisplay.contourOptions.setValues(maxAutoCompute=OFF,minAutoCompute=OFF,maxValue=lim,minValue=-lim,numIntervals=12)
   vp.odbDisplay.display.setValues(plotState=(CONTOURS_ON_UNDEF,))
   if k=='F':
    labels=tuple(int(q+1)for q in np.flatnonzero(mask if region=='inner' else ~mask))
    assert e in labels
    vp.odbDisplay.displayGroup.replace(leaf=dg.LeafFromElementLabels(partInstanceName=name,elementLabels=labels))
    cam=(.15,y+12.,-3.);up=(0.,0.,-1.)
   else:
    lx=np.array([inst.getNodeFromLabel(label=v).coordinates for v in inst.getElementFromLabel(label=e).connectivity]).mean(0)
    angle=math.atan2(lx[2],lx[0])
    cam=(10*math.cos(angle),y+(5. if k=='C' else 2.),10*math.sin(angle));up=(0.,1.,0.)
   vp.view.setValues(projection=PARALLEL,cameraPosition=cam,cameraTarget=(0.,y,0.),cameraUpVector=up,viewOffsetX=0.,viewOffsetY=0.)
   vp.view.fitView();vp.view.zoom(zoomFactor=.90);vp.view.pan(xFraction=.12,yFraction=0.)
   stem=tag+'_diff_'+region
   session.printToFile(fileName=str(dest/stem),format=PNG,canvasObjects=(vp,))
   assert (dest/(stem+'.png')).is_file()
   summary.append(dict(image=stem+'.png',case=tag,frame=fr,time_s=clock,region=region,part=name,element=e,ip=ip,delta_MPa=float(data[loc]),display_limit_MPa=lim,field_max_error=mx,n_field_IP=len(seq),meaning='B minus A, paired '+title+' at each integration point, printed on A undeformed mesh.'))
   print(stem,seq[loc].data,mx,flush=True)
  out.write_text(json.dumps(summary,indent=2)+'\n')
 vp.odbDisplay.display.setValues(plotState=(UNDEFORMED,))
 db.close()
 assert stamp.st_size==path.stat().st_size and stamp.st_mtime_ns==path.stat().st_mtime_ns
draw_pair('C96',['WE'])
draw_pair('G324',['W','E','WE'])
print('verified_native_differences',flush=True)
