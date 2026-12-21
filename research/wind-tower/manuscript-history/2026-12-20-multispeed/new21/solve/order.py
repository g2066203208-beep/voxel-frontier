"""Check stress output naming on raw and restarted databases, without modifying either."""
from odbAccess import openOdb
import sys,json
from pathlib import Path as P
source=P(sys.argv[1])
for tag in sys.argv[2:]:
    wd=source/tag
    rows={}
    for f,st in [('run','Gravity'),('cont','W19' if tag.startswith('A') else 'W15'),('cont','C09' if tag.startswith('A') else 'C24')]:
        o=openOdb(path=str(wd/(f+'.odb')),readOnly=True)
        frame=o.steps[st].frames[-1]
        names=list(frame.fieldOutputs['S'].componentLabels)
        assert names==['S11','S22','S33','S12','S13','S23'],names
        rows[st]=dict(names=names,time_s=frame.frameValue)
        o.close()
    (wd/'post/order.json').write_text(json.dumps(rows,indent=2))
    print(tag,rows,flush=True)
