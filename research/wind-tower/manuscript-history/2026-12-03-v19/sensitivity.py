from pathlib import Path
import sys,subprocess
w=Path('work/v19')
if len(sys.argv)==1:
 for damping in [.005,.02]:
  for suite in ['base','external']:
   subprocess.run([sys.executable,__file__,str(damping),suite],check=True)
else:
 damping,suite_name=sys.argv[1:];sys.argv=[__file__,'--damping',damping]
 dest=w/(damping+'_'+suite_name);dest.mkdir(exist_ok=True)
 src=Path('work/v18/phase.py').read_text(encoding='utf8')
 if suite_name=='external':
  exec(Path('work/v18/holdout.py').read_text(encoding='utf-8-sig').split('pd.DataFrame(meta')[0])
  src=src.replace('histories={};exec(v)',"""v=v.replace('for n in [8,9,10]:',"s['quake']=suite\\nfor n in [8,9,10]:");histories={};exec(v)""")
 src=src.replace("exec(v);w=Path('work/v18')",'exec(v);w=dest')
 exec(src)
