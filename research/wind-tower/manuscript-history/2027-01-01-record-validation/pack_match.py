from pack90 import archive,P
from check_match import main
main()
import check_match_terms
import sys
if __name__=='__main__':
 files=['check_match.py','check_match_terms.py','matched_fields.csv','matched_parts.csv','paired_window_check.csv','paired_window_check.json']
 for m in ['A90','S90']:
  files.extend([m+'_W50_30_8F03_whole'+ext for ext in ['.json','.csv.gz','_ticks.csv']])
 archive('matched_readings.zip',[P(n)for n in files],False)
 if len(sys.argv)>1:
  name=sys.argv[1];bundle=[P(name+'_'+k+'.csv')for k in ['readings','counts','windows','groups']]
  for c in ['A90','S90','B90','T90']:
   for w in ['W11','W25','W50']:
    bundle.extend(P(c+'_'+w+'_'+q+'.csv')for q in ['overlap','simultaneous'])
   bundle.extend([P(c+'_all_cases.csv'),P(c+'_time_choices.csv')])
  archive('common_time_4.zip',bundle+[P('matched_times.py')],False)
