"""Check paired total stress scalar tables against Abaqus Viewer and independent
whole-region native peak tables. No solver call. Use check_delta.py S90 B90."""
from pathlib import Path as P
import sys,csv,hashlib,json,numpy as np
from pack90 import archive,j,sha
base=P('solver_images')/'alterations'
def audit(c):
 A=base/(c+'_comparison.json');B=base/(c+'_viewer.json');files=[A,B]
 old={v['quantity']:v for v in j('solver_images/AW90_W25D07.json')if v['field']=='peak'}
 new={v['quantity']:v for v in j('solver_images/'+c+'_W25D07.json')if v['field']=='peak'}
 vv={v['region']:v for v in j(B)}
 assert len(vv)==4
 out=[]
 for q in j(A):
  k=q['component'];v=vv[k];fn=base/(q['stem']+'.csv');png=base/v['image']
  assert q['odb_base']==old[k]['odb_sha256'] and q['odb_altered']==new[k]['odb_sha256']
  assert v['csv_sha256']==q['csv_sha256']==sha(fn)and v['png_sha256']==sha(png)
  assert v['readback_max_abs_MPa']<1.e-5
  el,ip,s,t,d=np.loadtxt(fn,delimiter=',',skiprows=1).T
  assert len(d)==v['points']==q['points']
  np.testing.assert_allclose(t-s,d,atol=1.e-10,rtol=0)
  r=np.argmax(s);ix=old[k]
  assert abs(s[r]-ix['value_MPa'])<1.e-6 and el[r]==ix['element'] and ip[r]==ix['ip']
  assert abs(t.max()-q['same_time_max'])<1.e-6
  assert abs(d[r]-q['delta_fixed'])<1.e-6
  assert abs(q['independent_peak']-new[k]['value_MPa'])<1.e-6
  assert t.max()<new[k]['value_MPa']+3.e-6
  assert abs(d.min()-q['delta_min'])<1e-8 and abs(d.max()-q['delta_max'])<1e-8
  assert max(abs(d.min()),abs(d.max()))<v['limit']
  out.append(dict(design=c,region=k,n=len(d),original_second=ix['time_s'],label=int(el[r]),ip=int(ip[r]),
   peak0=s[r],modified_same=t[r],difference_at_original=d[r],modified_peak=new[k]['value_MPa'],new_second=new[k]['time_s'],
   difference_peaks=new[k]['value_MPa']-s[r],change_min=d.min(),change_max=d.max(),positive=int((d>.0001).sum()),negative=int((d<-.0001).sum()),
   viewer_max_error_MPa=v['readback_max_abs_MPa'],image=v['image']))
  files.extend([fn,png])
 assert sum(v['n']for v in out)==112512
 return files,out
if __name__=='__main__':
 codes=sys.argv[1:]
 allfiles=[];total=[]
 for c in codes:
  f,r=audit(c);allfiles+=f;total+=r
 a='maps_'+'_'.join(codes);t=base/(a+'.csv')
 with t.open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.DictWriter(f,total[0].keys(),lineterminator='\n');w.writeheader();w.writerows(total)
 print('points',sum(r['n']for r in total),'worst readback',max(r['viewer_max_error_MPa']for r in total))
 archive(a+'.zip',allfiles+[t],False)
