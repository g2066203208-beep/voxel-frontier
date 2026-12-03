from pathlib import Path
import time, subprocess
w=Path('work/he_modal').resolve();td=Path(Path('outputs/R57_records/trial_path.txt').read_text().strip())
name='HePush';(w/(name+'.inp')).write_text('''*Heading
R57 158 m ring uniform forward load from balanced state
*Restart,read,step=3,inc=15,end step
*Step,name=Push,nlgeom=YES,inc=500,unsymm=YES
*Static
0.10,1.,1e-6,0.10
*Cload
SET_TOWER_TOP,1,10416.6666666667
*Output,field,frequency=1
*Node Output,nset=SET_TOWER_TOP
U
*Node Output,nset=SET_RNA_RP
U
*End Step
''')
with (w/'push.log').open('w') as log:
 start=time.monotonic();p=subprocess.Popen(['cmd','/c','abaqus','job='+name,'oldjob='+str(td/'R57_PT_RETRY'),'cpus=4','interactive'],cwd=w,stdout=log,stderr=subprocess.STDOUT)
 while p.poll() is None and time.monotonic()-start<515:time.sleep(2)
 if p.poll() is None:subprocess.run(['cmd','/c','abaqus','terminate','job='+name],cwd=w,capture_output=True,timeout=45)
 p.wait(timeout=55)
print(time.monotonic()-start)
