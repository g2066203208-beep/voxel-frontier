from odbAccess import openOdb
from abaqusConstants import INTEGRATION_POINT,ON
import sys,csv,json,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from prepare import part,SH
from flange_section_postprocess import decompose,mises,tensor
out=Path('research/wind-tower/manuscript-history/2026-12-17-inner-ring-study/EQ04_native');out.mkdir(exist_ok=True)
F,C,T,P='FLANGE_SOLID-1','CSEG_31-1','SSEG_01-1','PT_36X15P2-1'
def save(name,rows):
 with (out/(str(t)+'_'+name+'.csv')).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def get(fr,ins,k='S'):
 q=fr.fieldOutputs[k].getSubset(region=db.rootAssembly.instances[ins],position=INTEGRATION_POINT,readOnly=ON)
 blocks=q.bulkDataBlocks;assert len(blocks)==1;v=blocks[0];d=np.array(v.data,dtype=float);el=np.array(v.elementLabels);ip=np.array(v.integrationPoints);order=np.lexsort((ip,el));idx=np.column_stack([el,ip])[order];assert np.array_equal(idx,keys.setdefault(ins,idx));assert np.isfinite(d).all()
 return d[order]*1e-6 if k=='S' else d[order].ravel()
def peak(row,key,ins,v):
 i=int(v.argmax());e,ip=keys[ins][i];row.update({key:float(v[i]),key+'_el':int(e),key+'_ip':int(ip)});return i
for t in map(int,sys.argv[2:]):
 file=Path(sys.argv[1]) if t==100 else Path('native/R%d/run.odb'%t);assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in file.with_suffix('.sta').read_text(errors='ignore')
 model=Path('baseline_source/R57_EQ04.inp') if t==100 else next(Path('prepared_candidates').glob('IR%d_*.inp'%t));m=part(model.read_text(),'FLANGE_SOLID');el=m['elements'];nodes=m['nodes'];coords=np.array([[nodes[n]+m['tr'] for n in el[i]] for i in range(1,6913)]);xyz=(SH@coords).reshape(-1,3);radius=np.hypot(xyz[:,0],xyz[:,2]);idx=(6082-1)*8+5;outer=(6734-1)*8+6
 db=openOdb(path=str(file.resolve()),readOnly=True);keys={};rows=[];pts=[];pr=[];pt=[];pe=[];meta={}
 try:
  ptf=db.steps['PT_BALANCE'].frames[-1];gf=db.steps['Gravity'].frames[-1];modes=db.steps['MODAL_30'];dyn=db.steps['R4_EQ04_ONLY'];assert ptf.frameValue==gf.frameValue==1 and abs(dyn.frames[-1].frameValue-79.995)<1e-5 and len(dyn.frames)==81
  meta.update(odb=file.name,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),duration=float(dyn.frames[-1].frameValue),frames=len(dyn.frames),frequencies_Hz=[float(f.frequency) for f in list(modes.frames)[1:]],dynamic_peeq='PEEQ' in dyn.frames[-1].fieldOutputs.keys());assert not meta['dynamic_peeq']
  for role,fr in [('PT',ptf),('Gravity',gf)]:
   stress=get(fr,P)[:,0];assert len(stress)==36
   for i,x in enumerate(stress):pt.append(dict(step=role,element=int(keys[P][i,0]),S11_MPa=x,N_kN=x*1.12))
   p=get(fr,F,'PEEQ');z=dict(step=role,sum_PT_MN=stress.sum()*.00112,PEEQ_6734_7=p[outer],PEEQ_6082_6=p[idx],yielded_ips=int((p>0).sum()));peak(z,'PEEQ_all',F,p);peak(z,'PEEQ_r2350plus',F,np.where(radius>=2.35,p,-1));pe.append(z)
  save('PT',pt);save('plastic',pe);base={ins:get(gf,ins) for ins in (F,T,C)};assert np.array_equal(keys[F],np.column_stack([np.repeat(np.arange(1,6913),8),np.tile(np.arange(1,9),6912)]))
  for j in [-1]+([28] if t==100 else list(range(len(dyn.frames)))):
   fr=gf if j<0 else dyn.frames[j];row=dict(frame=j,time_s=float(fr.frameValue));total={i:base[i] if j<0 else base[i]+get(fr,i) for i in (F,C,T)};s=total[F];vm=mises(s);k=peak(row,'flange_MPa',F,vm);row.update(radius_m=radius[k],at6082_IP6=vm[idx],at6734_IP7=vm[outer]);peak(row,'steel_MPa',T,mises(total[T]));pc=np.linalg.eigvalsh(tensor(total[C]));peak(row,'concrete_P1_MPa',C,pc[:,2]);peak(row,'concrete_minusP3_MPa',C,-pc[:,0]);rows.append(row)
   if j in (-1,28):
    for e in (1474,3778,6082,6734,6756):
     for ip in range(1,9):
      ii=8*(e-1)+ip-1;pts.append(dict(frame=j,element=e,ip=ip,r_m=radius[ii],Y_m=xyz[ii,1],Mises_MPa=vm[ii],**dict(zip(['S11','S22','S33','S12','S13','S23'],s[ii]))))
    for line in range(4):
     ii=[(e-1)*8+line+add for e in (1474,3778,6082) for add in (0,4)];x,_,z=xyz[ii[0]];r=np.hypot(x,z);a=x/r;b=z/r;Q=[[a,0,b],[b,0,-a],[0,1,0]];y=xyz[ii,1];w=np.repeat(np.diff(y.reshape(3,2),axis=1).ravel()*np.sqrt(3)/2,2);lo=y[0]-w[0]*(1-1/np.sqrt(3));hi=y[-1]+w[-1]*(1-1/np.sqrt(3));d=decompose(s[ii],y,w,lo,hi,Q);pr.append(dict(frame=j,track=line+1,radius_m=r,thickness_mm=1000*(hi-lo),**{name+'_'+v:d[name][q] for name in ['membrane','bending_top','sampled_residual_abs_peak'] for q,v in enumerate(['rr','tt','yy','rt','ry','ty'])}))
  save('response',rows);save('selected',pts);save('projection',pr);(out/(str(t)+'_receipt.json')).write_text(json.dumps(meta,indent=2));print(t,pe,max(rows[1:],key=lambda r:r['flange_MPa']),flush=True)
 finally:db.close()

