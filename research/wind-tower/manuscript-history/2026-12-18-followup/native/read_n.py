from read_pt import *
from abaqusConstants import ON, INTEGRATION_POINT
from odbAccess import openOdb
def field(f,a,k='S'):
 blocks=f.fieldOutputs[k].getSubset(region=a,position=INTEGRATION_POINT,readOnly=ON).bulkDataBlocks
 assert len(blocks)==1
 b=blocks[0];v=np.array(b.data,float);el=np.array(b.elementLabels);ip=np.array(b.integrationPoints)
 ix=np.lexsort((ip,el));assert np.isfinite(v).all()
 return v[ix],el[ix],ip[ix]
def flange_coord(a):
 node={n.label:np.array(n.coordinates,float) for n in a.nodes}
 el={e.label:e.connectivity for e in a.elements};q=np.array([[node[i] for i in el[e]] for e in sorted(el)])
 m=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])
 # Abaqus brick IP order is lexicographic, not node order.
 ip=m[[0,1,3,2,4,5,7,6]]
 w=np.prod(1+ip[:,None,:]*m[None,:,:]/np.sqrt(3),axis=2)/8
 return (w@q).reshape(-1,3)
def mises(s):
 return np.sqrt(.5*((s[:,0]-s[:,1])**2+(s[:,1]-s[:,2])**2+(s[:,2]-s[:,0])**2)+3*(s[:,3:]**2).sum(1))
def read(k):
 d=P(k);p=d/'run.odb';o=openOdb(path=str(p.resolve()),readOnly=True);ins=o.rootAssembly.instances
 F=ins['FLANGE_SOLID-1'];B=ins['PT_36X15P2-1'];base=ins['CSEG_01-1'].nodeSets['FACE_BOTTOM'];xyz=flange_coord(F);r=np.hypot(xyz[:,0],xyz[:,2]);rows=[];hot=[];prev=np.zeros(len(xyz))
 for step in [o.steps['PT_BALANCE']] if k=='Bridge' else [o.steps['PT_BALANCE'],o.steps['Gravity']]:
  for f in list(step.frames)[1:]:
   s,e,i=field(f,F);s*=1e-6;v=mises(s)
   assert np.array_equal(e,np.repeat(np.arange(1,6913),8)) and np.array_equal(i,np.tile(np.arange(1,9),6912))
   pe,e2,i2=field(f,F,'PEEQ');pe=pe.ravel();assert np.array_equal(e,e2) and np.array_equal(i,i2)
   b=field(f,B)[0].reshape(36,-1)[:,0]*1e-6;assert len(b)==36
   pt=vec(f,B.nodeSets['SET_PT_BOTTOM_GEOM'],'RF')[:,1].sum()/1e6
   baseR=vec(f,base,'RF')[:,1].sum()/1e6
   row=dict(case=k,step=step.name,t=f.frameValue,PT_MN=sum(b)*.00112,PT_min_MPa=min(b),PT_max_MPa=max(b),PTbaseRF_MN=pt,baseRF_MN=baseR,totalRF_MN=pt+baseR,top_mean_mm=face(f,ins['CSEG_31-1'],'FACE_TOP')['mean_mm'],top_warp_mm=face(f,ins['CSEG_31-1'],'FACE_TOP')['warp_mm'],btm_mean_mm=face(f,ins['CSEG_30-1'],'FACE_BOTTOM')['mean_mm'])
   for name,mask in [('all',r>0),('anchor',abs(r-1.75)<=.05),('knee',(r>1.95)&(r<=2.15)),('outer',r>=2.35)]:
    for nm,w in [('mises_MPa',v),('PEEQ',pe),('deltaPEEQ',pe-prev)]:
     j=np.argmax(np.where(mask,w,-1));row[name+'_'+nm]=w[j];row[name+'_'+nm+'_id']='%d/%d'%(e[j],i[j]) if w[j]>0 else ''
    row[name+'_PEEQ_gt1e8']=int(np.sum(mask & (pe>1e-8)))
   for lab,ip in [(6114,5),(4992,8),(6082,6),(5238,5),(1336,1)]:
    j=(lab-1)*8+ip-1;z=dict(case=k,step=step.name,t=f.frameValue,el=lab,ip=ip,r_m=r[j],y_m=xyz[j,1],mises_MPa=v[j],PEEQ=pe[j]);z.update(zip(['S11','S22','S33','S12','S13','S23'],s[j]));hot.append(z)
   for reg in step.historyRegions.values():
    for name,z in reg.historyOutputs.items():
     if name in ['ALLIE','ALLPD','ALLSD','ALLAE','ALLDMD','ALLWK','ALLSE','CFN2','CAREA'] and len(z.data):row[name]=min(z.data,key=lambda ij:abs(ij[0]-f.frameValue))[1]
   if k=='Bridge':
    for key in ['DAMAGET','DAMAGEC','CPRESS','COPEN']:
     kk=next((z for z in f.fieldOutputs.keys() if z.split()[0]==key),None)
     if kk and len(f.fieldOutputs[kk].values):
      x=max(f.fieldOutputs[kk].values,key=lambda u:u.data);row[key]=x.data;row[key+'_id']=str((x.instance.name,x.elementLabel or x.nodeLabel,x.integrationPoint))
   rows.append(row);prev=pe
  print(k,step.name,rows[-1],flush=True)
 o.close()
 writecsv('results/'+k+'_native.csv',rows);writecsv('results/'+k+'_points.csv',hot)
 json.dump(dict(inp=sha(d/'run.inp'),odb=sha(p),sta=sha(d/'run.sta'),msg=sha(d/'run.msg'),sta_complete='COMPLETED SUCCESSFULLY' in (d/'run.sta').read_text()),open('results/'+k+'_native.json','w'),indent=2)
if __name__=='__main__':
 for k in sys.argv[1:]:read(k)


