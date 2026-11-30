"""R57A: isolated CLOAD blank-line experiment; no physics changes.
Run: python R57A_patch_cload.py HE_R56_NTM_PILOT.inp
"""
from pathlib import Path
import hashlib, json, re, sys
SOURCE_SHA = 'd01b3bc9fbdac9467cd6ebc0c418197c0b4032d7fba8228490ebe349af3be3b1'
def sha(b): return hashlib.sha256(b).hexdigest()
def patch(raw):
    lines=raw.splitlines(keepends=True)
    out=[]; blocks=[]; active=None; removed=[]
    for i,line in enumerate(lines,1):
        t=line.strip()
        if t.startswith(b'*') and not t.startswith(b'**'):
            active=None
            if re.match(rb'^\*Cload(?:,|$)',t,re.I):
                active={'header':t.decode('ascii'),'line':i,'data':[]}; blocks.append(active)
        if active is not None and not t:
            removed.append({'line':i,'block':active['header']}); continue
        if active is not None and t and not t.startswith(b'*'):
            cells=[x.strip() for x in t.split(b',')]
            if len(cells)!=3 or not cells[0] or cells[0]==b'0' or not re.fullmatch(rb'[1-6]',cells[1]):
                raise ValueError(f'Invalid CLOAD data at line {i}: {t!r}')
            float(cells[2].replace(b'D',b'E').replace(b'd',b'e'))
            active['data'].append(t.decode('ascii'))
        out.append(line)
    if len(blocks)!=150 or any(not b['data'] for b in blocks): raise ValueError('Expected 150 nonempty CLOAD blocks')
    if not any('R46_36_U_D3' in x['block'].upper() for x in removed): raise ValueError('Suspected blank line not found in R46_36_U_D3 block; inspect actual error, do not patch blindly')
    return b''.join(out),removed,blocks
def main():
    src=Path(sys.argv[1]); raw=src.read_bytes()
    if sha(raw)!=SOURCE_SHA: raise SystemExit('Input SHA mismatch. Use exact archived R56 NTM PILOT; no changes written.')
    result,removed,blocks=patch(raw)
    dst=src.with_name('HE_R57A_NTM_PILOT_CLOAD_BLANK_TEST.inp')
    with dst.open('xb') as f: f.write(result)
    receipt={'status':'SYNTAX_EXPERIMENT_NATIVE_NOT_RUN','source_sha256':sha(raw),'output_sha256':sha(result),'removed_blank_lines':removed,'cload_blocks':len(blocks),'cload_data_rows':sum(len(b['data']) for b in blocks),'physics_changed':False,'remaining_gates':['native Data Check','RNA inertia and beam section import','rebar design','flange and PT','output requests','equilibrium and modal damping']}
    dst.with_suffix('.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print(json.dumps(receipt,indent=2));print(dst)
if __name__=='__main__': main()
