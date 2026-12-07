"""Audit ALL 36 source archives (not just the previous selected channel list)."""
from pathlib import Path
import csv, hashlib, json, re, struct, zipfile
ROOT=Path(__file__).resolve().parent
C=json.loads((ROOT/'case_manifest.json').read_text())['cases']
def require(ok,msg):
    if not ok: raise ValueError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def get_member(path,member,expected,size=None):
    with zipfile.ZipFile(path) as z:
        b=z.read(member)
    require(sha(b)==expected.lower(),f'SHA mismatch: {path}:{member}')
    if size is not None: require(len(b)==size,'byte count')
    return b
def value(text,key):
    m=re.search(r'(?m)^\s*("[^"\r\n]*"|[^\s]+)[ \t]+'+re.escape(key)+r'(?=[ \t]|$)',text)
    require(m is not None,'missing input '+key)
    return m[1].strip('"')
def header(b):
    fid,w,n,nt,t0,dt=struct.unpack_from('<hhiidd',b)
    require(fid==4 and 1<=w<=128 and 1<=n<=5000 and nt==12001,'OUTB layout')
    off=28+8*n
    dl=struct.unpack_from('<i',b,off)[0]
    require(0<=dl<=100000,'description')
    off+=4+dl
    def fields(offset): return [b[offset+i*w:offset+(i+1)*w].decode('ascii').strip() for i in range(n+1)]
    names=fields(off); units=fields(off+(n+1)*w); dataoff=off+2*(n+1)*w
    require(len(b)==dataoff+2*n*nt and len(set(names))==len(names) and names[0]=='Time','OUTB exact layout')
    require(abs(t0-100)<1e-8 and abs(dt-.05)<1e-10,'time')
    return names,units,nt,t0,dt,dataoff
def main():
    out=Path('wind36-audit');out.mkdir(exist_ok=True)
    rows=[]
    for c in C:
        case=c['case_id']
        b=get_member(c['outb_archive'],c['outb_member'],c['outb_sha256'],c['outb_bytes'])
        n,u,nt,t0,dt,_=header(b)
        inp=get_member(c['turbsim_inp_archive'],c['turbsim_inp_member'],c['turbsim_inp_sha256']).decode('utf-8-sig')
        pointer=Path(c['bts_archive_path']).read_text()
        require('oid sha256:'+c['bts_sha256'] in pointer and 'size '+str(c['bts_bytes']) in pointer,'BTS LFS pointer identity '+case)
        expected={suffix:['RtAero'+k+suffix for k in ('Fx','Fy','Fz','Mx','My','Mz')] for suffix in ('h','i')}
        fields={k:value(inp,k) for k in ['WrADTWR','TimeStep','AnalysisTime','HubHt','GridHeight','NumGrid_Z','NumGrid_Y','URef','RandSeed1','IEC_WindType']}
        require(int(fields['RandSeed1'])==c['seed'] and abs(float(fields['URef'])-c['speed'])<1e-5,'TurbSim case identity '+case)
        rows.append(dict(case=case,outb_sha256=c['outb_sha256'],outb_channels=dict(zip(n,u)),samples=nt,dt=dt,t0=t0,tend=t0+(nt-1)*dt,hub_six_complete=all(x in n for x in expected['h']),global_six_complete=all(x in n for x in expected['i']),missing_global=[x for x in expected['i'] if x not in n],original_turbsim_fields=fields,bts_lfs_pointer_matches=True,bts_payload_retrieved=False,bts_sha256=c['bts_sha256'],full_tower_coverage_from_original_bts_header='NOT_VERIFIED'))
        print('OUTB_SOURCE_PASS',case,'hub6',rows[-1]['hub_six_complete'],'global6',rows[-1]['global_six_complete'],'WrADTWR',fields['WrADTWR'],flush=True)
    require(len(rows)==36 and len({r['case'] for r in rows})==36,'case count')
    (out/'receipt.json').write_text(json.dumps({'status':'SOURCE_HEADER_AUDIT_COMPLETE','cases':rows,'native_abaqus':'NOT_RUN','complete_global_six':sum(r['global_six_complete'] for r in rows),'complete_hub_six':sum(r['hub_six_complete'] for r in rows)},indent=2)+'\n')
    with (out/'status.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['case','samples','hub_six_complete','global_six_complete','WrADTWR','bts_lfs_pointer_matches','bts_payload_retrieved'])
        for r in rows:w.writerow([r['case'],r['samples'],r['hub_six_complete'],r['global_six_complete'],r['original_turbsim_fields']['WrADTWR'],r['bts_lfs_pointer_matches'],r['bts_payload_retrieved']])
    print('AUDIT_COMPLETE',len(rows),flush=True)
if __name__=='__main__':main()
