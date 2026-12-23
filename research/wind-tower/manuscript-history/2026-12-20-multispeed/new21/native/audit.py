"""Validate all draft release receipts against the extracted numerical evidence."""
import sys,json
from pathlib import Path as P
d=P(__file__).resolve().parent
sys.path.insert(0,str(d))
from verify import validate
def load(p):return json.loads(p.read_bytes())
rows=[];all_ids=set();steps=0
for f in sorted(d.glob('*/*.json')):
    validate(f)
    data=load(f)
    parts=data['parts']
    for part in parts:
        assert part['id']not in all_ids and part['state']=='uploaded' and part['draft']
        all_ids.add(part['id'])
    tag=f.parent.name;contents=data['contents_sha256']
    if tag[0] in 'AB':
        c=load(d.parent/('results'+tag[0])/(tag[1:]+'_completion.json'))
        if f.stem=='dynamic':
            assert contents=={'cont.inp':c['restart_input_sha256'],'cont.odb':c['dynamic_odb_sha256'],'cont.sta':c['sta_sha256']}
            counts=list(c['step_samples_including_zero'].values())
            assert sorted(counts)==([49800]if tag.startswith('A')else[])+[55800]*4
            steps+=len(counts)
            assert 'COMPLETED SUCCESSFULLY' in c['sta_exit']
            assert c['model_sha256']==load(d.parent/'solve'/tag/'model.json')['sha256']
            a=load(d/('A'+tag[1:])/'initial.json')
            assert c['gravity_odb_sha256']==a['contents_sha256']['run.odb']
        if f.stem=='history':assert c['history_sha256']==contents
    else:
        key='native-full-'+tag[1:]+'-NTM'
        rec=load(d.parent/'wind'/key/'transfer.json')
        for name,k in [('.npz','loads'),('/case.bts','bts'),('/case/DTU_10MW_RWT.outb','outb'),('/paired_endpoint_loads.npz','endpoint')]:
            assert contents[key+name]==rec[k+'_sha256']
    rows.append(dict(path=f.relative_to(d).as_posix(),sha256=data['sha256'],bytes=data['bytes'],parts=len(parts),inputs=len(contents)))
assert len(rows)==12 and steps==18
report=dict(independent_modal_dynamic_steps=steps,archives=rows,bytes=sum(v['bytes']for v in rows),volumes=len(all_ids),scope='GitHub server digest receipts matched to local computed inputs, raw dynamic databases, status and extracted arrays. No repeat download of all volumes. Model packages are recorded separately.')
print(steps,report['bytes'],len(all_ids))
(d/'receipts.json').write_text(json.dumps(report,indent=2),encoding='utf8')
