"""Offline V15 and boundary15 audit, followed by the pinned V14 audit."""
import sys,subprocess,hashlib,json
from pathlib import Path
v=Path(__file__).resolve().parent
root=v.parents[1]
expected=json.loads((v/'baseline.json').read_bytes())
files={x.relative_to(root).as_posix():x for parent in [v,root/'boundary15'] for x in parent.rglob('*')
       if x.is_file() and x!=v/'baseline.json' and not set(x.relative_to(root).parts)&{'__pycache__','raw'}}
changed=[k for k,val in expected.items() if k not in files or hashlib.sha256(files[k].read_bytes()).hexdigest()!=val]
extra=sorted(set(files)-set(expected))
print('V15 + boundary15',len(expected),'changed/missing',changed,'added',extra,flush=True)
result=subprocess.run([sys.executable,'-B',str(v.parent/'v14/resume.py')])
sys.exit(result.returncode or int(bool(changed or extra)))
