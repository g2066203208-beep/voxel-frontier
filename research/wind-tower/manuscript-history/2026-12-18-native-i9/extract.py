from odbAccess import openOdb
from abaqusConstants import ON,INTEGRATION_POINT
from audit import *
import numpy as np,csv
sys.path.insert(0,str(o/'research/wind-tower/experiments/FLANGE_INNER_RING_20261217'))
from prepare import part,SH
from flange_section_postprocess import tensor,mises
F,C,T,B='FLANGE_SOLID-1','CSEG_31-1','SSEG_01-1','PT_36X15P2-1'
def fld(fr,n,k='S'):
 q=fr.fieldOutputs[k].getSubset(region=root.instances[n],position=INTEGRATION_POINT,readOnly=ON);ls=q.bulkDataBlocks;assert len(ls)==1;b=ls[0];el=np.array(b.elementLabels);ip=np.array(b.integrationPoints);ix=np.lexsort((ip,el));ids=np.column_stack((el,ip))[ix];assert np.array_equal(keys.setdefault(n,ids),ids);v=np.array(b.data,dtype=float)[ix];assert np.isfinite(v).all();return v*1e-6 if k=='S' else v.ravel()
def pk(key,ins,v):
 j=int(np.argmax(v));e,ip=keys[ins][j];row.update({key:float(v[j]),key+'_el':int(e),key+'_ip':int(ip)});return j
for tag in sys.argv[1:]:
 orig=tag.endswith('0') and tag in ['W100','C100'];p=files[tag[0]] if orig else P(tag)/'run.inp';f=p.with_suffix('.odb');assert 'COMPLETED SUCCESSFULLY' in f.with_suffix('.sta').read_text();keys={};rows=[];out=P('data');out.mkdir(exist_ok=True)
 model=part(p.read_text(),'FLANGE_SOLID');xyz=(SH@np.array([[model['nodes'][n]+model['tr'] for n in model['elements'][i]] for i in range(1,6913)])).reshape(-1,3);rad=np.hypot(xyz[:,0],xyz[:,2]);db=openOdb(path=str(f.resolve()),readOnly=True);root=db.rootAssembly;g=db.steps['Gravity'].frames[-1];dyn=db.steps[list(db.steps.keys())[-1]];end=dyn.frames[-1].frameValue;assert g.frameValue==db.steps['PT_BALANCE'].frames[-1].frameValue==1 and abs(end-(600 if orig else json.loads(p.with_name('source.json').read_text())['duration']))<1e-4
 stat={n:fld(g,n) for n in (F,C,T,B)};assert np.array_equal(keys[F],np.column_stack((np.repeat(np.arange(1,6913),8),np.tile(np.arange(1,9),6912))));assert len(stat[B])==36
 cap=110 if orig else end+.0001;top=root.instances['SSEG_04-1'].nodeSets['FACE_TOP'];assert all(abs(n.coordinates[1]-158)<.001 for n in top.nodes)
 for j,fr in enumerate(dyn.frames):
  if fr.frameValue>cap:break
  row=dict(t=fr.frameValue);s={n:stat[n]+fld(fr,n) for n in stat};v=mises(s[F]);ix=pk('flange',F,v);row.update(r=rad[ix],Y=xyz[ix,1],at6082_6=v[6081*8+5],at6114_6=v[6113*8+5],at6734_7=v[6733*8+6]);row.update(zip(['S11','S22','S33','S12','S13','S23'],s[F][ix]))
  for zone,mask in [('inner',rad<=2.15),('anchor',abs(rad-1.75)<=.05),('outer',rad>=2.35)]:pk(zone,F,np.where(mask,v,-1))
  pk('steel',T,mises(s[T]));ev=np.linalg.eigvalsh(tensor(s[C]));pk('P1',C,ev[:,2]);pk('minusP3',C,-ev[:,0]);pk('PT',B,s[B][:,0]);pk('deltaPT',B,s[B][:,0]-stat[B][:,0]);row.update({'PT%d'%n:x for n,x in zip(keys[B][:,0],s[B][:,0])});u=np.mean([a.data for a in fr.fieldOutputs['U'].getSubset(region=top).values],axis=0);row.update(U1=u[0],U3=u[2],U13=np.hypot(u[0],u[2]));rows.append(row)
 with (out/(tag+'.csv')).open('w',newline='') as dst:w=csv.DictWriter(dst,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 meta=dict(inp=sha(p),odb=sha(f),frames=len(dyn.frames),step=dyn.name,end=end,used=len(rows),sum_PT_MN=float(stat[B][:,0].sum()*.00112),static_PEEQ=float(max(fld(g,F,'PEEQ'))),fields=list(fr.fieldOutputs.keys()),freq=[z.frequency for z in list(db.steps['MODAL_30'].frames)[1:]],peak={k:[float(x[k]) for x in [max(rows,key=lambda a:a[k])]]+[max(rows,key=lambda a:a[k])['t']] for k in ('flange','inner','anchor','outer','steel','P1','minusP3','PT','deltaPT','U13')});(out/(tag+'.json')).write_text(json.dumps(meta,indent=2));print(tag,meta['peak'],flush=True);db.close()
