import zipfile,hashlib,pathlib,re,csv,io,json,math
import argparse
P=pathlib.Path
parser=argparse.ArgumentParser()
parser.add_argument('parent',type=P,help='Exact archived A100 run.inp or A100 release ZIP')
parser.add_argument('output',type=P,help='New isolated output directory')
args=parser.parse_args()
out=args.output.resolve()
out.mkdir(parents=True,exist_ok=False)
sha=lambda b:hashlib.sha256(b).hexdigest()
if args.parent.suffix.lower()=='.zip':
    assert sha(args.parent.read_bytes())=='4cfbd61e7c029df2d85efc1f0b421cb73fca0f76e3b755fdb075da28530bfa62'
    with zipfile.ZipFile(args.parent) as z:
        hits=[n for n in z.namelist() if n.lower().endswith('run.inp')]
        assert len(hits)==1,hits
        data=z.read(hits[0])
else:
    data=args.parent.read_bytes()
assert sha(data)=='d861b30815e11ca2079ff58bede38cf8cac147ced540078c7c34f55fae6773fd',sha(data)
s=data.decode('ascii').replace('\r','')
prefix,tail=s.split('*Step, name=E07, perturbation',1)
e07,rest=tail.split('*End Step',1)
assert '*Modal Dynamic, CONTINUE=NO' in e07 and '*Cload' not in e07
assert re.search(r'(?m)^0\.005,248\.995$',e07)
assert '*Base Motion, dof=1, type=ACCELERATION, amplitude=PE_X' in e07 and '*Base Motion, dof=3, type=ACCELERATION, amplitude=PE_Z' in e07
assert prefix.count('*Step,')==3
# Only remove prior pilot's external load amplitude definitions, preserve all initial-state cards.
clean,count=re.subn(r'(?im)^\*Amplitude, name=(?:PE_[XZ]|CE_[XZ]|V(?:19|09)_[^,\n]+),[^\n]*\n[^*]+','',prefix)
assert count==304,count
assert clean.count('*Step,')==3 and clean.count('*Equation')==108
# Put replacement amplitudes before first analysis step, as in original construction script.
folder=P(__file__).resolve().parent/'selected-waveforms'/'TCU068'
source_meta=json.loads((folder/'SOURCE.json').read_text())
vals=[]
for name in ['TCU068_E.txt','TCU068_N.txt']:
    b=(folder/name).read_bytes()
    expected=next(x['sha256'] for x in source_meta['files'] if x['name']==name)
    assert sha(b)==expected
    rows=list(csv.reader(io.StringIO(b.decode('utf8'))))
    assert len(rows)==19001
    t=[float(row[0]) for row in rows[1:]]
    a=[float(row[1])/100 for row in rows[1:]]
    assert all(abs(v-i*.005)<1e-8 for i,v in enumerate(t))
    assert all(math.isfinite(v) for v in a)
    vals.append(a if name.endswith('_E.txt') else [-v for v in a])
scale=.9228498855303817
scaled=[[x*scale for x in a] for a in vals]
amps=''
for axis,series in zip('XZ',scaled):
    amps+='*Amplitude, name=TCU068_'+axis+', time=STEP TIME\n'+''.join(f'{i*.005:.3f},{v:.14e}\n' for i,v in enumerate(series))
assert '*Step, name=PT_BALANCE' in clean
made=clean.replace('*Step, name=PT_BALANCE',amps+'*Step, name=PT_BALANCE',1)
assert made.replace(amps,'')==clean
step=e07.replace('0.005,248.995','0.005,94.995').replace('amplitude=PE_X','amplitude=TCU068_X').replace('amplitude=PE_Z','amplitude=TCU068_Z')
step='*Step, name=E_TCU068_I7R, perturbation'+step+'*End Step\n'
deck=(made+step).encode('ascii')
assert deck.count(b'*Modal Dynamic')==1 and deck.count(b'*Base Motion')==2 and deck.count(b'*Step,')==4
assert b'amplitude=PE_' not in deck and b'amplitude=CE_' not in deck
assert deck.count(b'*Equation')==108
with (out/'input.inp').open('wb') as f:f.write(deck)
with (out/'base_motion_mps2.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['t_s','A_X_mps2','A_Z_mps2'])
    w.writerows((i*.005,x,y) for i,(x,y) in enumerate(zip(*scaled)))
meta={'status':'PREPARED only; no Abaqus solve in this workflow','parent_asset_id':913205841,'parent_zip_sha256':'4cfbd61e7c029df2d85efc1f0b421cb73fca0f76e3b755fdb075da28530bfa62','parent_deck_sha256':sha(data),'deck_sha256':sha(deck),'unchanged_structure_and_initial_state_sha256':sha(clean.encode()),'new_step':'E_TCU068_I7R','old_external_amplitudes_removed':count,'modal_dynamic_steps':1,'base_motions':2,'scale':scale,'orientation':'E -> global X; -N -> global Z (original model Z points south)','duration_s':94.995,'dt_s':.005,'sample_count':19000,'PGA_mps2':[max(map(abs,a)) for a in scaled],'source_sha256':source_meta['files'],'note':'Retain original A100 30-mode model, PT_BALANCE and gravity, damping and history output. Do not alter stiffness or use new OpenFAST candidate in Abaqus. Native local solver required; data check then run this one job only, report ODB/STA/MSG and relative/absolute response.'}
(out/'preflight.json').write_text(json.dumps(meta,indent=2)+'\n')
print(json.dumps(meta,indent=2))
