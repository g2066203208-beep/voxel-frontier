"""Restore the 90-mode total stresses for matched W25D07 positions and times.
The comparison uses native GU samples (not the convolution estimates).
The scalar is a difference of invariants after adding each equilibrium tensor.
"""
from search90 import *
from sections90 import stress_positions
import sys,math
dest=P('solver_images/alterations');dest.mkdir(exist_ok=True,parents=True)
def readout(c):
 p=P(c)/'run.odb'
 assert not p.with_suffix('.lck').exists()
 d,g,reg,S=fields(c)
 proof=js(d/'receipt.json')
 assert p.stat().st_size==proof['odb_bytes']
 assert js(c+'_quality.json')['ok']
 model=js('solver_images/'+c+'_W25D07.json')
 sel={r['quantity']:r for r in model if r['field']=='peak'}
 assert set(sel)=={'S','Ct','Fi','Fo'}
 assert set(r['odb_sha256']for r in model)=={proof['odb_sha256']}
 pos,_=stress_positions(c,g)
 gu=history(d,'W25D07','GU')
 assert gu.shape==(90,23980)
 return c,g,reg,S,sel,gu,pos
def val(a,t,comp):
 c,g,reg,S,sel,gu,pos=a
 m=sel[comp];k=m['part'];j=sliceidx(reg,k)
 base=g['Gravity'][j].astype(float)*1e-6
 q=gu[:,t].astype(float)
 delta=(q@S[:,j,:].astype(float).reshape(90,-1)).reshape(-1,6)*1e-6
 y=measure(base+delta,int(comp=='Ct'))
 assert np.isfinite(y).all()
 region=np.arange(len(y))
 if k=='F':
  xy=g['F_x'][g['F_e']].mean(1)
  idx=np.repeat(np.hypot(xy[:,0],xy[:,2])>=2.35,8)
  region=region[idx if comp=='Fo' else ~idx]
 if t==m['tick']:
  assert abs(y[region].max()-m['value_MPa'])<2e-6
  assert abs(y[m['ip0']]-m['value_MPa'])<2e-6
 return y,region
def compare(ref,alt):
 c,g,reg,S,sel,gu,pos=ref
 name=alt[0];target=alt[4];out=[]
 for comp in ('S','Ct','Fi','Fo'):
  q=sel[comp];t=q['tick'];k=q['part'];ni=reg[k]['nip']
  assert np.array_equal(g[k+'_e'],alt[1][k+'_e'])and ni==alt[2][k]['nip']
  if k=='F':assert np.array_equal(g[k+'_x'],alt[1][k+'_x'])
  np.testing.assert_allclose(pos[k][:,1],alt[-1][k][:,1],atol=1e-5,rtol=0)
  x,region=val(ref,t,comp);y,j=val(alt,t,comp)
  assert np.array_equal(region,j)
  dy=y-x;imax=int(region[dy[region].argmax()]);imin=int(region[dy[region].argmin()]);idx=q['ip0']
  peak_at=int(region[y[region].argmax()])
  xt=target[comp];pt=xt['ip0']
  assert y[peak_at]<xt['value_MPa']+3e-6
  v,k2=val(alt,xt['tick'],comp);assert abs(v[pt]-xt['value_MPa'])<2e-6
  ix=sorted({idx,imax,imin,peak_at,pt})
  checks=[]
  for r in ix:
   a,b,w=pos[k][r];checks.append(dict(element=r//ni+1,ip=r%ni+1,axial_y=float(b),radius_m=math.hypot(a,w),azimuth_deg=math.degrees(math.atan2(w,a))%360,original=float(x[r]),modified=float(y[r]),difference=float(dy[r])))
  stem='W25D07_'+name+'_minus_original_'+comp
  fn=dest/(stem+'.csv')
  with fn.open('w',encoding='utf-8',newline='')as f:
   w=csv.writer(f,lineterminator='\n');w.writerow(['element','ip','original_MPa','altered_MPa','difference_MPa'])
   w.writerows((int(p//ni+1),int(p%ni+1),x[p],y[p],dy[p])for p in region)
  row=dict(reference=c,design=name,component=comp,record='W25D07',instance=q['instance'],time_s=t*.005,original_peak=float(x[idx]),same_label=float(y[idx]),
   same_time_max=float(y[peak_at]),time_of_new_peak_s=xt['time_s'],independent_peak=xt['value_MPa'],delta_fixed=float(dy[idx]),difference_of_peaks=float(xt['value_MPa']-x[idx]),
   delta_min=float(dy[imin]),delta_max=float(dy[imax]),original_position=q['position_m'],original_element=q['element'],original_ip=q['ip'],
   odb_base=q['odb_sha256'],odb_altered=xt['odb_sha256'],point_checks=checks,stem=stem,nip=ni,points=int(len(region)),csv_sha256=filehash(fn))
  print(name,comp,*[round(row[x],5) for x in ['time_s','delta_fixed','difference_of_peaks','delta_min','delta_max']])
  out.append(row)
 dump(dest/(name+'_comparison.json'),out)
if __name__=='__main__':
 base=readout('AW90')
 for c in sys.argv[1:]:compare(base,readout(c))
