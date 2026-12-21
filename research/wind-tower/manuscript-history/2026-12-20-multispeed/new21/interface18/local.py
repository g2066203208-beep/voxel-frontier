"""Local prestress and gravity checks. Use a new directory on D: for each case."""
from pathlib import Path
import sys,os,subprocess,hashlib,json,numpy as np,shutil
h=Path(__file__).resolve().parent
sys.path.insert(0,str(h.parent/'solve'))
from run_job import environment
def build(w,case):
 mm=case[1:];assert case[0] in 'BR' and mm in ('100','120')
 parent=w/('A' if mm=='100' else 'A120')
 if not (parent/'boundary.npz').is_file():parent=h/parent.name
 cfg=json.loads((parent/'frames.json').read_bytes())
 data=np.load(parent/'boundary.npz')
 cut=cfg['cuts'];times=cfg['frames']
 tpl=h.parent/'interface17'/('joint_'+mm+('_reversed' if case[0]=='R' else '')+'.inp')
 s=tpl.read_text('ascii');assert s.count('*End Assembly')==1
 s=s.replace('Assembly only. No steps, loads, initial fields or BCs.','Local displacement-driven PT and gravity test.')
 names={'C':'CSEG_31-1','S':'SSEG_01-1'}
 sets=[];amps=[];bcs=[]
 for kind,inst in names.items():
  assert np.array_equal(data['P2'+kind],data['G0'+kind])
  frames=[(float(t)+(k=='G'),data[k+str(j)+kind])for k in ['P','G']for j,t in enumerate(times[k]) if k=='P' or j]
  assert len(frames)==6
  for j,nd in enumerate(cut[kind]['labels']):
   tag='CUT_'+kind+str(nd)
   sets.extend(['*Nset, nset='+tag+', instance='+inst,str(nd)+','])
   for ax in range(3):
    label='A'+tag+str(ax+1)
    amps.append('*Amplitude, name='+label+', time=TOTAL TIME')
    pairs=['%.11g, %.12g'%(t,X[j,ax])for t,X in frames]
    amps.extend([', '.join(pairs[:4]),', '.join(pairs[4:])])
    bcs.extend(['*Boundary, amplitude='+label,'%s, %d, %d, 1.'%(tag,ax+1,ax+1)])
 assert len(bcs)==1152
 s=s.replace('*End Assembly','\n'.join(sets)+'\n*End Assembly')
 s+='\n'.join(amps)+'\n*Boundary\nPT_36X15P2-1.SET_PT_BOTTOM_GEOM, 1, 3\n*Initial Conditions, type=STRESS\nPT_36X15P2-1.SET_PT_ALL_ELEMS, 1.28e+09, 0., 0.,\n'
 for step in ['PT_BALANCE','Gravity']:
  s+='*Step, name='+step+', nlgeom=NO, inc=2000, unsymm=YES\n*Static\n'
  if step=='PT_BALANCE':s+='0.05,1.,1.e-08,0.05\n'+'\n'.join(bcs)+'\n'
  else:s+='0.01,1.,1.e-08,0.05\n*Dload, op=NEW\n, GRAV, 9.81, 0., -1., 0.\n'
  s+='*Output, field, frequency=999\n*Node Output\nU, RF\n*Element Output, directions=YES\nS, PEEQ\n*Output, history, frequency=1\n*Energy Output\nALLSE, ALLPD, ALLWK\n*End Step\n'
 dest=w/case;dest.mkdir(exist_ok=False)
 (dest/'run.inp').write_bytes(s.encode('ascii'))
 return dest
def solve(dest):
 assert shutil.disk_usage(dest).free>4*2**30
 env=environment(dest)
 cmd=['D:/Abaqus/Commands/abaqus.bat','job=run','input=run.inp','cpus=2','memory=1200 mb','scratch='+str(dest/'temp'),'interactive']
 with (dest/'solve.log').open('xb')as log:
  ret=subprocess.call(cmd,cwd=dest,env=env,stdout=log,stderr=subprocess.STDOUT)
 print(dest.name,ret,(dest/'solve.log').read_text(errors='ignore')[-185:],flush=True)
 assert ret==0 and 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (dest/'run.sta').read_text('ascii')
if __name__=='__main__':
 w=Path(sys.argv[1]).resolve()
 assert w.drive.upper()=='D:'
 for case in sys.argv[2:]:solve(build(w,case))
