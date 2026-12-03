from odbAccess import openOdb
import csv,sys
o=openOdb(sys.argv[1],readOnly=True);s=o.steps['Release']
h=next(r.historyOutputs['U1'].data for r in s.historyRegions.values() if 'U1' in r.historyOutputs.keys())
with open(sys.argv[2],'w',newline='') as f:
 w=csv.writer(f);w.writerow(['t','U']);w.writerows(h)
o.close()
