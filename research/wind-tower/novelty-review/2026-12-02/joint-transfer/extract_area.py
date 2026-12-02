from odbAccess import openOdb
from pathlib import Path
import json,sys
d=openOdb(sys.argv[1],readOnly=True);data={}
for reg,r in d.steps['NTM_PILOT'].historyRegions.items():
 for key,h in r.historyOutputs.items():
  if key.startswith('CAREA') and 'CSEG_02-1_SURF_BOTTOM/' in key:data[reg+' '+key]=list(h.data)
Path(__file__).with_name('contact_area_history.json').write_text(json.dumps(data));print(list(data),[(v[0],v[-1]) for v in data.values()]);d.close()
