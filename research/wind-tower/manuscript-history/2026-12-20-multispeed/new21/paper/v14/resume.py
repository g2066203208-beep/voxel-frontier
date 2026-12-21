"""Read-only check. Also check the research branch and new Issue 52 comments online."""
from pathlib import Path
import hashlib,subprocess,sys,json
v=Path(__file__).resolve().parent
files=json.loads((v/'baseline.json').read_bytes())
old=subprocess.run([sys.executable,'-B',str(v.parents[1]/'briefing13/resume.py')])
changed=[p for p,h in files.items() if not (v/p).is_file() or hashlib.sha256((v/p).read_bytes()).hexdigest()!=h]
added=[p.relative_to(v).as_posix() for p in v.rglob('*') if p.is_file() and p.relative_to(v).as_posix() not in files and p.name!='baseline.json' and '__pycache__' not in p.parts]
print('V14 files',len(files),'changed/missing',changed,'new',added)
sys.exit(old.returncode or int(bool(changed or added)))