from pathlib import Path
import json,sys,hashlib,subprocess
p=Path(__file__).resolve().parent
n=p.parents[1]
wanted=json.loads((p/'baseline.json').read_bytes())
bad=[k for k,h in wanted.items() if not (n/k).is_file() or hashlib.sha256((n/k).read_bytes()).hexdigest()!=h]
extra=[q.relative_to(n).as_posix() for q in p.rglob('*') if q.is_file() and '__pycache__' not in q.parts and q!=p/'baseline.json' and q.relative_to(n).as_posix() not in wanted]
print('V16',len(wanted),'changed/missing',bad,'added',extra,flush=True)
prior=subprocess.run([sys.executable,'-B',str(n/'defense15/resume.py')])
sys.exit(prior.returncode or int(bool(bad or extra)))
