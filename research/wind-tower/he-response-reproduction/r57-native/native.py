from pathlib import Path
import subprocess,time,json
w=Path('work/he_modal').resolve();d=Path(Path('outputs/R57_records/trial_path.txt').read_text().strip())
source=d/'R57_PT_RETRY';name='HeTangent'
deck="*Heading\nTangent comparisons at converged low-prestress gravity equilibrium\n*Restart, read, step=3, inc=15, end step\n"
for title,load,n in [('RingX','SET_TOWER_TOP',48),('RnaX','SET_RNA_RP',1)]:
 deck+=f'*Step,name={title},perturbation\n*Static\n*Cload\n{load},1,{1000/n:.15g}\n*Output,field\n*Node Output,nset=SET_TOWER_TOP\nU\n*Node Output,nset=SET_RNA_RP\nU\n*End Step\n'
p=w/(name+'.inp');p.write_text(deck);start=time.monotonic()
with (w/'tangent.log').open('w') as log:
 run=subprocess.run(['cmd','/c','abaqus','job='+name,'oldjob='+str(source),'cpus=4','interactive'],cwd=w,stdout=log,stderr=subprocess.STDOUT,timeout=565)
print(run.returncode,time.monotonic()-start)
