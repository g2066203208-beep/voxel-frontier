"""Where does the difference between the peak principal stress and the
largest half-wall sector average of S22 enter? Each term uses a signed value.
No fitting. Same 21 input records as mesh90.py. Parent height 0.70 m.
"""
from mesh90 import *
from response import history
from sections90 import fun
def coordinates(d,ev,t):
 # Direct summation at one sample, independent of the FFT output used in the search.
 h=int(round(t/.005))
 v=record('8'+ev)
 assert h>=0 and h<len(v) and abs(h*.005-t)<1e-7
 a=np.zeros(90)
 for n,k in enumerate(['PX','PZ']):
  b=history(d,k,'GU')[:,1:h+2]
  a+=b.astype(float) @ np.ascontiguousarray(v[h::-1,n],dtype=float)/100.
 return a
def get(c):
 assert js(c+'_quality.json')['ok']
 d,g,ns,S=fields(c);K,x,ix,det=mesh_modal(c)
 ip=ns['C31']['nip'];sa,sb=from_modal(S,g,ns,'C31')
 pt=g['PT_BALANCE'][sliceidx(ns,'C31'),1].astype(float)*1.e-6
 op,base,group=averaged(c,ip,len(ix),x,ix,det,sa,sb)
 pos=midpoints(x[ix])[1] if ip==1 else (fun@x[ix]).reshape(-1,3)
 vol=det.sum(1) if ip==1 else det.ravel()
 block=ip*len(ix)//384
 assert block in (1,4,32)
 peaks=readcsv(c+'_mesh_check.csv');assert len(peaks)==21
 out=[];points=[]
 for a in peaks:
  k=a['record'];t=float(a['Ct_s']);i=(int(a['Ct_element'])-1)*ip+int(a['Ct_ip'])-1
  j=i//block;arr=np.arange(j*block,(j+1)*block);ptin=bool(j+1 in group)
  z=coordinates(d,k,t)
  weights=vol[arr]/vol[arr].sum()
  s0=sb[arr];u=np.einsum('ijk,k->ij',sa[arr],z);s=s0+u
  full=s[:,[0,3,4,3,1,5,4,5,2]].reshape(-1,3,3)
  major=np.linalg.eigvalsh(full)[:,-1]
  h=i-j*block;peak=major[h]
  assert abs(float(a['Ct'])-peak)<1.e-5 and max(major)-peak<1.e-6
  mean=weights@s[:,1]
  if ptin:
   b=int(np.flatnonzero(group==j+1)[0])
   assert abs(mean-base[b]-op[b]@z)<1.e-5
  cross=np.max(op@z+base);aval=float(a['C22avg'])
  assert aval-cross>-1.e-5
  if ptin:assert cross-mean>-1.e-5
  ratio=float(np.linalg.norm(pos[i,[0,2]]))
  tp=pt[i]-weights@pt[arr]
  grav=s0[h,1]-pt[i]-weights@(s0[:,1]-pt[arr])
  dyn=u[h,1]-weights@u[:,1]
  row=dict(model=c,record=k,form=a['form'],layers=int(a['layers']),t_s=t,block_ip=block,element=int(a['Ct_element']),ip=int(a['Ct_ip']),parent=j+1,
    top_outer=int(ptin),y=pos[i,1],radius=ratio,theta_deg=np.rad2deg(np.arctan2(pos[i,2],pos[i,0]))%360,
    principal=peak,axial=s[h,1],sector_at_peak=mean,sector_max_at_t=cross,sector_peak=aval,
    axis_term=peak-s[h,1],point_vs_sector=s[h,1]-mean,prestressing=tp,gravity=grav,dynamic=dyn,
    sector_difference=mean-cross,time_difference=cross-aval,gap=peak-aval)
  check=peak-aval-row['axis_term']-tp-grav-dyn-row['sector_difference']-row['time_difference']
  assert abs(check)<2e-8
  assert abs(tp+grav+dyn-row['point_vs_sector'])<2e-8
  out.append(row)
  for ni,ii in enumerate(arr):
   points.append(dict(model=c,record=k,t_s=t,parent=j+1,element=int(ii//ip+1),ip=int(ii%ip+1),peak=int(ii==i),weight=weights[ni],
    y=pos[ii,1],radius=np.linalg.norm(pos[ii,[0,2]]),theta_deg=np.rad2deg(np.arctan2(pos[ii,2],pos[ii,0]))%360,
    principal=major[ni],axial=s[ni,1],prestressing=pt[ii],gravity=s0[ni,1]-pt[ii],dynamic=u[ni,1]))
 csvout(c+'_point_terms.csv',out)
 csvout(c+'_parent_points.csv',points)
 print(c,'in top outer sectors',sum(r['top_outer']for r in out),len(out),'mean',*[round(np.mean([r[k]for r in out]),5)for k in ('gap','axis_term','prestressing','gravity','dynamic','sector_difference','time_difference')],flush=True)
if __name__=='__main__':
 for c in sys.argv[1:]:get(c)