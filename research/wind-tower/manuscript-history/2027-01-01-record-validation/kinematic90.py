"""Explain the discrepancy between end-ring rotation change and integrated concrete M/EI.
Use unaltered finite element displacement and stress fields. All geometry in m.
A three-dimensional linear elastic C3D8R, nlgeom=NO, density and section unchanged.
Reference: Abaqus Theory, solid isoparametric quadrilaterals and hexahedra,
uniform strain formulation. Absolute output signs are preserved.
"""
import io,time,sys,itertools
from response import fields,sliceidx,np,js,P,csvout,dump,readcsv,filehash
from sections90 import der,midpoints
from flexure90 import arm,gross
from batch90 import definition,keys,Inputs
norm=np.linalg.norm
rel=lambda x,y:norm(x-y)/norm(y)
E=36500.;nu=.2
def modal(code):
 d,g,ns,S=fields(code)
 proof=js(code+'_modes/proof.json');od=P(code+'_modes')
 assert proof['odb_sha256']==js(d/'receipt.json')['odb_sha256'] and filehash(od/'nodes.npy')==proof['node_matrix_sha256']
 ii=0
 for instance,n in proof['blocks']:
  if instance=='CSEG_31-1':break
  ii+=n
 assert n==720 and instance=='CSEG_31-1'
 assert np.array_equal(np.load(od/'ids.npy')[ii:ii+n],np.arange(1,n+1))
 ua=np.load(od/'nodes.npy','r')[:,ii:ii+n].astype(float)
 # Read original part coordinates before ODB single-precision global coordinate storage.
 data=[];armed=0;inst=False;control=[];head=0
 with open(P(code)/'run.inp','rb')as f:
  for raw in f:
   s=raw.strip()
   if s==b'*Part, name=CSEG_31':armed=1
   elif s==b'*Node'and armed==1:armed=2
   elif armed==2:
    if s.startswith(b'*'):assert b'C3D8R' in s;armed=3
    else:data.append(s)
   if armed==3 and b'*Solid Section' in s:
    assert b'material=C65' in s;armed=4
   if s==b'*Instance, name=CSEG_31-1, part=CSEG_31':
    tr=np.fromstring(next(f).strip(),dtype=float,sep=',');assert len(tr)==3 and next(f).strip()==b'*End Instance';inst=True
   if s==b'*Material, name=C65':head=1
   elif s==b'*Elastic'and head==1:
    vals=np.fromstring(next(f).strip(),dtype=float,sep=',')
    assert abs(vals[0]/1e6-E)<1e-8 and abs(vals[1]-nu)<1e-9;head=2
   if s.startswith(b'*Step,'):
    control.append(s)
    if len(control)==3:break
 assert head==2 and inst and armed==4 and all(b'nlgeom=NO' in q for q in control)
 mat=np.loadtxt(io.BytesIO(b'\n'.join(data)),delimiter=',')
 assert np.array_equal(mat[:,0],np.arange(1,n+1))
 x=mat[:,1:]+tr
 assert abs(x-g['C31_x']).max()<1e-5
 ix=g['C31_e'];assert ix.shape==(384,8)
 xyz=x[ix];vl=ua[:,:,1]
 # Uniform strain over the isoparametric hexahedron. Average the gradient,
 # not the eight stresses. Verify all three normal components against modes.
 J=np.einsum('qaj,eak->eqkj',der,xyz)
 det=np.linalg.det(J);assert det.min()>0
 h=np.einsum('qaj,eqjk,eq->eak',der,np.linalg.inv(J),det)/det.sum(1)[:,None,None]
 assert abs(h.sum(1)).max()<1e-10
 assert abs(np.einsum('eak,eaj->ekj',xyz,h)-np.eye(3)).max()<1e-9
 eps=np.einsum('meak,eak->mek',ua[:,ix],h)
 sig=S[:,sliceidx(ns,'C31'),:3].astype(float)*1e-6
 strain=(sig*(1+nu)-nu*sig.sum(2,keepdims=True))/E
 chk=[rel(eps[:,:,a],strain[:,:,a])for a in range(3)]
 area,pos=midpoints(xyz)
 sec,area2,L=gross(xyz);assert abs(area2-area).max()<1e-10
 levels=np.unique(np.round(x[:,1],5))
 assert len(levels)==5
 ind=np.round(pos[:,1],4)
 low=np.array([0,3,7,4]);high=np.array([1,2,6,5])
 ring=np.zeros((5,3,90,2));face=np.zeros((5,90,2))
 QQ=np.array([[-1,-1],[1,-1],[1,1],[-1,1]],float);q=QQ/np.sqrt(3.)
 N=np.prod(1+q[:,None,:]*QQ[None,:,:],axis=2)*.25
 dn=np.stack([QQ[None,:,a]*(1+q[:,None,1-a]*QQ[None,:,1-a])*.25 for a in range(2)],axis=2)
 # θ is the least-squares slope wrt (−z,x). Separate rings and the whole
 # annular face. Face fit integrates the interpolated u_y over its actual area.
 for j,y in enumerate(levels):
  ids=np.flatnonzero(abs(x[:,1]-y)<1.e-5);rad=norm(x[ids][:,[0,2]],axis=1)
  assert len(ids)==144
  for iz,pick in enumerate(np.split(ids[np.argsort(rad)],3)):
   z=arm(x[pick]);assert np.ptp(norm(z,axis=1))<1e-5
   ring[j,iz]=np.linalg.lstsq(np.c_[np.ones(len(z)),z],vl[:,pick].T,rcond=None)[0][1:].T
  band=(levels[j-1]+y)/2 if j else (y+levels[1])/2
  pick=ix[abs(ind-band)<1e-4][:,high if j else low]
  assert len(pick)==96 and abs(x[pick,1]-y).max()<1e-5
  z=arm(x[pick]);P2=(N@z).reshape(-1,2);W=abs(np.linalg.det(np.einsum('qaj,eak->eqjk',dn,z))).ravel()
  V=np.einsum('qa,mea->meq',N,vl[:,pick]).reshape(90,-1)
  D=np.c_[np.ones(len(P2)),P2]
  face[j]=np.linalg.solve(D.T@(D*W[:,None]),D.T@(V.T*W[:,None]))[1:].T
 slopes=np.diff(ring,axis=0);faces=np.diff(face,axis=0)
 assert rel(slopes[:,2].sum(0),g['R'][:,61]-g['R'][:,60])<2e-5
 K=[];verify=[];incl=slopes[:,2]
 for j in range(4):
  y=(levels[j+1]+levels[j])/2
  b=abs(ind-y)<1e-4
  H=(area[b,None]*arm(pos[b]))@np.linalg.inv(L[b].sum(0))*(levels[j+1]-levels[j])
  gross_term=sig[:,b,1]@H/E
  lateral=-nu*(sig[:,b,0]+sig[:,b,2])@H/E
  axial=eps[:,b,1]@H
  # Difference between projected strain integral and annular-face fit includes
  # taper and quadrature. Do not label this residual as any one mechanism.
  K.append([incl[j],slopes[j,1],slopes[j,0],faces[j],gross_term,lateral,axial,faces[j]-axial,incl[j]-faces[j],axial-gross_term-lateral])
  verify.append(dict(level=j+1,h=float(y),U_Eyy_rel=float(rel(axial,gross_term+lateral))))
 K=np.array(K)
 row=dict(case=code,uniform_normal_component_relative_L2=chk,ring_outer_vs_archived=rel(incl.sum(0),g['R'][:,61]-g['R'][:,60]),levels=verify,
     eps_equilibrium_rel=rel(K[:,6],K[:,4]+K[:,5]),delta_field_rel=rel(K[:,0],K[:,4]+K[:,5]+K[:,7]+K[:,8]+K[:,9]))
 print(row,flush=True)
 assert max(chk)<1e-4 and row['eps_equilibrium_rel']<1e-4 and row['delta_field_rel']<1e-10
 dump(code+'_kinematic_check.json',row)
 return K

def evaluate(c,gps):
 K=modal(c)
 ops=np.load(c+'_operators.npz')
 MF=ops['M'][:,146,1:]
 M=K.sum(0)
 label=['outer','middle','inner','area','beam','lateral','eps','fit_gap','surface_gap','numerical']
 A=np.ascontiguousarray(np.vstack([MF.T,M.transpose(0,2,1).reshape(-1,90)]))
 pool=Inputs([c],False);t0=time.time()
 for gp in gps:
  rows=[];lay=[]
  observed={r['key']:r for r in readcsv(c+'_all_cases.csv')}
  for key in keys(gp):
   meta=definition(key)
   if meta['category'] not in ('E','W','WE') or (meta['category']=='E' and meta['deg']!=8):continue
   a,_=pool.get(meta);Q=a[c][0];seq=(A@Q).reshape(-1,2,Q.shape[1])
   m=seq[0];norms=norm(seq,axis=1);t=int(norms[0].argmax());u=m[:,t]/norms[0,t]
   peak=norms[0,t];assert abs(peak-float(observed[key]['M_F']))<1.e-6
   projection=(seq[1:,:,t]@u)*1.e6
   lm=np.einsum('jfmd,m,d->jf',K,Q[:,t],u)*1.e6
   assert abs(lm.sum(0)-projection).max()<1.e-7
   fs=norms[4,t];assert fs>0
   info={k:meta[k] for k in ['key','category','deg','wind','record','event','shift_s']}
   row=dict(case=c,**info,peak_M_MNm=peak,tM_s=t*.005+meta['start_s'])
   for q,name in enumerate(label):row[name+'_urad']=projection[q]
   row.update(beam_outer=projection[4]/projection[0],beam_area=projection[4]/projection[3],
    outer_area=projection[0]/projection[3],surface_fraction=projection[8]/(projection[0]-projection[4]) if abs(projection[0]-projection[4])>1.e-9 else '',
    outer_beam_relative_L2=norm(seq[1]-seq[5])/norm(seq[1]),area_beam_relative_L2=norm(seq[4]-seq[5])/norm(seq[4]),
    max_residual_urad=norm(seq[10],axis=0).max()*1.e6)
   for ia in range(1,6):
    t1=int(norms[ia].argmax());row[label[ia-1]+'_M_miss_pct']=100*(1-norms[0,t1]/peak)
    row[label[ia-1]+'_lag_s']=(t1-t)*.005
   rows.append(row)
   for k,v in enumerate(lm):
    lay.append(dict(case=c,**info,section=k+1,center_m=109.55+.7*k,**dict(zip([n+'_urad'for n in label],v))))
  assert len(rows)==(21 if gp=='E' else 127)
  csvout(c+'_'+gp+'_angle.csv',rows);csvout(c+'_'+gp+'_angle_layers.csv',lay)
  print(c,gp,len(rows),'seconds',round(time.time()-t0,2),flush=True)
if __name__=='__main__':evaluate(sys.argv[1],sys.argv[2:])
