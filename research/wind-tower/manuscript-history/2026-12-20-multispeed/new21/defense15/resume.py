from pathlib import Path
import sys,json,subprocess,hashlib
v=Path(__file__).resolve().parent
n=v.parent
base=json.loads((v/'baseline.json').read_bytes())
diff=[f for f,h in base['files'].items() if not (n/f).is_file() or hashlib.sha256((n/f).read_bytes()).hexdigest()!=h]
back=[f for f in base['retired'] if (n/f).exists()]
added=[x.name for x in v.iterdir() if x.is_file() and x.name!='baseline.json' and x.relative_to(n).as_posix() not in base['files']]
print('Changed or missing',diff,'reappeared',back,'added',added,flush=True)
prev=subprocess.run([sys.executable,'-B',str(n/'paper/v15/resume.py')])
sys.exit(prev.returncode or int(bool(diff or back or added)))
