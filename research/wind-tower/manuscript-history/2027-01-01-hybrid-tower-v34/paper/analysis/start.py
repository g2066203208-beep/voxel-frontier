"""Prepare a separate anonymous discussion edition. Do not change the source edition."""
from pathlib import Path as P
import hashlib,shutil,sys
base=P(sys.argv[1]).resolve()
out=P(__file__).resolve().parents[2]
assert base!=out and hashlib.sha256((base/'source/manuscript.json').read_bytes()).hexdigest()=='b6cf805010497f651fa03b6fb3fdcdab940e9b149129231fc4e7c67ec239a56e'
for item in ['source/figures','source/vector','paper/print']:
 for f in (base/item).iterdir():
  assert f.is_file()
  to=out/item/f.name
  to.parent.mkdir(exist_ok=True,parents=True)
  if not to.exists():shutil.copyfile(f,to)
for item in ['source/school-name.png','source/evidence/renumbered_references.csv']:
 dst=out/item;dst.parent.mkdir(exist_ok=True,parents=True)
 if not dst.exists():shutil.copyfile(base/item,dst)
for folder in ['release','quality','source/evidence','source/series']:(out/folder).mkdir(exist_ok=True,parents=True)
print(len(list((out/'source/figures').glob('*.png'))),'retained figures')