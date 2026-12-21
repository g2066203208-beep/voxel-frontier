"""Verify, never modify, the ODB-derived inventory. Set --archives to check the saved SHA-256 manifest."""
from pathlib import Path as P
import json,csv,sys,hashlib,numpy as np
here=P(__file__).resolve().parent
def sha(f):
    with f.open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
def write_table(name,rows):
    with (here/'results'/name).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def check(z,key,shape):
    data=z[key]
    assert data.shape==shape and np.isfinite(data).all(),(key,shape,data.shape)
def audit(base):
    reports=[];native=[];counts={}
    for tag in ['A','A120','B','B120','R','R120']:
        wd=base/tag;out=wd/'post';code=tag if tag.endswith('120')else tag+'100'
        assert (out/'finished.json').exists() and 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (wd/'cont.sta').read_text()
        files=sorted(out.glob('*_frames.csv'))
        counts[tag]=len(files)
        with np.load(out/'section_fields.npz',allow_pickle=False) as sec:
            for f in files:
                case=f.stem.split('_')[0]
                saved=tag=='R' and case=='F11'
                if saved:
                    sp=json.loads((out/'savedF_check.json').read_bytes())
                    assert sp['n_frames']==280 and sp['job_completed']==False and sp['following_step_frames']==0
                n=250 if case=='E07' else 280
                end=n-1-.005
                rows=list(csv.DictReader(f.open(encoding='utf8')))
                assert len(rows)==n and abs(float(rows[-1]['t_s'])-end)<.0001
                check(sec,case+'_t',(n,))
                for part in ['C','T','S']:
                    check(sec,case+'_'+part,(n,*sec['g_'+part].shape))
                with np.load(out/(case+'_reference.npz'))as r:
                    check(r,'rel',(n*200-200,4))
                    assert abs(r['t'][-1]-end)<.0001
                with np.load(out/(case+'_hist.npz'))as r:
                    check(r,'ds',(48,(n-1)*20+1,6))
                    assert abs(r['t'][-1]-end)<.0001
                with np.load(out/(case+'_points.npz'))as r:
                    check(r,'ds',(n,48,6))
                levels=0
                if tag.startswith('R'):
                    with np.load(out/(case+'_rings.npz')) as r:
                        check(r,'rel',(8,11161,2));assert abs(r['t'][-1]-end)<.0001
                        levels=len(r['h'])
                    peak=max([row for row in rows if float(row['t_s'])>=30],key=lambda rr:float(rr['plate_MPa']))
                    images=json.loads((here.parent/'viewerR'/('plates_'+case+'.json')).read_bytes())
                    image=next(q for q in images if q['file']==code+'_'+case+'.png')
                    assert abs(image['max_IP_MPa']-float(peak['plate_MPa']))<.001 and image['site']==peak['plate_site']
                    assert (here.parent/'viewerR'/image['file']).is_file()
                reports.append(dict(model=code,case=case,archive='incomplete_job_F11'if saved else 'dynamic',
                      job_success=not saved,step_data_complete=True,frames=n,end_s=end,RP_points=(n-1)*200,
                      IP_monitors=48,IP_points=(n-1)*20+1,section_sets=3,acceleration_rings=levels,
                      frames_sha256=sha(f)))
        if '--archives' in sys.argv:
            for kind in ['dynamic','history']+(['initial']if tag.startswith('A')else[])+(['incomplete_job_F11']if tag=='R'else[]):
                path=here.parent/'native'/code/(kind+'.json')
                m=json.loads(path.read_bytes());contents=m['contents_sha256']
                assert all(rec['verified_server_digest'] for rec in m['parts'])
                assert sum(q['size']for q in m['parts'])==m['bytes']
                src=out if kind=='history'else wd/'savedF' if kind=='incomplete_job_F11' else wd
                if kind=='history':assert sorted(contents)==sorted(p.name for p in out.glob('*.npz'))
                for name,sig in contents.items():
                    p=src/name;assert sha(p)==sig,(path.name,name)
                native.append(dict(model=code,archive=kind,parts=len(m['parts']),bytes=m['bytes'],compared_files=len(contents),
                           contents_match=True,server_parts_match=True,archive_sha256=m['sha256']))
        print(tag,counts[tag],flush=True)
    assert list(counts.values())==[5,5,4,4,2,2]
    (here/'results').mkdir(exist_ok=True)
    write_table('extraction.csv',reports)
    if native:write_table('archive_check.csv',native)
if __name__=='__main__':audit(P(sys.argv[1]))
