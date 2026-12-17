"""Create a separate full input copy by replacing only the verified flange part.
No Abaqus invocation. Keeps original loads, analysis steps, interfaces and materials.
Only CRLF/LF conventions are normalized for exact part comparison.
"""
import argparse,hashlib,json,re
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--source',type=Path,required=True);p.add_argument('--variant',choices=['G0','G20','G40'],required=True)
p.add_argument('--generated',type=Path,default=Path(__file__).resolve().parents[2]/'manuscript-history/2026-12-17-flange-improvement-prep')
p.add_argument('--out',type=Path,required=True);a=p.parse_args()
if a.out.exists() or a.out.with_suffix('.receipt.json').exists():p.error('Output exists; use an independent new name')
sha=lambda b:hashlib.sha256(b).hexdigest()
r=json.loads((a.generated/'receipt.json').read_text());raw=a.source.read_bytes();s=raw.decode('utf8').replace('\r\n','\n')
pattern=r'(?ims)^\*Part,\s*name=FLANGE_SOLID\s*\n.*?^\*End Part[^\n]*'
m=list(re.finditer(pattern,s));assert len(m)==1
m=m[0]
# G0 is the exact original part with line endings normalized by the generator.
# Validate its archived bytes first, then compare every original part character.
reference=(a.generated/'G0_flange_part.inp').read_bytes()
assert sha(reference)==r['files']['G0_flange_part.inp']['sha256']
canonical=reference.decode('utf8').replace('\r\n','\n').rstrip('\n')
assert m[0].rstrip('\n')==canonical,'Input flange differs from the analyzed native part beyond line endings'
name=a.variant+'_flange_part.inp';part=(a.generated/name).read_bytes();assert sha(part)==r['files'][name]['sha256']
new=s[:m.start()]+part.decode('utf8').replace('\r\n','\n').rstrip('\n')+s[m.end():]
assert re.sub(pattern,'<FLANGE_PART>',s)==re.sub(pattern,'<FLANGE_PART>',new)
a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(new,encoding='utf8')
receipt={'source':str(a.source.resolve()),'source_sha256':sha(raw),'canonical_original_part_sha256':sha(canonical.encode('utf8')),'original_part_match':'exact characters after CRLF-to-LF normalization','verified_G0_file_sha256':sha(reference),'variant':a.variant,'output':str(a.out.resolve()),'output_sha256':sha(a.out.read_bytes()),'only_flange_part_replaced':True,'source_steps_and_loads_preserved':True,'solver_invoked':False,'scope':'Geometry comparison copy, not a solved model. Native setup and choice of local/full structural analysis follow Codex overall route.'}
a.out.with_suffix('.receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
