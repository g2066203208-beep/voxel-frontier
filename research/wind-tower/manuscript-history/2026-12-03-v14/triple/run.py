from pathlib import Path
import subprocess,time
root=Path('outputs/混塔局部传力核验').resolve();w=Path('work/v14/triple').resolve()
s=(root/'build_joint_bench.py').read_text(encoding='utf8').replace("o=Path(__file__).resolve().parent","o=Path("+repr(str(root))+")").replace('[2,17,18,31]','[18]').replace('0.91,0','2.73,0').replace(')*.91',')*2.73').replace("f=o/f'section_{n}.inp'","f=Path("+repr(str(w/'long96.inp'))+")").replace('[(48,2,2),(96,4,4)]','[(96,4,12)]')
exec(s,{'__name__':'__main__','__file__':str(w/'long.py')})
t=time.monotonic()
with (w/'long.console').open('w') as f:
 p=subprocess.Popen(['cmd','/c','abaqus','job=joint96','input=long96.inp','cpus=4','interactive'],cwd=w,stdout=f,stderr=subprocess.STDOUT)
 try:p.wait(timeout=565)
 except subprocess.TimeoutExpired:subprocess.run(['cmd','/c','abaqus','terminate','job=joint96'],cwd=w);p.wait()
print('seconds',time.monotonic()-t)
assert 'COMPLETED SUCCESSFULLY' in (w/'joint96.sta').read_text()
s=(root/'extract_bench.py').read_text(encoding='utf8').replace('(2,17,18,31)','(18,)')
(w/'extract_long.py').write_text(s,encoding='utf8')
subprocess.run(['cmd','/c','abaqus','python','extract_long.py','joint96.odb'],cwd=w,check=True)

