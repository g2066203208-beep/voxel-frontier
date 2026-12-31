"""Retrieve the twelve Gauss points through the controlling outer flange column.
Coordinates refer to the model part coordinates plus 112 m. No surface extrapolation."""
from mechanics import *
def calc(root):
 data=[]
 for tag in ['G324_W','G324_E','G324_WE','G624_WE','G648_WE','C96_WE']:
  a,b,path=get_pair(root,tag)
  w,p=plate(a,path);i=254 if tag.endswith('_E') else 237
  mask=zones(a)['outer']
  va,vb=[vm(sigma(m,'F',i))for m in [a,b]]
  j=mask[va[mask].argmax()]
  assert j==mask[vb[mask].argmax()]
  col=np.flatnonzero(np.hypot(p[:,0]-p[j,0],p[:,2]-p[j,2])<1e-5)
  col=col[np.argsort(p[col,1])]
  assert len(col)==(6 if tag.startswith('G324')else 12)
  assert len(set(col)-set(mask))==0
  err=np.max(np.abs(np.diff(np.r_[p[col,1][::2],p[col[0],1]+.1])-.2/len(col)))
  assert err<1e-6
  for q in col:
   data.append(dict(case=tag,frame=i,time_s=i*.25,element=q//8+1,ip=q%8+1,original_peak=int(q==j),
    height_mm=(p[q,1]-112.)*1000,r_m=np.hypot(p[q,0],p[q,2]),azimuth_deg=np.degrees(np.arctan2(p[q,2],p[q,0]))%360,
    A=va[q],B=vb[q],delta_MPa=vb[q]-va[q],weight_m3=w[q]))
 csvout('thickness_check',data)
 z=pd.DataFrame(data)
 for name,v in z.groupby('case'):
  if len(v)==12:
   assert (v.iloc[:6].delta_MPa<0).all() and (v.iloc[6:11].delta_MPa>0).all() and v.iloc[-1].delta_MPa<0
  print(name,len(v),np.round(v.delta_MPa.to_numpy(),4))
if __name__=='__main__':calc(P('..').resolve())
