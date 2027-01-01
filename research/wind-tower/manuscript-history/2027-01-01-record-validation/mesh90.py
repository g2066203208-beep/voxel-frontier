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
def mesh_modal(code):
 d,g,ns,S=fields(code)
 proof=js(code+'_modes/proof.json');od=P(code+'_modes')
 assert proof['odb_sha256']==js(d/'receipt.json')['odb_sha256'] and filehash(od/'nodes.npy')==proof['node_matrix_sha256']
 ii=0
 for instance,n in proof['blocks']:
  if instance=='CSEG_31-1':break
  ii+=n
 assert n in (720,2160) and instance=='CSEG_31-1'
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
    if s.startswith(b'*'):assert ns['C31']['element'].encode() in s;armed=3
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
 ix=g['C31_e'];num=len(ix);ip=ns['C31']['nip'];layer=8 if n==2160 else 4
 assert ix.shape==(num,8) and num==48*layer*(layer//2) and ip in (1,8)
 assert (ip==8)==(ns['C31']['element']=='C3D8I')
 xyz=x[ix];vl=ua[:,:,1]
 # Uniform strain over the isoparametric hexahedron. Average the gradient,
 # not the eight stresses. Verify all three normal components against modes.
 J=np.einsum('qaj,eak->eqkj',der,xyz)
 det=np.linalg.det(J);assert det.min()>0
 h=np.einsum('qaj,eqjk,eq->eak',der,np.linalg.inv(J),det)/det.sum(1)[:,None,None]
 assert abs(h.sum(1)).max()<1e-10
 assert abs(np.einsum('eak,eaj->ekj',xyz,h)-np.eye(3)).max()<1e-9
 eps=np.einsum('meak,eak->mek',ua[:,ix],h)
 sig=S[:,sliceidx(ns,'C31'),:3].astype(float).reshape(90,num,ip,3).mean(2)*1e-6
 strain=(sig*(1+nu)-nu*sig.sum(2,keepdims=True))/E
 chk=[rel(eps[:,:,a],strain[:,:,a])for a in range(3)] if ip==1 else []
 area,pos=midpoints(xyz)
 sec,area2,L=gross(xyz);assert abs(area2-area).max()<1e-10
 levels=np.unique(np.round(x[:,1],5))
 assert len(levels)==layer+1
 ind=np.round(pos[:,1],4)
 low=np.array([0,3,7,4]);high=np.array([1,2,6,5])
 count=layer//2+1;ring=np.zeros((layer+1,count,90,2));face=np.zeros((layer+1,90,2))
 QQ=np.array([[-1,-1],[1,-1],[1,1],[-1,1]],float);q=QQ/np.sqrt(3.)
 N=np.prod(1+q[:,None,:]*QQ[None,:,:],axis=2)*.25
 dn=np.stack([QQ[None,:,a]*(1+q[:,None,1-a]*QQ[None,:,1-a])*.25 for a in range(2)],axis=2)
 # θ is the least-squares slope wrt (−z,x). Separate rings and the whole
 # annular face. Face fit integrates the interpolated u_y over its actual area.
 for j,y in enumerate(levels):
  ids=np.flatnonzero(abs(x[:,1]-y)<1.e-5);rad=norm(x[ids][:,[0,2]],axis=1)
  assert len(ids)==48*count
  for iz,pick in enumerate(np.split(ids[np.argsort(rad)],count)):
   z=arm(x[pick]);assert np.ptp(norm(z,axis=1))<1e-5
   ring[j,iz]=np.linalg.lstsq(np.c_[np.ones(len(z)),z],vl[:,pick].T,rcond=None)[0][1:].T
  band=(levels[j-1]+y)/2 if j else (y+levels[1])/2
  pick=ix[abs(ind-band)<1e-4][:,high if j else low]
  assert len(pick)==48*(count-1) and abs(x[pick,1]-y).max()<1e-5
  z=arm(x[pick]);P2=(N@z).reshape(-1,2);W=abs(np.linalg.det(np.einsum('qaj,eak->eqjk',dn,z))).ravel()
  V=np.einsum('qa,mea->meq',N,vl[:,pick]).reshape(90,-1)
  D=np.c_[np.ones(len(P2)),P2]
  face[j]=np.linalg.solve(D.T@(D*W[:,None]),D.T@(V.T*W[:,None]))[1:].T
 slopes=np.diff(ring[:,[0,count//2,count-1]],axis=0);faces=np.diff(face,axis=0)
 assert rel(slopes[:,2].sum(0),g['R'][:,61]-g['R'][:,60])<2e-5
 K=[];verify=[];incl=slopes[:,2]
 for j in range(layer):
  y=(levels[j+1]+levels[j])/2
  b=abs(ind-y)<1e-4
  H=(area[b,None]*arm(pos[b]))@np.linalg.inv(L[b].sum(0))*(levels[j+1]-levels[j])
  gross_term=sig[:,b,1]@H/E
  lateral=-nu*(sig[:,b,0]+sig[:,b,2])@H/E
  # C3D8I has internal modes. Only compare the average stress and independent face fit.
  axial=eps[:,b,1]@H if ip==1 else None
  if ip==8:
   K.append([incl[j],slopes[j,1],slopes[j,0],faces[j],gross_term])
   continue
  # Difference between projected strain integral and annular-face fit includes
  # taper and quadrature. Do not label this residual as any one mechanism.
  K.append([incl[j],slopes[j,1],slopes[j,0],faces[j],gross_term,lateral,axial,faces[j]-axial,incl[j]-faces[j],axial-gross_term-lateral])
  verify.append(dict(level=j+1,h=float(y),U_Eyy_rel=float(rel(axial,gross_term+lateral))))
 K=np.array(K)
 row=dict(case=code,formulation=ns['C31']['element'],layers=layer,radial_intervals=count-1,ring_outer_vs_archived=rel(incl.sum(0),g['R'][:,61]-g['R'][:,60]))
 if ip==1:
  row.update(uniform_normal_component_relative_L2=chk,levels=verify,eps_equilibrium_rel=rel(K[:,6],K[:,4]+K[:,5]),delta_field_rel=rel(K[:,0],K[:,4]+K[:,5]+K[:,7]+K[:,8]+K[:,9]))
  assert max(chk)<1.5e-4 and row['eps_equilibrium_rel']<1e-4 and row['delta_field_rel']<1e-10
 if ip==8:row['internal_modes']='not inferred using nodal strains'
 dump(code+'_mesh_kinematic.json',row)
 return K[:,:5],x,ix,det

from response import conv,record,vm
from sections90 import plate
from search90 import Time,Space,from_modal
from batch90 import records
def flange_mid(code,g,ns,S):
 # Same definition as the full 90-mode section set, including all through tendons.
 _,_,el=plate(code,g);area,pos=midpoints(el,True)
 ids=sliceidx(ns,'F');m=np.round(pos[:,1],4);h=sorted(np.unique(m))
 assert len(h)==6 and abs((h[2]+h[3])/2-112.05)<1e-5
 key=(m==h[2])|(m==h[3]);coef=area[key,None]*arm(pos[key])/2
 mat=S[:,ids,1].reshape(90,len(el),8)[:,key].astype(float).mean(2)*1.e-6
 tr=g['P_x'][g['P_e']][:,0];ps=S[:,sliceidx(ns,'P'),0].astype(float)*1.e-6
 return mat@coef+ps@(.00112*arm(tr))
def averaged(c,ip,els,x,ix,det,Sa,Sg):
 typ='A90' if c in ('RA9','IA9')else'B90'if c in ('RB9','IB9')else c
 ref=np.load(typ+'_extract/geom.npz');node=ref['C31_x'];old=ref['C31_e'];orig=node[old]
 assert np.max(abs(x[:720]-node))<1e-5
 m=orig.mean(1);top=np.flatnonzero(abs(m[:,1]-111.65)<.001)
 groups=top[np.argsort(norm(m[top][:,[0,2]],axis=1))[48:]]
 parts=len(ix)//len(old);assert len(groups)==48 and parts in (1,4)
 assert ix.shape[0]*ip==len(Sg)
 if parts==4:
  cloud=x[ix].reshape(len(old),-1,3)
  assert np.max(abs(cloud.mean(1)-m))<1e-5
  assert np.max(abs(cloud.min(1)-orig.min(1)))<1e-5 and np.max(abs(cloud.max(1)-orig.max(1)))<1e-5
 # Identical 48 parent sectors across all meshes, weighted with the current integration volume.
 ind=np.arange(len(Sg)).reshape(len(old),-1)[groups]
 wt=(det.sum(1)if ip==1 else det.ravel())[ind]
 assert wt.min()>0
 wt=wt/wt.sum(1,keepdims=True)
 op=(wt[:,:,None]*Sa[ind,1]).sum(1);base=(wt*Sg[ind,1]).sum(1)
 return op,base,groups+1
def check_model(c):
 assert js(c+'_quality.json')['ok']
 t0=time.perf_counter()
 d,g,ns,S=fields(c)
 K,x,ix,det=mesh_modal(c);labels=['outer','middle','inner','area','beam']
 rel_M=flange_mid(c,g,ns,S)
 ip=ns['C31']['nip'];sa,sb=from_modal(S,g,ns,'C31')
 op,base,group=averaged(c,ip,len(ix),x,ix,det,sa,sb)
 ti=Space(sa,sb,1);ta=Space(*from_modal(S,g,ns,'S01'),0)
 tf=Space(*from_modal(S,g,ns,'F'),0)
 f=norm(g['F_x'][g['F_e']].mean(1)[:,[0,2]],axis=1)
 inner=np.repeat(f<2.35,8)
 assert sum(inner)==89856 and sum(~inner)==20736
 parts={'S':(ta,np.arange(len(ta.g)),8),'Ct':(ti,np.arange(len(ti.g)),ip),'Fi':(tf,np.flatnonzero(inner),8),'Fo':(tf,np.flatnonzero(~inner),8)}
 if c in ('A90','B90','S90','T90'):
  prev={r['record']:r for r in readcsv(c+'_all_cases.csv')if r['category']=='E'and int(r['deg'])==8}
  ang={r['record']:r for r in readcsv(c+'_E_angle.csv')}
  assert np.max(abs(rel_M-np.load(c+'_operators.npz')['M'][:,146,1:]))<1e-9
 else:prev=ang={}
 mass=g['GM'];assert np.max(abs(mass-1))<1.e-5
 rows=[];layer=[];arr=[];curves=[];direct=history_native(d)
 for it,rc in enumerate(records):
  Q=conv(d,record('8'+rc))
  cores=['reconstructed']+(['direct'] if rc=='R02' else [])
  for kind in cores:
   if kind=='direct':Q=direct
   tr=Time(Q)
   q_orig=rel_M.T@Q;magn=norm(q_orig,axis=0);t=int(magn.argmax());dirn=q_orig[:,t]/magn[t]
   R=np.einsum('ijm,mn->ijn',K.sum(0).transpose(0,2,1),Q,optimize=True)
   projected=R[:,:,t]@dirn
   DL=np.einsum('lfma,m,a->lf',K,Q[:,t],dirn)*1e6
   assert np.max(abs(projected*1e6-DL.sum(0)))<1.e-7
   rp=norm(R,axis=1);primary=1.e6*projected
   info=dict(model=c,material='C65',form=ns['C31']['element'],layers=len(K),record=rc,source=kind,first_Hz=g['EIGFREQ'][0],MF_magnitude=magn[t],at_M_s=t*.005)
   row=dict(**info)
   for j,l in enumerate(labels):
    row[l+'_urad']=primary[j];u=int(rp[j].argmax())
    row[l+'_miss_M_pct']=100*(1-magn[u]/magn[t]);row[l+'_lag_s']=(u-t)*.005
   for j,l in enumerate(labels[:4]):
    row[l+'_L2_pct']=100*rel(R[4],R[j])
   for n,v in enumerate(DL):layer.append(dict(**info,j=n+1,mid_m=109.2+(n+.5)*2.8/len(K),**dict(zip(labels,v))))
   for lab,(sp,ids,nip)in parts.items():
    vals,stats=sp.peak(tr,ids);val,tick,i=vals[-1]
    row.update({lab:float(val),lab+'_s':float(tick)*.005,lab+'_element':int(i)//nip+1,lab+'_ip':int(i)%nip+1})
   av=op@Q+base[:,None]
   j,k=np.unravel_index(av.argmax(),av.shape)
   row.update(C22avg=float(av[j,k]),C22_parent=int(group[j]),C22_s=float(k*.005),U_top=float(norm(g['U'][:,-1,[0,2]].T@Q,axis=0).max()))
   if rc=='R02' and kind=='direct':
    last=rows[-1]
    for k in ['MF_magnitude','Ct','Fi','Fo','S','C22avg','U_top','outer_urad','area_urad','beam_urad']:
     assert abs(row[k]-last[k])<.0005,(k,row[k],last[k])
    for k in ['at_M_s','Ct_s','Fi_s','Fo_s','S_s','C22_s']:
     assert abs(row[k]-last[k])<=.00501
    continue
   if prev:
    pr=prev[rc]
    for k in ['Ct','Fi','Fo','S']:
     assert abs(row[k]-float(pr[k]))<3.e-6,(k,rc)
    assert abs(row['C22avg']-float(pr['C22']))<1e-6
    assert abs(row['U_top']-float(pr['top_U_m']))<1e-7
    assert abs(row['MF_magnitude']-float(pr['M_F']))<1e-6
    for k in labels:assert abs(row[k+'_urad']-float(ang[rc][k+'_urad']))<1e-5
   if rc=='R02':
    for h in range(max(0,t-100),min(len(magn),t+101)):
     curves.append(dict(model=c,record=rc,t_s=h*.005,MF=magn[h],**dict(zip(labels,R[:,:,h]@dirn*1e6))))
   rows.append(row)
  if it%5==0:print(c,it+1,rc,round(time.perf_counter()-t0,1),flush=True)
 assert len(rows)==21
 for key,data in [('check',rows),('layers',layer),('curve',curves)]:
  csvout(c+'_mesh_'+key+'.csv',data)
 print(c,'ok',len(rows),round(time.perf_counter()-t0,1),flush=True)
def history_native(d):return np.load(d/'ER02_GU.npy',mmap_mode='r').astype(float)
if __name__=='__main__':
 for c in sys.argv[1:]:check_model(c)
