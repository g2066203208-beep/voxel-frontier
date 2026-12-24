"""Prepare signed, simultaneous wind and dual-horizontal earthquake load candidates.
Original 126 BF8 research combinations, fixed onset 30 s, 15/24 ETM. This is not
normative design combination approval. No Abaqus is invoked. Deduplicate exact input pairs.
"""
from pathlib import Path as P
import argparse,hashlib,io,json,re,shutil,zipfile
import numpy as np
import prepare_output_v2 as ov
EXPECTED={15:('3c158858a6d8decf8c783cd58422dd5452f674b75cb49466559721c4b9403310','a0dd0fb7d7b23c8b33dcfa35d7389d2025b8a8fc68f2a67ec96fd41351c04e5d'),24:('0f111b0418aed296efdf513eb01960c32e1974b4dba154f91ce11ed4aa67c9d5','474e05a767a6f85385a154ae957a97380083c95212df711229cfe8fffdd13731')}
START=30.;DT=.005

def load_etm(src,speed):
    zh,nh=EXPECTED[speed];p=src/('raw_transfer_%d_mps.zip'%speed)
    assert ov.fsha(p)==zh
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None
        for n in z.namelist():
            if n.endswith('.npz'):
                b=z.read(n)
                if ov.sha(b)==nh:return b
    raise ValueError('Verified mapped NPZ not found: %s'%p)

def shifted(mod,raw,source_row):
    a,b=mod.amplitude(raw,'PE_X'),mod.amplitude(raw,'PE_Z');t=np.arange(int(source_row['npts']))*DT
    assert np.array_equal(a[:,0],b[:,0]) and len(a)==len(t) and np.max(abs(t-a[:,0]))<1e-8
    assert abs(t[-1]-float(source_row['end_time_s']))<1e-8
    assert abs(abs(a[:,1]).max()-float(source_row['PGA_X_mps2']))<1e-8 and abs(abs(b[:,1]).max()-float(source_row['PGA_Z_mps2']))<1e-8
    tt=np.r_[0.,START-DT,START+t];xx=np.r_[0.,0.,a[:,1]];zz=np.r_[0.,0.,b[:,1]]
    assert np.all(np.diff(tt)>0)
    def amp(n,v):
        buf=io.StringIO();buf.write('*Amplitude, name='+n+', time=STEP TIME\n');np.savetxt(buf,np.c_[tt,v],fmt=['%.3f','%.16e'],delimiter=',');return buf.getvalue().encode('ascii')
    block=amp('PE_X',xx)+amp('PE_Z',zz)
    c,d=mod.amplitude(block,'PE_X'),mod.amplitude(block,'PE_Z');assert np.array_equal(c[:,1],xx) and np.array_equal(d[:,1],zz) and np.max(abs(c[:,0]-tt))<1e-8
    return block,float(tt[-1]),dict(first_AX=float(a[0,1]),first_AZ=float(b[0,1]),pre_onset_linear_transition_s=DT if (a[0,1]!=0 or b[0,1]!=0) else 0.)

def assemble(pkg,mod,model,name,end,wb,eb,profile='fine'):
    core=pkg/'core';base=(core/(model+'_base.inp')).read_bytes();assert ov.sha(base)==ov.CORE_SHA[model]
    step=(core/(model+'_wind.txt')).read_text('ascii');i=re.search(r'(?im)^\*Output, field, op=NEW, frequency=\d+\s*\n',step);assert i
    body=step[:i.start()];body,n=re.subn(r'(?m)^0\.005,278\.995\s*$',f'0.005,{end:.3f}',body);assert n==1
    hit=body.index('*Cload');body=body[:hit]+'*Base Motion, dof=1, type=ACCELERATION, amplitude=PE_X\n*Base Motion, dof=3, type=ACCELERATION, amplitude=PE_Z\n'+body[hit:]
    c=re.findall(r'(?im)^\*Cload, op=NEW, amplitude=V19_(.+)\n([^*]+)',body);assert len(c)==150 and mod.norm('\n'.join(x+'\n'+y for x,y in c))==mod.CLOAD_SHA
    assert body.count('*Base Motion')==2 and body.count('*Modal Dynamic')==1
    assert wb.count(b'*Amplitude,')==150 and eb.count(b'*Amplitude,')==2
    first=base.replace(b'*Step, name=PT_BALANCE',wb+eb+b'*Step, name=PT_BALANCE',1)
    assert first.replace(wb+eb,b'',1)==base
    suffix=('*Step, name='+name+', perturbation'+body+ov.dynamic_output(profile)+'*End Step\n').encode('ascii')
    deck=first+suffix
    assert deck.count(b'*Step,')==4 and deck.count(b'*End Step')==4 and deck.count(b'*Equation')==108
    assert deck.count(b'*Cload')==150 and deck.count(b'*Base Motion')==2 and deck.count(b'*Amplitude,')==152
    return deck

def make_package(seismic,etm,source,out,only_speed=None):
    out.mkdir(parents=True,exist_ok=False);(out/'inputs').mkdir();(out/'eq').mkdir();shutil.copytree(seismic/'core',out/'core');shutil.copy2(seismic/'prepare_native.py',out/'prepare_native.py')
    for n in ('prepare_output_v2.py','prepare_combined_v2.py','extract_full_v2.py','RUN_CHECK.ps1'):
        q=P(__file__).parent/n
        if q.is_file():shutil.copy2(q,out/n)
    mod=ov.checked_module(out);rows=ov.rows(source/'63_input_manifest.csv');assert len(rows)==63
    stats=json.loads((source/'exact_spectrum_summary.json').read_text(encoding='utf8'));groups={x['scenario']:x for x in stats['groups']}
    assert len(groups)==9 and all(g['pass_20pct'] for g in groups.values())
    eq={};alias=[]
    for r in rows:
        zpath=source/r['archive'];assert ov.fsha(zpath)==groups[r['scenario']]['archive_sha256']
        with zipfile.ZipFile(zpath) as z:raw=z.read(r['member'])
        h=ov.sha(raw);assert h==r['member_sha256']
        if h not in eq:
            block,end,first=shifted(mod,raw,r);p='eq/'+h+'.inc';(out/p).write_bytes(block);eq[h]=(p,ov.sha(block),end,first)
        alias.append(dict(scenario=r['scenario'],record_id=r['record_id'],source_record=r['source_record_key'],raw_eq_sha256=h))
    assert len(eq)==41
    screen=ov.rows(source/'BF8_126_ETM_combined_screen.csv');assert len(screen)==126
    sr={(r['scenario'],r['record_id'],int(r['speed_mps'])):r for r in screen};assert len(sr)==126
    priority={}
    for sc in groups:
        for speed in (15,24):
            rr=[r for r in screen if r['scenario']==sc and int(r['speed_mps'])==speed]
            assert len(rr)==7
            for k in ('combined_top_U_peak_m','combined_top_A_peak_mps2','combined_max_PT_increment_MPa'):
                r=max(rr,key=lambda x:float(x[k]));priority.setdefault((sc,r['record_id'],speed),[]).append(k)
    aa=[];queue=[];done=set();names=list(mod.js(out/'core/mapping.json'));speeds=[only_speed] if only_speed else [15,24]
    for speed in speeds:
        raw=load_etm(etm,speed);t,v=mod.wload(raw,names);wb=mod.wind_block(t,v,names);wfile='inputs/U%d_1ETM.npz'%speed;(out/wfile).write_bytes(raw)
        for a in alias:
            h=a['raw_eq_sha256'];ep,eh,end,first=eq[h];eb=(out/ep).read_bytes();assert ov.sha(eb)==eh and end<=t[-1]
            cid='C_U%d_%s'%(speed,h[:12]);sc=a['scenario'];rec=a['record_id'];rs=sr[sc,rec,speed]
            aa.append(dict(**a,speed_mps=speed,case_id=cid,wind_sha256=ov.sha(raw),shifted_eq_sha256=eh,onset_s=START,end_s=end,priority_metrics=';'.join(priority.get((sc,rec,speed),[])),BF8_U_m=rs['combined_top_U_peak_m'],BF8_A_mps2=rs['combined_top_A_peak_mps2'],BF8_PT_increment_MPa=rs['combined_max_PT_increment_MPa'],**first))
            if cid in done:continue
            done.add(cid)
            for model in ov.MODELS:
                name=cid;d=assemble(out,mod,model,name,end,wb,eb)
                queue.append(dict(case_id=cid,model=model,kind='combined',step=name,duration_s=end,event_onset_s=START,wind_file=wfile,wind_sha256=ov.sha(raw),eq_file=ep,eq_sha256=eh,deck_sha256=ov.sha(d),deck_bytes=len(d),profile='fine',field_interval_s=.05,native_datacheck=False,native_solve=False))
        print('verified all unique combinations for',speed,flush=True)
    assert len(aa)==63*len(speeds) and len(done)==41*len(speeds) and len(queue)==82*len(speeds)
    ov.table(out/'aliases.csv',aa);ov.table(out/'queue.csv',queue);ov.dump(out/'completion.json',dict(nominal_load_combinations=len(aa),unique_load_combinations=len(done),candidate_decks=len(queue),priority_unique_load_combinations=len({r['case_id'] for r in aa if r['priority_metrics']}),native_datacheck=False,native_solve=False,scope='Signed simultaneous reference research input, one-way ETM+EQ, onset 30 s; nonzero first sample linearly introduced over preceding 0.005 s. Prior BF8 screen used event response superposition; compare native output within event window, not assume pointwise equality. No code-compliant occurrence probability or design combination factor asserted.'))
    (out/'README.txt').write_text('Use prepare_combined_v2.py materialize --package . --case <case_id> --model A100 --dest D:/WT52/new_case. Use aliases.csv for scenario/record identity, priority_metrics for existing BF8 control screening. Each selected job writes a standalone INP, actual shifted acceleration CSV, geometry, ODB extractor and Data Check runner. All candidates are linear modal, not certified design combinations. No Abaqus executed. Do not start all candidates automatically.\n',encoding='utf8')
    return queue

def materialize(pkg,cid,model,dest):
    r=[r for r in ov.rows(pkg/'queue.csv') if r['case_id']==cid and r['model']==model];assert len(r)==1;r=r[0];mod=ov.checked_module(pkg);raw=(pkg/r['wind_file']).read_bytes();eb=(pkg/r['eq_file']).read_bytes();assert ov.sha(raw)==r['wind_sha256'] and ov.sha(eb)==r['eq_sha256']
    names=list(mod.js(pkg/'core/mapping.json'));t,v=mod.wload(raw,names);wb=mod.wind_block(t,v,names);d=assemble(pkg,mod,model,r['step'],float(r['duration_s']),wb,eb);assert ov.sha(d)==r['deck_sha256']
    dest.mkdir(parents=True,exist_ok=False);(dest/'run.inp').write_bytes(d);r.update(duration_s=float(r['duration_s']),event_onset_s=START,field_interval_s=.05,expected_max_frames=int(np.ceil(float(r['duration_s'])/.05))+1);ov.dump(dest/'job.json',r)
    ov.geometry(pkg/'core',model,dest/'geometry');a=mod.amplitude(eb,'PE_X');b=mod.amplitude(eb,'PE_Z');np.savetxt(dest/'base_motion.csv',np.c_[a,b[:,1]],delimiter=',',fmt='%.17g',header='t_s,A_X_mps2,A_Z_mps2',comments='')
    for n in ('extract_full_v2.py','RUN_CHECK.ps1'):shutil.copy2(P(__file__).parent/n,dest/n)
    print('Standalone combined candidate verified',cid,model,r['deck_sha256'])

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    a=argparse.ArgumentParser();sub=a.add_subparsers(dest='cmd',required=True);p=sub.add_parser('build');p.add_argument('seismic',type=P);p.add_argument('etm',type=P);p.add_argument('source',type=P);p.add_argument('out',type=P);p.add_argument('--speed',type=int,choices=[15,24]);p=sub.add_parser('materialize');p.add_argument('--package',type=P,required=True);p.add_argument('--case',required=True);p.add_argument('--model',choices=ov.MODELS,required=True);p.add_argument('--dest',type=P,required=True);q=a.parse_args()
    if q.cmd=='build':make_package(q.seismic,q.etm,q.source,q.out,q.speed)
    else:materialize(q.package,q.case,q.model,q.dest)
