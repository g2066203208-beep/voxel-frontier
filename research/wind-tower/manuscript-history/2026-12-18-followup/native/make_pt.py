import re, numpy as np, hashlib, json
from pathlib import Path as P
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def save(case,deck,info):
 d=P(case);d.mkdir(exist_ok=True);p=d/'run.inp';b=deck.encode('ascii')
 assert not p.exists() or p.read_bytes()==b
 p.write_bytes(b);info['input_sha256']=sha(p);(d/'source.json').write_text(json.dumps(info,indent=2))
def refine(q):
 pre,s=q.split('*Node\n');n,s=s.split('*Element, type=C3D8R\n');e,tail=s.split('*Nset, nset=SET_ALL, generate\n')
 xyz={int(r[0]):np.array(r[1:],float) for r in [i.split(',') for i in n.splitlines()]}
 mid={};els=''
 for line in e.splitlines():
  a,*v=list(map(int,line.split(',')));lo=v.copy();hi=v.copy()
  for i,j in [(0,1),(3,2),(4,5),(7,6)]:
   ij=(v[i],v[j]);x,y=map(xyz.get,ij);assert y[1]>x[1]
   if ij not in mid:
    k=721+len(mid);mid[ij]=k;n+=str(k)+', '+', '.join('%.12g'%z for z in (x+y)/2)+'\n'
   lo[j]=hi[i]=mid[ij]
  for b,w in [(a,lo),(a+384,hi)]:els+=', '.join(map(str,[b]+w))+'\n'
 assert len(mid)==576
 tail=tail.replace('1,  720,','1, 1296,').replace('1,  384,','1,  768,')
 tail=re.sub(r'(\*Elset, elset=(?:_SURF_TOP_S4|FACE_TOP).*\n)([^*]+)',lambda x:x[1]+re.sub(r'\d+',lambda y:str(int(y[0])+384),x[2]),tail)
 return pre+'*Node\n'+n+'*Element, type=C3D8R\n'+els+'*Nset, nset=SET_ALL, generate\n'+tail
def build():
 s=P('J03/run.inp').read_text().split('*Step,name=Gravity')[0]
 assert sha('J03/run.inp')==json.load(open('J03/source.json'))['input_sha256']
 pattern=r'(\*Amplitude,name=U(\d+)_(\d),time=TOTAL TIME\n0\.,0\.,1\.,)([^,]+),.*\n'
 vals=np.array([float(x[4]) for x in re.finditer(pattern,s)]).reshape(288,3)
 diff=np.max(abs(vals-np.array([float(x[4]) for x in re.finditer(pattern,P('J05/run.inp').read_text())]).reshape(288,3)));print(diff);assert diff<1e-8
 print('PT mean, ptp (mm)',vals.reshape(2,144,3).mean(1)*1e3,np.ptp(vals.reshape(2,144,3),axis=1)*1e3)
 for c,flat,h in [('Flat',1,1),('Fine',0,2),('Both',1,2)]:
  def replace(m):
   i,j=int(m[2])-1,int(m[3])-1;v=vals[i,j]
   if flat and j==1 and i>=144:v=vals[144:,1].mean()
   return m[1]+('%.12g\n'%v)
  q=re.sub(pattern,replace,s)
  if h==2:q=re.sub(r'(?s)\*Part, name=CSEG_3\d\n.*?(?=\*End Part)',lambda x:refine(x[0]),q)
  save(c,q,dict(parent=sha('J03/run.inp'),mesh_axial_factor=h,upper_U2_mean_only=bool(flat),step='PT only',max_delta_to_J05_m=float(diff)))
if __name__=='__main__':build()


