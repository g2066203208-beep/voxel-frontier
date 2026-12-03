from pathlib import Path
import json,csv,hashlib,subprocess,argparse
def run(odb,deck,out):
 home=Path(__file__).resolve().parent
 identity=hashlib.sha256(deck.read_bytes()).hexdigest()
 record=next((r for r in json.loads((home/'verification.json').read_bytes()) if r['sha256']==identity),None)
 if record is None:raise ValueError('Unrecognized input file SHA-256')
 sta=odb.with_suffix('.sta')
 if not odb.is_file() or not sta.is_file():raise FileNotFoundError('ODB and companion STA are required')
 out.mkdir(parents=True,exist_ok=False)
 info={'odb':str(odb),'sha256':identity,'strands':record['strands'],'step':'ETM_EQ04','status':'incomplete'}
 if 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in sta.read_text(errors='replace'):
  extract=out/'native.json'
  subprocess.run(['cmd','/c','abaqus','python',str(home/'extract_full.py'),str(odb),str(deck),str(extract)],check=True)
  meta=json.loads(extract.read_bytes())['steps']
  if (all(meta[k]['field_reaches_end'] for k in ['PT_BALANCE','Gravity','GRAVITY_CHECK','ETM_EQ04']) and meta['MODAL_30']['frames']>=31):
   dest=out/'peaks.json'
   subprocess.run(['cmd','/c','abaqus','python',str(home/'native_scores.py'),str(odb),str(extract),'ETM_EQ04',str(dest)],check=True)
   calc=json.loads(dest.read_bytes())['formal']
   if calc['status']=='complete_window':
    ref=next(r for r in csv.DictReader((home/'mode-damping-comparison.csv').open(encoding='utf-8-sig')) if int(r['strands'])==record['strands'])
    info.update(status='completed_window',gravity_vertical_MN=meta['GRAVITY_CHECK']['vertical_sum_MN'],peaks=calc)
    info['relative_difference_pct']={d:{k:100*(calc[k]/float(ref[k+'_'+d])-1) for k in ['A_ms2','U_m','delta_MPa']} for d in ['one_percent','proportional']}
 (out/'comparison.json').write_text(json.dumps(info,indent=2))
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('odb',type=Path);ap.add_argument('inp',type=Path);ap.add_argument('fresh_directory',type=Path)
 args=ap.parse_args();run(args.odb.resolve(),args.inp.resolve(),args.fresh_directory.resolve())
