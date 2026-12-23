"""Create checked TurbSim candidate inputs, without invoking a solver."""
from pathlib import Path
import csv,json,hashlib,re,sys,subprocess
from collections import Counter

def sha(b): return hashlib.sha256(b).hexdigest()
def gitblob(b): return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()

def field(s,k):
    a=re.findall(r'(?m)^[ \t]*("[^"\r\n]*"|[^ \t\r\n]+)[ \t]+'+re.escape(k)+r'(?=[ \t]|$)',s)
    assert len(a)==1,(k,a)
    return a[0]

def replace(s,k,v):
    field(s,k)
    pat=r'(?m)^([ \t]*)(?:"[^"\r\n]*"|[^ \t\r\n]+)([ \t]+'+re.escape(k)+r'(?=[ \t]|$)[^\r\n]*)'
    s,n=re.subn(pat,lambda m:m[1]+str(v)+m[2],s)
    assert n==1,(k,n)
    assert field(s,k)==str(v)
    return s

def generate(matrix,repo,out):
    rows=list(csv.DictReader(matrix.open(encoding='utf-8',newline='')))
    assert len(rows)==324 and len({r['id'] for r in rows})==324
    assert Counter(r['model'] for r in rows)=={'NTM':204,'1ETM':96,'1EWM1':12,'1EWM50':12}
    assert len({r['field_id'] for r in rows})==312
    assert sum(r['status']=='REUSE_VERIFIED_51240342314' for r in rows)==2
    assert sum(r['status']=='PILOT' for r in rows)==2
    assert sum(r['status']=='HOLD_CONTROL_BOUNDARY' for r in rows)==33
    out.mkdir(parents=True,exist_ok=False)
    (out/'inputs').mkdir()
    templates={}
    for model,blob in [('NTM','bfe1bdb8fa4d2a990fa7bfce030e64f7f84a4b1e'),('1ETM','9c4d2ace1b7195ee7db50161cca3d04521ab3d1d')]:
        p='public/thesis-studio/wind-figures/native/native-full-19.20214-'+model+'/case.inp'
        raw=subprocess.check_output(['git','-C',str(repo),'show','HEAD:'+p])
        assert gitblob(raw)==blob,(p,gitblob(raw))
        templates[model]=(raw.decode('utf-8-sig'),blob)
    fields={}
    for row in rows:
        m=row['model'];v=float(row['speed_mps']);p=m.startswith('1EWM')
        assert abs(float(row['inflow_angle_deg'])-8)<1e-10
        if p:
            assert (v,m,float(row['profile_exp']),abs(int(row['yaw_deg']))) in [(40,'1EWM1',.11,20),(50,'1EWM50',.11,8)]
            target=.11*v
        else:
            assert int(row['yaw_deg'])==0 and float(row['profile_exp'])==.2 and 4<=v<=25
            target=.16*(.75*v+5.6) if m=='NTM' else 2*.16*(.072*8*(v/2-4)+10)
        assert abs(target-float(row['sigma_target_mps']))<1e-10
        template,blob=templates['1ETM' if m=='1ETM' else 'NTM']
        params={'RandSeed1':int(row['seed']),'IEC_WindType':'"'+m+'"','URef':row['speed_mps'],
                'VFlowAng':8,'HFlowAng':0,'WindProfileType':'"PL"','PLExp':row['profile_exp'],'ScaleIEC':1}
        if p:params['InCDec1']='"default"'
        elif m=='1ETM':params['ETMc']=2
        s=template
        for k,val in params.items():s=replace(s,k,val)
        for k,val in {'NumGrid_Z':'51','NumGrid_Y':'51','TimeStep':'0.05','AnalysisTime':'700',
                      'UsableTime':'"ALL"','HubHt':'161.368806','RefHt':'161.368806',
                      'GridHeight':'200','GridWidth':'200','TurbModel':'"IECKAI"',
                      'IECstandard':'"1-Ed3"','IECturbc':'"A"','WrADTWR':'True','WrADFF':'True'}.items():
            assert field(s,k)==val,(k,field(s,k),val)
        assert len(s.splitlines())==len(template.splitlines())
        raw=s.encode('utf-8')
        name=row['field_id']
        entry=dict(field_id=name,sha256=sha(raw),template_git_blob=blob,
                   URef=v,model=m,seed=int(row['seed']),target_sigma_mps=target,params=params)
        if name in fields:
            assert fields[name]==entry
        else:
            (out/'inputs'/(name+'.inp')).write_bytes(raw);fields[name]=entry
    assert len(fields)==312
    (out/'manifest.json').write_text(json.dumps(dict(status='INPUTS_GENERATED_NOT_SOLVED',
        candidate_rows=324,unique_fields=312,fields=fields,case_status=Counter(r['status'] for r in rows),
        source_commit='617f15d48c15bbdc6d715b50490b20ae61ecf6b2',
        matrix_sha256=sha(matrix.read_bytes())),indent=2)+'\n')
    (out/'candidate_matrix.csv').write_bytes(matrix.read_bytes())
    print('PREPARED: 324 candidate rows, 312 distinct TurbSim input files; zero native solves in generation.')
if __name__=='__main__':generate(*map(Path,sys.argv[1:]))
