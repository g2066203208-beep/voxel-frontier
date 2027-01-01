from abaqus import *
from abaqusConstants import *
import visualization,displayGroupOdbToolset as dg
import os,json,sys
from pathlib import Path as P
case=os.environ['PT_CASE']
folder=P(os.environ.get('INPUT_FOLDER',str(P.cwd()/case)))
source=folder/'run.odb'
assert source.is_file() and not source.with_suffix('.lck').exists()
out=P('interface')/case;out.mkdir(parents=True,exist_ok=True)
db=session.openOdb(name=str(source),readOnly=True)
v=session.viewports[session.currentViewportName]
v.setValues(displayedObject=db,width=166,height=166);v.makeCurrent()
session.graphicsOptions.setValues(backgroundStyle=SOLID,backgroundColor='#FFFFFF')
session.printOptions.setValues(rendition=COLOR,vpDecorations=OFF,vpBackground=OFF,reduceColors=False)
session.pngOptions.setValues(imageSize=(1160,1160))
v.viewportAnnotationOptions.setValues(triad=ON,triadColor='#333333',legend=ON,legendDecimalPlaces=1,legendNumberFormat=FIXED,legendTextColor='#131B24',state=OFF,title=OFF,annotations=OFF,compass=OFF,legendBox=OFF)
v.odbDisplay.commonOptions.setValues(visibleEdges=EXTERIOR,deformationScaling=UNIFORM,uniformScaleFactor=1.0)
s=db.steps['PT_BALANCE']; nf=len(s.frames)-1
import numpy as np, math,hashlib
cname='CSEG_31-1'
inst=db.rootAssembly.instances[cname]
x=np.array([a.coordinates for a in inst.nodes],dtype=float)
e=np.array([a.connectivity for a in inst.elements])-1
cent=x[e].mean(1)
ca=math.radians(-48.75)
ids=np.where(abs(np.arctan2(cent[:,2],cent[:,0])-ca)<0.01)[0]
assert len(ids)in(8,32)
assert abs(s.frames[-1].frameValue-1)<1.e-6
z=s.frames[-1].fieldOutputs['S'].getSubset(region=inst,position=INTEGRATION_POINT)
assert list(z.componentLabels)==['S11','S22','S33','S12','S13','S23']
assert len(z.values)==len(e)and list(a.elementLabel for a in z.values)==list(range(1,len(e)+1))
S=np.array([a.data for a in z.values],dtype=float)[:,[[0,3,4],[3,1,5],[4,5,2]]]/1.e6
t=cent[:,[2,1,0]]*[-1,0,1]
t/=np.linalg.norm(t,axis=1)[:,None]
st=np.einsum('ni,nij,nj->n',t,S,t)
sz=S[:,1,1];s1=np.linalg.eigvalsh(S)[:,2]
chk=json.loads((P('extract')/case/'check.json').read_text())
assert nf==chk['frames_after_zero']
assert np.array_equal(np.load(P('extract')/case/('f%03d.npz'%nf))['C_S'].astype(float)[:,[[0,3,4],[3,1,5],[4,5,2]]]/1.e6,S)
scratch=session.ScratchOdb(odb=db)
tmp=scratch.Step(name='Readback',description='Direct tensor projections in MPa, original geometry',domain=TIME,timePeriod=1.0)
tmp.Frame(incrementNumber=0,frameValue=0.0,description='Zero')
fr=tmp.Frame(incrementNumber=nf,frameValue=1.0,description='PT end')
v.odbDisplay.display.setValues(plotState=(UNDEFORMED,))
v.odbDisplay.displayGroup.replace(leaf=dg.LeafFromElementLabels(partInstanceName=cname,elementLabels=tuple(str(q+1)for q in ids)))
meta=dict(case=case,frame=nf,odb_sha256=chk['odb'],projection='hoop and vertical normal stress and largest principal stress, MPa',section='original geometry, azimuth -52.5 to -45 deg, height view 110.6-112 m',labels=(ids+1).tolist(),data={})
for key,val in [('Hoop_MPa',st),('Axial_MPa',sz),('Smax_MPa',s1)]:
 field=fr.FieldOutput(name=key,description='C3D8R original integration points in MPa',type=SCALAR)
 field.addData(position=INTEGRATION_POINT,instance=inst,labels=tuple(range(1,len(e)+1)),data=tuple((float(q),)for q in val))
 assert np.allclose(np.array([q.data for q in field.values]),val,atol=2.e-6,rtol=1.e-6)
 v.odbDisplay.setFrame(frame=fr)
 v.odbDisplay.setPrimaryVariable(field=field,outputPosition=INTEGRATION_POINT)
 lo,hi,n={'Hoop_MPa':(-18.,12.,15),'Smax_MPa':(-6.,12.,9),'Axial_MPa':(-36.,9.,15)}[key]
 v.odbDisplay.contourOptions.setValues(contourType=QUILT,maxAutoCompute=OFF,minAutoCompute=OFF,maxValue=hi,minValue=lo,numIntervals=n)
 v.odbDisplay.display.setValues(plotState=(CONTOURS_ON_UNDEF,))
 c0=math.cos(ca);s0=math.sin(ca);r=2.07
 v.view.setValues(projection=PARALLEL,cameraPosition=(r*c0-6*s0,111.32,r*s0+6*c0),cameraTarget=(r*c0,111.32,r*s0),cameraUpVector=(0,1,0),width=1.54,height=1.54,nearPlane=1.,farPlane=12.)
 v.view.setValues(viewOffsetX=0.,viewOffsetY=0.)
 session.printToFile(fileName=str(out/key),format=PNG,canvasObjects=(v,))
 meta['data'][key]=val[ids].tolist()
db.close()
(out/'check.json').write_text(json.dumps(meta,indent=2))
print('CUT_OK',case,flush=True)
