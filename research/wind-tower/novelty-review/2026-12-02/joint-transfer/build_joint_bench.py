"""Generate independent elastic annular contact benchmarks at the actual 5 s section demands."""
from pathlib import Path
import numpy as np,pandas as pd,json,sys
o=Path(__file__).resolve().parent
D=np.load(o/'all_native_rings.npz');T=json.loads((o/'prestress_receipt.json').read_text());extra=T['central_increment_MN']*1e6
def build(n,radial,axial):
 lines=['*Heading','Independent joint slices at fixed 5 s resultants. SI units. No whole-tower stiffness feedback.']
 bcs=[];loads=[];regions=[]
 for index,upper in enumerate([2,17,18,31]):
  j=upper-2; offset=100000*(index+1);x0=index*20.;r=D['radii_m'][j];ri=float(r.min());ro=float(r.max())
  angle=np.arange(48)*2*np.pi/48;p=D['p_MPa'][-1,j];w=D['weights'][j]*p*1e6*.5*48*np.sin(2*np.pi/48)*(ro**2-ri**2)
  N=w.sum();mx=(w*r*np.sin(angle[:,None])).sum();mz=-(w*r*np.cos(angle[:,None])).sum()
  rp=offset+90000;lines+=['*Node',f'{rp},{x0},0.91,0']
  def node(side,h,a,k):return offset+side*35000+1+(h*(radial+1)+k)*n+a%n
  for side in [0,1]:
   for h in range(axial+1):
    y=(side-1+h/axial)*.91
    for k in range(radial+1):
     rad=ri+(ro-ri)*k/radial
     for a in range(n):
      th=-2*np.pi*a/n
      lines.append(f'{node(side,h,a,k)},{x0+rad*np.cos(th):.10f},{y:.8f},{rad*np.sin(th):.10f}')
  typ='C70' if upper==2 else 'C65'
  for side in (0,1):
   for h in range(axial):
    layer=f'L{upper}_{side}_{h}';lines+=['*Element, type=C3D8, elset='+layer]
    for k in range(radial):
     for a in range(n):
      eid=offset+side*35000+h*radial*n+k*n+a+1
      conn=[node(side,b,c,l) for b in [h,h+1] for c,l in [(a,k),(a,k+1),(a+1,k+1),(a+1,k)]]
      lines.append(','.join(map(str,[eid]+conn)))
    lines+=['*Solid Section, elset='+layer+', material='+typ,',']
  bottom=f'FIX{upper}';top=f'CAP{upper}';A=f'UP{upper}';B=f'LOW{upper}'
  lines+=['*Nset, nset='+bottom+', generate',f'{node(0,0,0,0)},{node(0,0,n-1,radial)},1',
          '*Surface, type=ELEMENT, name='+top,f'L{upper}_1_{axial-1},S2',
          '*Surface, type=ELEMENT, name='+A,f'L{upper}_1_0,S1','*Surface, type=ELEMENT, name='+B,f'L{upper}_0_{axial-1},S2',
          f'*Coupling, constraint name=R{upper}, ref node={rp}, surface={top}','*Kinematic','1,6',
          '*Contact Pair, interaction=HARD, small sliding, type=SURFACE TO SURFACE',f'{A},{B}']
  bcs +=[bottom+',1,3',f'{rp},1,1',f'{rp},3,3',f'{rp},5,5'];loads.append((rp,N,mx,mz));regions.append((A,B))
 lines+=['*Material, name=C70','*Elastic','3.7e10,0.2','*Material, name=C65','*Elastic','3.65e10,0.2','*Surface Interaction, name=HARD','*Surface Behavior, pressure-overclosure=HARD','*Boundary']+bcs
 for stage in ['CENTER','LOW_PRELOAD','DESIGN_FIXED_DEMAND']:
  lines +=['*Step, name='+stage+', nlgeom=NO, inc=120','*Static','0.1,1.,1e-6,0.2','*Cload, op=NEW']
  for rp,N,mx,mz in loads:
   lines.append(f'{rp},2,{-N-(extra if stage=="DESIGN_FIXED_DEMAND" else 0):.8f}')
   if stage!='CENTER':lines +=[f'{rp},4,{mx:.8f}',f'{rp},6,{mz:.8f}']
  lines+=['*Output, field, frequency=999','*Contact Output','CDISP,CSTRESS','*Output, history, frequency=1']
  for a,b in regions:lines+=['*Contact Output, secondary='+a+', main='+b,'CAREA']
  lines+=['*End Step']
 f=o/f'section_{n}.inp';f.write_text('\n'.join(lines)+'\n',encoding='ascii')
for case in [(48,2,2),(96,4,4)]:build(*case)
