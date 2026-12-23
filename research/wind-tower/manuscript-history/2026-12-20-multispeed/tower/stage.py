"""Read exactly six reference files at the archived commit from a full checkout."""
import os, hashlib, subprocess
from pathlib import Path
from tower import COMMIT, REF, GEOM_SHA, ORIGINAL_SHA, SOURCE

def prepare():
    paths={'tower-drag/geometry.csv':GEOM_SHA, 'tower-drag/calculate_tower_drag.py':ORIGINAL_SHA}
    paths.update({'native/'+k+'/hub_uvw.csv':v[1] for k,v in REF.items()})
    for name,digest in paths.items():
        dest=SOURCE/name
        if not dest.exists():
            b=subprocess.check_output(['git','-C',os.environ['REPO'],'show',COMMIT+':public/thesis-studio/wind-figures/'+name])
            if hashlib.sha256(b).hexdigest()!=digest:raise ValueError(name)
            dest.parent.mkdir(exist_ok=True,parents=True)
            with dest.open('xb') as f:f.write(b)
        if hashlib.sha256(dest.read_bytes()).hexdigest()!=digest:raise ValueError(name)
        print('checked',name)
if __name__=='__main__':prepare()
