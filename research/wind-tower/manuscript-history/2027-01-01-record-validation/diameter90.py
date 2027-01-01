"""Opposed-point stress contrast at the same time.
No FE input or stress field is modified.  Azimuth measured +X towards +Z.
Quantities in MPa. The requested comparison is at the global peak of the
original mesh within each pair, or at a common reference instant on request.
"""
from effect90 import dot
from sections90 import *
from turn90 import contribution
from scipy.spatial import cKDTree

def shell(c):
 d,g,z,S=fields(c)
 _,p,geo=plate(c,g)
 ids=np.flatnonzero(np.repeat(np.linalg.norm(geo.mean(1)[:,[0,2]],axis=1)>=2.35,8))
 assert len(ids)==20736
 xyz=p[ids]
 er,opp=cKDTree(xyz).query(xyz*np.array([-1,1,-1]))
 assert er.max()<1.e-6 and np.all(opp[opp]==np.arange(len(ids)))
 az=np.degrees(np.arctan2(xyz[:,2],xyz[:,0]))%360
 sl=sliceidx(z,'F')
 def solve(key,t):
  q=conv(d,record(key))[:,int(round(t/.005))]
  # Double precision superposition from single precision modal fields in Pa.
  ba=g['Gravity'][sl][ids].astype(float)*1.e-6
  da=np.einsum('i,ijk->jk',q,S[:,sl][:,ids,:].astype(float))*1.e-6
  return ba,da
 return solve,ids,xyz,opp,az,g['PT_BALANCE'][sl][ids].astype(float)*1.e-6,g['Gravity_PEEQ_F'].reshape(-1)[ids]

def facts(x,y):
 G,D,V=vm(x),vm(y),vm(x+y)
 C=2*dot(x,y)
 assert np.max(abs(G**2+D**2+C-V**2))<2.e-8
 return G,D,C,V

def pair(b,m,tag,targets):
 solve,ids,x,opp,az,pt,pe=shell(b)
 solve2,ids2,x2,opp2,az2,pt2,pe2=shell(m)
 for u,v in zip((ids,x,opp,az),(ids2,x2,opp2,az2)):assert np.array_equal(u,v)
 phi=np.round(az,3)
 rows=[];points=[];line=[];explain=[]
 group=np.unique(phi)
 assert len(group)==432
 sort=np.argsort(phi).reshape(432,48)
 assert np.max(abs(phi[sort]-group[:,None]))==0
 for k,t in targets:
  g,d=solve(k,t);h,e=solve2(k,t)
  A=facts(g,d);B=facts(h,e)
  a=A[3].argmax();o=opp[a];r=B[3].argmax()
  key=dict(case=k,t_s=t,original=b,modified=m)
  c0=[]
  for kind,i in [('reference',a),('opposite',o)]:
   u,w=x[i,[0,2]]/np.linalg.norm(x[i,[0,2]])
   basis=np.array([[u,0,w],[0,1,0],[-w,0,u]])
   terms=contribution(g[i],h[i],d[i],e[i],basis)
   pt_terms=contribution(pt[i],pt2[i],d[i]+(g[i]-pt[i]),e[i]+(h[i]-pt2[i]),basis)
   change_pt=pt_terms['change_G']
   for tag0 in ('rr','yy','tt','ry','rt','yt'):
    terms['pt_'+tag0]=pt_terms['eq_'+tag0]
    terms['ref_pt_'+tag0]=pt_terms['base_G_'+tag0]
    terms['alternate_pt_'+tag0]=pt_terms['mod_G_'+tag0]
   terms.update(change_tension=change_pt,change_gravity_after_tension=terms['change_G']-change_pt,
      original_peeq=float(pe[i]),modified_peeq=float(pe2[i]))
   assert abs(terms['change_G']+terms['change_D']-B[3][i]+A[3][i])<1.e-9
   c0.append(terms)
   explain.append(dict(**key,point=kind,angle=az[i],diff=B[3][i]-A[3][i],**terms))
  delta={name:c0[0][name]-c0[1][name]for name in c0[0]}
  dg=(B[3][a]-B[3][o])-(A[3][a]-A[3][o])
  assert abs(delta['change_G']+delta['change_D']-dg)<1.e-7
  explain.append(dict(**key,point='contrast',angle='',diff=dg,**delta))
  for case,(G,D,C,V) in [(b,A),(m,B)]:
   M=V[a]+V[o]
   eq,dyn,cross=(G[a]**2-G[o]**2)/M,(D[a]**2-D[o]**2)/M,(C[a]-C[o])/M
   assert abs(eq+dyn+cross-V[a]+V[o])<1.e-9
   leader=V.argmax()
   rows.append(dict(**key,model=case,first=az[a],second=az[o],reference_MPa=V[a],opposite_MPa=V[o],
    gap_MPa=V[a]-V[o],equilibrium_part=eq,dynamic_part=dyn,alignment_part=cross,
    leader_deg=az[leader],peak_at_t=V[leader],opposite_leads=int(leader==o)))
   u=sort[np.arange(len(group)),V[sort].argmax(1)]
   for typ,ii in [('reference',a),('opposite',o),('new_control',r)]:
    j=ids[ii];points.append(dict(**key,model=case,point=typ,angle=az[ii],element=j//8+1,ip=j%8+1,
      radius=np.linalg.norm(x[ii,[0,2]]),y=x[ii,1],G=G[ii],D=D[ii],twice_dot=C[ii],total=V[ii]))
   for j in u:
    line.append(dict(**key,model=case,angle=az[j],total=V[j],element=ids[j]//8+1,ip=ids[j]%8+1,same_point_change=B[3][j]-A[3][j]))
  print(k,t,round(az[a],4),round(az[r],4),[round(v,5)for v in (rows[-2]['gap_MPa'],rows[-1]['gap_MPa'])])
 for name,group in [('gap',rows),('points',points),('angle',line),('explain',explain)]:csvout(tag+'_'+name+'.csv',group)

def run(b,m,tag):
 base=readcsv(b+'_mesh_check.csv')
 pairs=[('8'+r['record'],float(r['Fo_s']))for r in base]
 assert len(pairs)==21
 pair(b,m,tag,pairs)
if __name__=='__main__':run(*sys.argv[1:])
