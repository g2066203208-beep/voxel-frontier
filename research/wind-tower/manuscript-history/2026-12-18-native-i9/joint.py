from odbAccess import openOdb
from audit import *
import numpy as np
src=(o/'baseline_source/R57_EQ04.inp').read_text();assert sha(o/'baseline_source/R57_EQ04.inp')=='c51650b7ba732546e45d0152399954793ea7962b6b29a08b9edcde844eb1eef5'
for k,peak in [('K03',72),('K05',20)]:
 parent=P(k);d=P('J'+k[1:]);d.mkdir(exist_ok=True);p=parent/'run.odb';info=json.load(open('data/'+k+'.json'));assert sha(p)==info['odb'];db=openOdb(path=str(p.resolve()),readOnly=True);g=db.steps['Gravity'].frames[-1];dy=db.steps[info['step']];assert dy.frames[peak].frameValue==peak
 names=['CSEG_30','CSEG_31'];deck='*Heading\nR4 chosen field states - local displacement-driven static recovery\n';assembly='*Assembly,name=Assembly\n';bc='';amp='';n=0
 for name,face in zip(names,['FACE_BOTTOM','FACE_TOP']):
  ins=name+'-1';deck+=src[src.index('*Part, name='+name):].split('*End Part')[0]+'*End Part\n';assembly+=src[src.index('*Instance, name='+ins+','):].split('*End Instance')[0]+'*End Instance\n';a=db.rootAssembly.instances[ins];faceSet=a.nodeSets[face]
  def disp(fr):return {u.nodeLabel:np.array(u.data,dtype=float) for u in fr.fieldOutputs['U'].getSubset(region=faceSet).values}
  pt=disp(db.steps['PT_BALANCE'].frames[-1]);grav=disp(g);dyn=disp(dy.frames[peak]);print(name,len(pt),len(grav),len(dyn),len(faceSet.nodes));assert set(pt)==set(grav)==set(dyn)=={x.label for x in faceSet.nodes} and len(pt)>0
  for lab in sorted(grav):
   n+=1;assembly+='*Nset,nset=B%d,instance=%s\n%d,\n'%(n,ins,lab)
   for j in range(3):
    label='U%d_%d'%(n,j+1);amp+='*Amplitude,name=%s,time=TOTAL TIME\n0.,0.,1.,%.12g,2.,%.12g,3.,%.12g\n'%(label,pt[lab][j],grav[lab][j],grav[lab][j]+dyn[lab][j]);bc+='*Boundary,amplitude=%s\nB%d,%d,%d,1.\n'%(label,n,j+1,j+1)
 db.close();deck+=assembly+'*End Assembly\n'+src[src.index('*Material, name=C65'):src.index('*Material, name=C70')]+src[src.index('*Surface Interaction, name=CC_DRY'):].split('** ')[0]+'*Contact Pair,interaction=CC_DRY_MU050,type=SURFACE TO SURFACE,adjust=1e-06\nCSEG_31-1.SURF_BOTTOM, CSEG_30-1.SURF_TOP\n'+amp
 for st in ['PT','Gravity','Peak']:
  deck+='*Step,name='+st+',nlgeom=NO,inc=500,unsymm=YES\n*Static\n0.05,1.,1.e-07,0.1\n'
  if st=='PT':deck+=bc
  if st=='Gravity':deck+='*Dload\n,GRAV,9.81,0.,-1.,0.\n'
  deck+='*Output,field,frequency=1\n*Node Output\nU,RF\n*Element Output\nS,E,PEEQ,PEEQT,DAMAGET,DAMAGEC\n*Contact Output\nCSTRESS,CDISP,CSTATUS\n*Output,history,frequency=1\n*Contact Output, secondary=CSEG_31-1.SURF_BOTTOM, main=CSEG_30-1.SURF_TOP\nCFN,CFS,CAREA\n*End Step\n'
 f=d/'run.inp';assert not f.exists();f.write_bytes(deck.encode());(d/'source.json').write_text(json.dumps(dict(input_sha256=sha(f),parent_odb=info['odb'],parent=k,frame=peak,cut_nodes=n,scope='sequential static PT,gravity,selected displacement at parent flange maximum; no inertia or intervening cycles'),indent=2));print(d,sha(f))
