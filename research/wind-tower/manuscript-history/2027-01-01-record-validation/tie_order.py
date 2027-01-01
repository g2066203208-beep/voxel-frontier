"""Pre-registered 112 m tie-order check on the original mesh, D07 only."""
import sys,io,hashlib
from rotation_deck import mesh,split
from response import js,dump,np,db,record,pack,P,csvout,filehash
sha=lambda b:hashlib.sha256(b).hexdigest()
def coverage(text):
 part=split(text)[1];tp,x,con=mesh(text);assert tp=='C3D8R'and len(x)==720
 s=part.split(b'*Elset, elset=_SURF_TOP_S4, internal\n')[1].split(b'*')[0]
 ls=[int(i)-1 for i in s.replace(b'\n',b',').split(b',')if i.strip()]
 topo=x[con[ls][:,[1,2,6,5]]];topo[:,:,1]+=109.2
 assert len(topo)==96 and np.ptp(topo[:,:,1])<1.e-7
 fl=text.split(b'*Part, name=FLANGE_SOLID\n')[1].split(b'*End Part')[0]
 a,b=fl.split(b'*Node\n')[1].split(b'*Element, type=',1)
 flx=np.loadtxt(io.BytesIO(a),delimiter=',')[:,1:]+[0,112,0]
 fld=np.loadtxt(io.BytesIO(b.split(b'\n',1)[1].split(b'*')[0]),delimiter=',',dtype=int)[:,1:]-1
 r=fl.split(b'*Elset, elset=_SURF_BEARING_S1, internal, generate\n')[1].split(b'\n')[0]
 low,high,gap=map(int,r.split(b','))
 idx=np.arange(low-1,high,gap);assert len(idx)==1080
 labels=np.unique(fld[idx,:4]);points=flx[labels]
 assert abs(points[:,1]-112.).max()<1.e-7
 edge=topo[:,:,[0,2]];sl=np.roll(edge,-1,axis=1)-edge
 L=(sl*sl).sum(-1)
 u=points[:,None,None,[0,2]]-edge[None,:]
 l=sl[None,:]
 cross=u[...,0]*l[...,1]-u[...,1]*l[...,0]
 within=(cross.max(2)<=1.e-12)|(cross.min(2)>=-1.e-12)
 proj=np.clip((u*l).sum(-1)/L,0.,1.)
 dist2=((u-proj[...,None]*l)**2).sum(-1).min(2)
 radial=np.where(within,0.,dist2).min(1)
 dist=np.sqrt(radial+(points[:,1]-np.mean(topo[...,1]))**2)
 assert np.all(np.isfinite(dist))
 return [dict(node=int(q+1),x=v[0],y=v[1],z=v[2],nearest_m=w,within_0p1mm=bool(w<=.0001)) for q,v,w in zip(labels,points,dist)]
def build(c):
 assert c in ('UA9','UB9')and P.cwd().drive.upper()=='D:'
 parent={'UA9':'A90','UB9':'B90'}[c]
 s=(P(parent)/'run.inp').read_bytes()
 assert sha(s)==js(parent+'_input.json')['new_sha256']
 head=s[:s.index(b'*Amplitude, name=PE_X')]
 old=b'CSEG_31-1.SURF_TOP, FLANGE_SOLID-1.SURF_BEARING'
 new=b'FLANGE_SOLID-1.SURF_BEARING, CSEG_31-1.SURF_TOP'
 assert head.count(old)==1 and new not in head
 shown=coverage(head);csvout(c+'_faces.csv',shown)
 dist=max(x['nearest_m']for x in shown)
 print(c,'secondary nodes',len(shown),'max mm',dist*1000,'outside',sum(not x['within_0p1mm']for x in shown),flush=True)
 assert all(x['within_0p1mm']for x in shown)
 part=head.replace(old,new)
 assert part.replace(new,old)==head
 initial=s[s.index(b'*Step, name=PT_BALANCE'):s.index(b'*Step, name=PX,')]
 dyn=s[s.index(b'*Step, name=ER02,'):s.index(b'*Step, name=W11,')]
 dyn=dyn.split(b'*End Step')[0]+b'*End Step\n'
 key='8D07';arr=record(key);p=db[key]
 assert len(arr)==17980 and p['end_s']=='89.895'
 motion=(pack/p['input_file']).read_bytes()
 assert sha(motion)==p['input_sha256']
 assert motion.count(b'*Amplitude, name=PE_')==2
 motion=motion.strip().replace(b'\r\n',b'\n')+b'\n'
 dyn=dyn.replace(b'ER02,',b'ED07,').replace(b'ER_',b'PE_').replace(b'0.005,148.830',b'0.005,89.895')
 # Additional native verification frame at exactly 62.995 s. Retain interval and final state.
 dyn=dyn.replace(b'frequency=1500',b'frequency=12599')
 assert b'frequency=12599'in dyn and b'0.005,89.895'in dyn
 assert dyn.count(b'amplitude=PE_')==2 and motion.count(b'*Amplitude,')==2
 body=part+motion+initial+dyn
 assert body.count(b'*Step,')==4 and body.count(b'*Tie,')==head.count(b'*Tie,') and body.count(b'*Base Motion')==2
 assert b'position tolerance=0.0001\n'+new in body and b'*Step, name=ED07' in body
 data=dict(case=c,source=parent,parent_sha256=sha(s),original_header=sha(head),modified_header=sha(part),restored_header=sha(part.replace(new,old)),same_initial_modal_sha256=sha(initial),
 original_tie=old.decode(),diagnostic_tie=new.decode(),node_count=len(shown),max_distance_m=dist,tolerance_m=.0001,faces_sha256=filehash(P(c+'_faces.csv')),input_requested='8D07',accelerogram=p['input_sha256'],actual_motion_sha256=sha(motion),increments={'ED07':len(arr)-1},native_field_target_s=62.995,new_sha256=sha(body),bytes=len(body))
 path=P(c);path.mkdir(exist_ok=True);(path/'scratch').mkdir(exist_ok=True)
 for f,b in [(path/'run.inp',body),(P(c+'_input.json'),(__import__('json').dumps(data,indent=2)+'\n').encode())]:
  if f.exists():assert f.read_bytes()==b
  else:
   with f.open('xb')as o:o.write(b)
 print(c,len(body),sha(body))
if __name__=='__main__':
 assert __debug__
 for c in sys.argv[1:]:build(c)
