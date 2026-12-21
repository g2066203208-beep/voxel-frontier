"""Audit local fields, displacements, bending resultants and tie sensitivity. Python with NumPy."""
from pathlib import Path
import numpy as np,csv,sys,json,hashlib
h=Path(__file__).resolve().parent
sys.path.insert(0,str(h.parent/'sections'))
import section
def write(f,rows):
 with (h/f).open('w',encoding='utf8',newline='')as fp:
  w=csv.DictWriter(fp,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def vm(v):
 a,b,c,d,e,f=v.T
 return np.sqrt(((a-b)**2+(b-c)**2+(c-a)**2)*.5+3*(d*d+e*e+f*f))
def end(c,key):
 meta=json.loads((c/'frames.json').read_bytes())
 with np.load(c/'boundary.npz')as z:
  return np.concatenate([z[key+str(len(meta['frames'][key])-1)+q]for q in 'CS'],axis=0)
def fields(c,key,cut):
 with np.load(c/'fields.npz')as z:
  data={p:z[key+'S'+p].astype('f8')*1e-6 for p in 'CSTF'}
  data['T']=data['T'][:,0:1]
  peeq=z[key+'PEEQF'][:,0].copy()
 comp=section.integrate(cut,{i:x[None,:,:] for i,x in data.items()if i!='F'})
 cc=data['C'];ev=np.linalg.eigvalsh(cc[:,[[0,3,4],[3,1,5],[4,5,2]]])[:,2]
 result=dict(inner137_MPa=cc[136,1],outer138_MPa=cc[137,1],C_S1_max_MPa=ev.max(),C_site=int(ev.argmax())+1,
    PT_MN=comp['T'][0,1],CT_MNm=np.hypot(*comp['CT'][0,[3,5]]),S_MNm=np.hypot(*comp['S'][0,[3,5]]),
    F_VM_MPa=vm(data['F']).max(),F_PEEQ_max=peeq.max(),F_PEEQ_gt_1em8=int((peeq>1.e-8).sum()))
 return result,data,peeq
def main(w):
 summary=[];checks=[];angles=[];audit=[]
 for mm,parent in [('100','A'),('120','A120')]:
  cut,geo=section.geometry(h.parent/f'interface17/joint_{mm}.inp')
  assert len(cut['C'][2])==96
  for k in 'PG':
   found={}
   for tag in (parent,'B'+mm,'R'+mm):
    c=w/tag
    if not (c/'fields.npz').is_file():continue
    result,data,peeq=fields(c,k,cut);found[tag]=result,data,peeq
    rec=dict(mm=mm,case=tag,step=k,**result)
    summary.append(rec)
    print(tag,k,*(round(float(v),6)for v in list(result.values())[:10]))
    if tag==parent:continue
    ref,orig,eq=found[parent]
    dd=float(np.max(abs(end(c,k).astype(float)-end(w/parent,k).astype(float))))
    assert dd<1e-7,dd
    for base in ([parent] if tag.startswith('B') else [parent,'B'+mm]):
     ref,orig,eq=found[base]
     d=dict(mm=mm,case=tag,reference=base,step=k,U_cut_max_abs_m=dd)
     for name in 'CSTF':
      diff=data[name]-orig[name]
      d[name+'_max_abs_MPa']=abs(diff).max()
      d[name+'_norm_diff_pct']=np.linalg.norm(diff)/np.linalg.norm(orig[name])*100
     d['F_PEEQ_max_abs']=abs(peeq.astype(float)-eq.astype(float)).max()
     for item in result:
      if item!='C_site':d['delta_'+item]=result[item]-ref[item]
     checks.append(d)
    for ix in cut['C'][2]:
     angles.append(dict(mm=mm,case=tag,step=k,element=ix+1,parent_S22_MPa=found[parent][1]['C'][ix,1],local_S22_MPa=data['C'][ix,1]))
 if checks:write('checks.csv',checks);write('ring.csv',angles)
 write('equilibria.csv',summary)
if __name__=='__main__':main(Path(sys.argv[1]) if len(sys.argv)>1 else h)
