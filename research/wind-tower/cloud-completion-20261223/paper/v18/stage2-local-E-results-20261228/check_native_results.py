from pathlib import Path
import json,csv,re,hashlib
root=Path(__file__).resolve().parent
assert root.drive.upper()=='D:' and __debug__
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):
    h=hashlib.sha256()
    with p.open('rb')as f:
        while a:=f.read(1024*1024):h.update(a)
    return h.hexdigest()
rows=[]
for j in load(root/'inputs.json')['jobs']:
    c=j['job']
    d=root/c
    r=load(d/'verified_solve.json')
    o=load(d/'out/readback.json')
    msg=(d/'run.msg').read_text(errors='replace')
    sta=(d/'run.sta').read_text(errors='replace')
    log=(d/'solve.log').read_bytes().replace(b'\x00',b'').decode('utf-8',errors='replace')
    assert 'Abaqus JOB run COMPLETED' in log and 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in sta
    assert not (d/'run.lck').exists() and r['errors']==r['warnings_during_analysis']==0
    assert re.search(r'\b12\s+WARNING MESSAGES DURING USER INPUT PROCESSING',msg)
    assert re.search(r'\b0\s+WARNING MESSAGES DURING ANALYSIS',msg) and re.search(r'\b0\s+ERROR MESSAGES',msg)
    assert sha(d/'run.inp')==j['sha256']==r['input_sha256']==o['run_inp_sha256']
    assert sha(d/'run.odb')==r['odb_sha256'].lower()==o['source_sha256'].lower()
    assert r['size']==(d/'run.odb').stat().st_size
    assert o['mode_count']==30 and o['frames']==541 and o['common_field_frames']==421
    assert o['common_history_samples']==2101 and o['common_RNA_samples']==21000
    assert o['stress_overlap_values']==155808 and o['stress_overlap_max_abs_diff_Pa']==0
    incs=[line.split()for line in sta.splitlines()if line.lstrip().startswith('4 ')];assert int(incs[-1][1])==26999,incs[-1]
    elapsed=float(re.search(r'WALLCLOCK TIME \(SEC\)\s*=\s*([0-9.]+)',msg.rsplit('JOB TIME SUMMARY',1)[-1])[1])
    rows.append(dict(job=c,version='Abaqus/Standard 2025',E_GPa=j['E_Pa']/1.e9,complete=r['status'],command=r['command'],
        completed_local=r['time'],msg_wall_sec=elapsed,input_warnings=12,analysis_warnings=0,errors=0,attempts=2 if c=='EC31_99' else 1,
        cleared_free_lists='clearing Free lists' in log,modal_increments=int(incs[-1][1]),steps_mode_count=30,field_frames=541,common_frames=421,
        history_samples=2101,RNA_samples=21000,matching_components=155808,max_gap_Pa=0,INP=j['sha256'],ODB_bytes=r['size'],
        ODB_sha256=r['odb_sha256'].lower(),local_npz=o['local_sha256'],initial_npz=o['initial_sha256'],msg_sha=sha(d/'run.msg'),sta_sha=sha(d/'run.sta')))
assert [r['msg_wall_sec'] for r in rows]==[417.,410.,337.,257.]
print(len(rows),sum(r['matching_components'] for r in rows),sum(r['msg_wall_sec'] for r in rows))
with (root/'native_results.csv').open('x',newline='',encoding='utf-8-sig')as out:
    w=csv.DictWriter(out,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
