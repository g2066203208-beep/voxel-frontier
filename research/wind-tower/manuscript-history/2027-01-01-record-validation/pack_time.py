"""Pack read-only numeric evidence of timing/force comparisons."""
from pack90 import *
def pack(m):
 files=[P(m+'_'+name+'.csv')for name in [
   'outcomes','severity','four_readings','time_choices','time_groups','phase_loss','phase_clocks','phase_fields']]
 assert all(f.is_file()for f in files)
 assert len(list(csv.DictReader(open(files[0]))))==36
 assert len(list(csv.DictReader(open(files[3]))))==402
 if m=='A90':
  tag=m+'_W25_30_8R02_whole'
  proof=j(tag+'.json')
  for ext,h in proof['sha256'].items():assert sha(P(tag+ext))==h
  files.extend([P(tag+t)for t in ['.json','.csv.gz','_ticks.csv']])
 archive('timing_'+m+'.zip',files,False)
if __name__=='__main__':
 for k in sys.argv[1:]:pack(k)