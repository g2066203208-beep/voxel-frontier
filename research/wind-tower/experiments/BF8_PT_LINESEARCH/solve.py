from pathlib import Path
import subprocess,time,json
wd=Path('D:/temp/BF8_PT_linesearch_V13');job='V13_LS_solve'
t=time.monotonic()
assert not (wd/(job+'.odb')).exists()
p=subprocess.Popen(['cmd','/c','abaqus','job='+job,'input=BF8_PT_LS.inp','cpus=4','interactive'],cwd=wd,stdout=open(wd/(job+'.console'),'w'),stderr=subprocess.STDOUT)
while p.poll() is None and time.monotonic()-t<565:
 time.sleep(4)
if p.poll() is None:subprocess.run(['cmd','/c','abaqus','terminate','job='+job],cwd=wd,timeout=40)
p.wait(timeout=60)
f=wd/(job+'.sta')
print(f.read_text(errors='replace')[-500:] if f.exists() else 'no sta',flush=True)

