"""Common time across three C31 meshes. The outer flange mesh is unchanged.
Write the difference in Mises fields on matched flange Gauss points in MPa.
The angle of the reference is recovered from the undisplaced FE geometry.
"""
from diameter90 import *
from pathlib import Path
import hashlib,math
dest=P('solver_images/grid')
dest.mkdir(exist_ok=True,parents=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def model(code,point):
 assert js(code+'_quality.json')['ok']
 a=js(code+'_extract/receipt.json')
 assert a['read_only']
 func,ids,x,opp,az,P0,PE=shell(code)
 G,D=func('8D07',62.995)
 z=point[code]
 chk=lambda r: ids.searchsorted(8*(int(r['element'])-1)+int(r['ip'])-1)
 ix=chk(z)
 assert ids[ix]==8*(13674-1)+5
 assert abs(float(z['first'])-vm(G[ix]+D[ix]))<1.e-5
 assert abs(float(z['opposite'])-vm(G[opp[ix]]+D[opp[ix]]))<1.e-5
 R=np.hypot(x[:,0],x[:,2]);u=x[:,0]/R;v=x[:,2]/R
 data={'total':vm(G+D),'initial':vm(P0),'dynamic':vm(D)}
 return ids,x,data,a['odb_sha256'],ix
def main():
 points={s['model']:s for s in readcsv('common_grid_states.csv')if s['record']=='D07'}
 frames=[]
 for name,a,b in [('parent','A90','B90'),('reduced','RA9','RB9'),('incompatible','IA9','IB9')]:
  ix,pos,base,h0,ref=model(a,points)
  ix2,pos2,fine,h1,ref1=model(b,points)
  assert np.array_equal(ix,ix2)and np.array_equal(pos,pos2)and ref==ref1
  for kind in ('total','initial','dynamic'):
   u,v=base[kind],fine[kind];delta=v-u
   stem='D07_'+kind+'_'+name
   file=dest/(stem+'.csv')
   with file.open('w',encoding='utf-8',newline='')as f:
    w=csv.writer(f,lineterminator='\n');w.writerow(['element','ip','original_MPa','altered_MPa','difference_MPa'])
    w.writerows((int(q//8+1),int(q%8+1),float(i),float(j),float(k))for q,i,j,k in zip(ix,u,v,delta))
   frames.append(dict(stem=stem,design='D07',base=a,modified=b,quantity=kind,component='Fo',nip=8,points=len(ix),
    instance='FLANGE_SOLID-1',original_position=pos[ref].tolist(),delta_min=float(delta.min()),delta_max=float(delta.max()),
    original_point_change=float(delta[ref]),time_s=0 if kind=='initial'else 62.995,original_sha256=h0,altered_sha256=h1,csv_sha256=sha(file)))
 for kind in ('total','initial','dynamic'):
  group=[r for r in frames if r['quantity']==kind]
  lim=max(max(-s['delta_min'],s['delta_max'])for s in group)
  spacing=.06 if lim<.6 else .30
  for row in group:row['limit']=round(math.ceil(lim/spacing)*spacing,5)
  print(kind,'raw max',round(lim,4),'scale',group[0]['limit'])
 dump(dest/'D07_comparison.json',frames)
if __name__=='__main__':main()