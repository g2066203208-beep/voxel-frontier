from odbAccess import openOdb
import numpy as np,csv,sys,re,json,hashlib
from pathlib import Path as P
def sha(p):
 with open(p,'rb') as f:
  h=hashlib.sha256()
  for x in iter(lambda:f.read(1<<20),b''):h.update(x)
 return h.hexdigest()
def vec(f,s,t):
 return np.array([v.data for v in f.fieldOutputs[t].getSubset(region=s).values],float)
def face(f,a,name):
 s=a.nodeSets[name];u=vec(f,s,'U')*1000;rf=vec(f,s,'RF')
 assert len(u)==len(rf)==144
 return dict(mean_mm=u[:,1].mean(),warp_mm=np.ptp(u[:,1]),R_MN=rf[:,1].sum()/1.e6,lo_kN=rf[:,1].min()/1000,hi_kN=rf[:,1].max()/1000)
def writecsv(p,rr):
 with open(p,'w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(key for a in rr for key in a)));w.writeheader();w.writerows(rr)
if __name__=='__main__':
 P('results').mkdir(exist_ok=True)
 for k in sys.argv[1:]:
  d=P(k);p=d/'run.odb';o=openOdb(path=str(p.resolve()),readOnly=True);ins=o.rootAssembly.instances
  r=[];ht={};allc=[a for a in ins.values() if a.name.startswith('CSEG_')]
  for a in allc:
   y={n.label:float(n.coordinates[1]) for n in a.nodes}
   for e in a.elements:ht[a.name,e.label]=np.mean([y[j] for j in e.connectivity])
  for step in o.steps.values():
   for f in list(step.frames)[1:]:
    row=dict(case=k,step=step.name,t=f.frameValue)
    for prefix,a,name in [('btm',ins['CSEG_29-1' if k=='Cut' else 'CSEG_30-1'],'FACE_BOTTOM'),('top',ins['CSEG_31-1'],'FACE_TOP')]:
     for key,z in face(f,a,name).items():row[prefix+'_'+key]=z
    row['shortening_mm']=row['btm_mean_mm']-row['top_mean_mm']
    row['sumRF_MN']=row['btm_R_MN']+row['top_R_MN']
    for key in ['DAMAGET','DAMAGEC']:
     v=f.fieldOutputs[key].values;arr=np.array([x.data for x in v]);x=v[int(np.argmax(arr))];row[key]=arr.max();row[key+'_n_gt_001']=int(np.sum(arr>.01));row[key+'_id']='%s/%d/%d'%(x.instance.name,x.elementLabel,x.integrationPoint);row[key+'_y_m']=ht[x.instance.name,x.elementLabel]
     row[key+'_interior_1m']=max(float(x.data) for x in v if 106.56<=ht[x.instance.name,x.elementLabel]<=111.)
    for reg in step.historyRegions.values():
     for key,v in reg.historyOutputs.items():
      if key.split()[0] in ('CFN2','CAREA'):row[key.split()[0]]=min(v.data,key=lambda ij:abs(ij[0]-f.frameValue))[1]
    r.append(row)
   print(k,step.name,r[-1])
  writecsv('results/'+k+'.csv',r)
  a=(d/'run.msg').read_text(errors='replace')
  json.dump(dict(inp=sha(d/'run.inp'),odb=sha(p),warnings=int(re.search(r'(\d+)  ANALYSIS WARNINGS ARE NEGATIVE',a)[1]),cutbacks=int(re.search(r'(\d+)  CUTBACKS IN',a)[1]),first_positive=next((x['t'] for x in r if x['DAMAGET']>1e-8 and x['step']=='PT'),None)),open('results/'+k+'.json','w'),indent=2);o.close()



