"""Run on the compact tables in the evidence bundle. No Abaqus, NumPy or pandas required.
Rerun: python rank_controls.py . --verify and python recheck_groups.py . --verify.
Where the original 40 m/s data and extra 42 conditions differ in sampling, retain both scopes."""
import sys,io,csv,hashlib,math,statistics as st,collections,json
from pathlib import Path as P
from rank_controls import table,emit,close
assert __debug__
def group(d,p):
 idx=table(p/'condition_index.csv');hh=json.loads((p/'condition_index.json').read_text('utf8'))
 assert len(idx)==len({tuple(r[k]for k in ('wind','record','deg','onset_s'))for r in idx})==2982
 assert hashlib.sha256((p/'condition_index.csv').read_bytes()).hexdigest()==hh['index_sha256']
 assert [sum(int(r[k])for r in idx)for k in ['roster24','timing630','timing42']]==[2520,630,42]
 assert sum(int(r['roster24'])*int(r['timing630'])for r in idx)==210
 old=table(d/'controls.csv')
 ob=table(p/'yaw40r1/matched_frames.csv');cuts=table(p/'yaw40q1/moments.csv')
 assert len(old)==147 and len(ob)==3528 and len(cuts)==504
 extra=[];ab={}
 for section,obs in [('40_paired_native_grid',ob),('40_paired_cuts_025',cuts)]:
  for met in sorted(set(r['metric']for r in obs)):
   data=[r for r in obs if r['metric']==met]
   assert len(data)==168
   def id(r):return r['wind']+'_'+r['record']+'_r'+r['deg']+'_t'+r['onset_s']
   def when(r):return float(r.get('global_s')or r['WE_global_s'])
   assert len({id(x)for x in data})==168
   kmin=met in ('PT_low_MN','PTmin')
   lookup=min if kmin else max
   win=lookup(data,key=lambda r:float(r['WE']))
   prev=lookup([r for r in data if '_S02_YP20_'not in r['wind']],key=lambda r:float(r['WE']))
   prevbase,=[r for r in old if r['family']=='parked_screen40' and r['metric']==met]
   dt=win.get('dt_s','0.25')
   if section=='40_paired_cuts_025'or float(dt)<.25:close(prev['WE'],prevbase['value'])
   if section=='40_paired_cuts_025':
    for r in data:
     close(math.hypot(float(r['W_X'])+float(r['E_X']),float(r['W_Z'])+float(r['E_Z'])),r['WE'])
    ab[met]=id(win)
   extra.append(dict(family=section,metric=met,criterion='min' if kmin else 'max',n=168,case=id(win),dt_s=dt,value=win['WE'],unit=prevbase['unit'],time_global_s=when(win),old_subset_case=id(prev),old_subset_value=prev['WE'],winner_changed=int(id(win)!=id(prev)),original_126_grid_s=prevbase['dt_s'],original_126_value=prevbase['value']))
 emit(d,'additional_40_controls',extra)
 se=table(d/'seismic_inputs.csv')
 assert len(se)==63 and len({a['source_record']for a in se})==21 and len({a['event']for a in se})==14
 dc=table(d/'direct_checks.csv')
 assert len(dc)==12 and all(float(r['uniform_dt'])==.005 and r['errors']==r['solve_warnings']=='0' and int(r['accepted_peaks'])==18 and r['drive'] and int(r['actual_monitor_components'])==3456000 for r in dc)
 ev=table(d/'events.csv')
 counts=collections.Counter(r['family'] for r in ev)
 assert counts['wind_common']==28*18 and counts['wind25_fine']==12*18
 areas=['U158_m','A158_mps2','S01_VM_MPa','inner_VM_MPa','outer_VM_MPa','C31_S1_MPa','PTmin_MPa','PTsum_max_MN','FL_dM_MNm','base_dM_MNm']
 pairs=table(d/'effects.csv');assert len(pairs)==54
 ranks=table(d/'timing.csv');assert len(ranks)==12
 print('Checked 2982 reference-point identifiers, 210 common IDs, 147 fixed-scope controls, 24 separate comparisons, 12 newly checked wind records.')
 print('Updated 40 m/s maxima',ab)
 print('Controls changed by the additional 42 at common dt:',[(x['family'],x['metric'])for x in extra if x['winner_changed']])
if __name__=='__main__':
 d=P(sys.argv[1]);group(d,d if (d/'condition_index.csv').exists()else d.parent)
