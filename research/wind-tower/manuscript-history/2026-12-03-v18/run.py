from pathlib import Path
import time, subprocess,json
root=Path('outputs/混塔局部传力核验').resolve(); base=Path('work/v18').resolve()
for tm,L,layers in [(5.,.91,4),(5.,1.82,8)]:
 wd=base/f't{tm}_L{L}';wd.mkdir(exist_ok=True)
 src=(root/'build_joint_bench.py').read_text(encoding='utf8')
 src=src.replace('[2,17,18,31]','[8,14,20,26]').replace("o=Path(__file__).resolve().parent","o=Path("+repr(str(root))+")").replace("D['p_MPa'][-1,j]",f"D['p_MPa'][list(D['time']).index({tm}),j]").replace('0.91,0',f'{L},0').replace(')*.91',f')*{L}').replace("f=o/f'section_{n}.inp'","f=Path("+repr(str(wd/'section.inp'))+")").replace('[(48,2,2),(96,4,4)]',f'[(96,4,{layers})]')
 exec(src,{'__name__':'__main__','__file__':str(base/'study.py')})
 start=time.monotonic()
 with (wd/'solve.log').open('w') as f:
  p=subprocess.Popen(['cmd','/c','abaqus','job=joint96','input=section.inp','cpus=4','interactive'],cwd=wd,stdout=f,stderr=subprocess.STDOUT)
  try:p.wait(timeout=565)
  except subprocess.TimeoutExpired:subprocess.run(['cmd','/c','abaqus','terminate','job=joint96'],cwd=wd);p.wait()
 assert 'COMPLETED SUCCESSFULLY' in (wd/'joint96.sta').read_text()
 (wd/'seconds.txt').write_text(str(time.monotonic()-start))
 (wd/'extract.py').write_text((root/'extract_bench.py').read_text(encoding='utf8').replace('(2,17,18,31)','(8,14,20,26)'),encoding='utf8');subprocess.run(['cmd','/c','abaqus','python','extract.py','joint96.odb'],cwd=wd,check=True)
