"""Compare reduced-order and native responses using the same response variables, case and time window."""
from pathlib import Path
import argparse,csv,hashlib,json,re,subprocess,sys
FIELDS=('U_m','A_ms2','delta_MPa')
def compare(reference,candidate):
 if candidate.get('status')!='complete_window':return dict(status='incomplete',candidate_status=candidate.get('status'))
 return dict(status='compared',metrics={k:dict(reference=float(reference[k]),candidate=float(candidate[k]),difference=float(candidate[k])-float(reference[k]),relative_pct=100*(float(candidate[k])/float(reference[k])-1) if float(reference[k]) else None) for k in FIELDS})
def native(odb,deck,output):
 w=Path(__file__).resolve().parent
 fingerprint=hashlib.sha256(deck.read_bytes()).hexdigest()
 src=next((x for x in json.loads((w/'formal_manifest.json').read_bytes()) if x['sha256']==fingerprint),None)
 if src is None:raise ValueError('Input fingerprint differs from all three verified decks.')
 job=src['job'];wind,eq=job.split('_');wind='1ETM' if wind=='ETM' else wind
 output.mkdir(parents=True,exist_ok=True)
 stem=output/(job+'_extract.json')
 if stem.exists() or (output/(job+'_indicators.json')).exists():raise FileExistsError('Choose a fresh output directory to keep previous solver receipts.')
 sta=odb.with_suffix('.sta')
 if not sta.exists() or 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' not in sta.read_text(errors='replace'):
  return dict(job=job,status='incomplete',reason='Missing successful native analysis termination record.')
 # Output identity and run paths must correspond to the same as-submitted deck.
 subprocess.run(['cmd','/c','abaqus','python',str(w/'extract_full.py'),str(odb),str(deck),str(stem)],check=True)
 meta=json.loads(stem.read_bytes())
 if meta['steps'][job]['field_reaches_end']!=True or any(meta['steps'][k]['field_reaches_end']!=True for k in ['PT_BALANCE','Gravity','GRAVITY_CHECK']) or meta['steps']['MODAL_30']['frames']<31:return dict(job=job,status='incomplete')
 dest=output/(job+'_indicators.json');subprocess.run(['cmd','/c','abaqus','python',str(w/'native_scores.py'),str(odb),str(stem),job,str(dest)],check=True)
 actual=json.loads(dest.read_bytes())['formal'];ref=next(r for r in csv.DictReader((w/'matched_windows.csv').open(encoding='utf-8-sig')) if r['wind']==wind and r['eq']==eq)
 comparison=compare(ref,actual)
 return dict(job=job,sha256=fingerprint,gravity_vertical_MN=meta['steps']['GRAVITY_CHECK']['vertical_sum_MN'],comparison=comparison,physical_review='Check force and moment balance, strand force dispersion, equilibrium quality, modal correspondence and peak resolution before accepting.')
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('odb',type=Path);ap.add_argument('inp',type=Path);ap.add_argument('output',type=Path);a=ap.parse_args();r=native(a.odb.resolve(),a.inp.resolve(),a.output.resolve());(a.output/'comparison.json').write_text(json.dumps(r,indent=2),encoding='utf8')
