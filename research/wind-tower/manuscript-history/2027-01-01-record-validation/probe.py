from odbAccess import openOdb
import sys
from pathlib import Path as P
from collections import Counter
f=P(sys.argv[1])/'run.odb'
db=openOdb(path=str(f.resolve()),readOnly=True)
try:
 for key,st in db.steps.items():
  print(key,len(st.frames),len(st.historyRegions))
  if not len(st.frames):continue
  fr=st.frames[-1];print('last',fr.incrementNumber,fr.frameValue,list(fr.fieldOutputs.keys())[:14])
  if key=='MODAL_90' or key=='ER02':
   for k in ['U','S']:
    print(k,[(b.instance.name if b.instance else 'RNA',b.data.shape) for b in fr.fieldOutputs[k].bulkDataBlocks if b.instance is None or b.instance.name in ('SSEG_01-1','CSEG_31-1','PT_36X15P2-1','FLANGE_SOLID-1')])
  if key in ['PX','PZ','ER02','W11','W25','W50','W25D07']:
   h=st.historyRegions['Assembly ASSEMBLY'].historyOutputs
   print([(z,len(h[z].data),h[z].data[-1])for z in ['GU1','GU90','GA90']])
   print(list(st.historyRegions.keys())[:6])
finally:db.close()
