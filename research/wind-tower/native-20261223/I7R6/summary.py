from pathlib import Path
import csv, json, math, hashlib, sys
from collections import Counter
def load(p):return json.loads(p.read_bytes())
def summarise(d,key,name):
 info=load(d/'extracted/summary.json')
 raw=load(d/'preflight.json')
 inp=d/('run.inp' if key!='TCU068' else name+'_I7R.inp')
 assert hashlib.sha256(inp.read_bytes()).hexdigest()==raw['deck_sha256']
 assert info['ring_output_complete']
 with (d/'extracted/ring_outputs.csv').open() as f:
  counts=Counter(r['set'] for r in csv.DictReader(f))
 assert len(counts)==36 and set(counts.values())=={info['field_frames']}
 plate=load(d/'plate_peaks_MPa_s_el_ip.json')
 assert len(plate)==48
 with (d/'extracted/joint_frames.csv').open() as f:rows=list(csv.DictReader(f))
 assert len(rows)==info['field_frames']
 peak=max(rows,key=lambda r:float(r['flange_total_VM_MPa']))
 vm=float(peak['flange_total_VM_MPa'])
 return dict(record=key,model=name,points=info['history_samples'],last_s=info['history_last_s'],frames=len(rows),U_m=info['top_U_horizontal_peak_m'],A_mps2=info['top_A_absolute_horizontal_peak_mps2'],flange_MPa=vm,flange_s=peak['t_s'],element=peak['flange_element'],ip=peak['flange_ip'],radius_m=peak['flange_radius_m'],outer_MPa=max(float(r['outer_total_VM_MPa']) for r in rows),plate48_MPa=plate[0][0],PEEQ0=info['initial']['flange_PEEQ_max'],stress_over_yield=vm/(315 if name=='A100' else 295),deck_sha256=raw['deck_sha256'],odb_sha256=(d/'odb.sha256').read_text().strip())
out=[]
for key in ['TCU068','EQ04','EQ05','EQ02','EQ06','EQ01','EQ07']:
 for name in ['A100','IR120']:
  d=Path('../'+('A100_OneClick' if name=='A100' else 'IR120_TCU068')) if key=='TCU068' else Path(key+'_'+name)
  if key!='TCU068' and (not (d/'post.status').exists() or (d/'post.status').read_text().strip()!='True'):continue
  out.append(summarise(d,key,name))
with open('verified.csv.tmp','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=out[0].keys());w.writeheader();w.writerows(out)
Path('verified.csv.tmp').replace('verified.csv')
print('Verified',len(out),'of 14')


