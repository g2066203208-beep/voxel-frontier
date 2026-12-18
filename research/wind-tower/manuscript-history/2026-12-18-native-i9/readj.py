from odbAccess import openOdb
from audit import *
import csv,numpy as np
for k in ['J03','J05']:
 p=P(k)/'run.odb';db=openOdb(path=str(p.resolve()),readOnly=True);rows=[]
 for step in db.steps.values():
  fr=step.frames[-1];assert fr.frameValue==1;r=dict(step=step.name)
  for key,q in fr.fieldOutputs.items():
   var=key.split()[0]
   if var in ['PEEQ','PEEQT','DAMAGET','DAMAGEC','CPRESS','COPEN','CSLIP1','CSLIP2']:
    if var=='COPEN':r['minGap']=min(x.data for x in q.values)
    if var in ['DAMAGET','DAMAGEC']:
     b=db.steps['Gravity'].frames[-1].fieldOutputs[key];ix=lambda x:(x.instance.name,x.elementLabel,x.integrationPoint);vv={ix(x):float(x.data) for x in b.values};x=max(q.values,key=lambda a:a.data-vv[ix(a)]);r[var+'_sameIPinc']=float(x.data)-vv[ix(x)];r[var+'_incrementID']=str(ix(x))
    z=max(q.values,key=lambda a:a.data if var=='COPEN' else abs(a.data));r[var]=float(z.data);r[var+'_id']=z.instance.name+'/'+str(z.elementLabel or z.nodeLabel)+'/'+str(z.integrationPoint)
  for reg in step.historyRegions.values():
   for key,v in reg.historyOutputs.items():r[key.split()[0]]=v.data[-1][1]
  rows.append(r)
 with open('data/'+k+'.csv','w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
 db.close()
