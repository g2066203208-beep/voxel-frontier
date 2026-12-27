import os,json,csv,pathlib,hashlib,re,collections
from pathlib import Path
w=Path("D:/WT52")
p=w/'I8R'/'NEW21_pilot_20261226'
a=p/'advisory_audit_20261227';ss=p/'stage1_synthesis_20261226';t=a/'snapshot'/'research'/'wind-tower'
def csvr(f):
 with open(f,encoding='utf-8-sig',errors='replace',newline='') as fi:return list(csv.DictReader(fi))
def tail(f,n=260):
 with f.open('rb')as fi:fi.seek(max(0,f.stat().st_size-n));return fi.read().decode('utf8','replace').strip()
def j(f):return json.loads(f.read_text(encoding='utf-8-sig'))
s=p/'stage1_20261226';v=p/'paper_v18_20261227';u=v/'ch4_revision'/'window_check';m=p/'stage2_identification_20261226';f=w/'FE21';ww=w/'W98';st=ww/'static'/'strain'/'DMP'
dest=Path(__file__).resolve().parent
baseurl='https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-'
def rel(d):return d.relative_to(w).as_posix()
def save(name,rows):
 with (dest/name).open('w',encoding='utf-8-sig',newline='') as out:
  wr=csv.DictWriter(out,fieldnames=list(rows[0]));wr.writeheader();wr.writerows(rows)
def done(d,job='run',log='solve.log'):
 return 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in tail(d/(job+'.sta')) and 'Abaqus JOB '+job+' COMPLETED' in tail(d/log)
raw=[]
def add(d,job,step,cat,batch,model,case,proof,issue,h,kind='30阶模态动力',partial=False):
 assert proof.is_file()and(d/(job+'.sta')).is_file()
 raw.append(dict(batch=batch,category=cat,method=kind,model=model,case=case,job=rel(d)+'/'+job,step=step,acceptance='完整步，中断作业'if partial else 'STA及控制台完成',summary=rel(proof),deck_sha256_receipt=h,issue=baseurl+str(issue)))
dc={r['case']:r for r in csvr(ww/'dc98.csv')}
queue={r['case_id']+'_'+r['model']:r for r in csvr(ww/'queue98.csv')}
assert set(queue)==set(dc) and len(dc)==98 and sum(int(r['count'])for r in dc.values())==104
assert all(x['errors']=='0' and x['state']=='DC_COMPLETED_REVIEW_REQUIRED' for x in dc.values())
assert all(x['sha256'].lower()==queue[k]['expected_deck_sha256'].lower()for k,x in dc.items())
for mod in ['A100','IR120']:
 d=st/(mod+'_SOLVE');proof=d/'SOLVE_RECEIPT.json';o=j(proof)
 assert o['completed']and done(d,o['job'],'console.log')
 assert {u0['step']for u0 in csvr(d/'verified/case_summary.csv')}=={u0['case']for u0 in csvr(d/'balance.csv')}
 for r in csvr(d/'balance.csv'):
  assert r['model']==mod and max(float(r['relative_force_residual']),float(r['relative_moment_residual']))<1e-5
  add(d,o['job'],r['case'],'W','W98静力',mod,r['case']+'_'+mod,proof,8028949776,o['input_sha256'],'静力扰动')
wind_cases={x.name for x in (ww/'screen').iterdir()if x.is_dir()}
for case in sorted(wind_cases):
 d=ww/'screen'/case;o=j(d/'job.json')
 assert done(d,log='solve_console.log') and case in queue and o['case_id']+'_'+o['model']==case
 assert (d/'remote_verified.json').is_file()
 z=j(d/'verified/summary.json')
 assert z['status']=='EXTRACTED' and z['step']==o['step'] and abs(z['field_last_s']-599.95)<0.001
 add(d,'run',o['step'],'W','W98停驻',o['model'],case,d/'job.json',8084318518 if o['model']=='A100'else 8056283435,o['deck_sha256'])
assert len(raw)==26
assert {x['case']for x in raw if x['model']=='A100'}=={x['case']for x in csvr(ss/'wind_inputs.csv')}
dcmap=[]
for k,r in dc.items():
 z=queue[k]
 if z['kind']=='wind':
  assert not (ww/'jobs'/k/'run.sta').exists()
  n=1 if k in wind_cases else 0
 else:n=4
 dcmap.append(dict(case=k,speed_mps=z['speed_mps'],model=z['model'],original_check=r['state'],warning_count=r['warnings'],error_count=r['errors'],check_sha256=r['sha256'],matched_production_conditions=n,production_source=('DMP 静力'if n==4 else 'screen 动力' if n==1 else '无 W98 正式完成凭证')))
assert sum(r['matched_production_conditions'] for r in dcmap)==26
for r in csvr(w/'I7R6/verified.csv'):
 rec,mod=r['record'],r['model']
 if rec=='TCU068':
  d=w/('A100_OneClick' if mod=='A100'else 'IR120_TCU068');job=mod+'_I7R'
 else:d=w/'I7R6'/(rec+'_'+mod);job='run'
 assert done(d,job,'solve.txt')
 proof=d/'extracted/summary.json';o=j(proof)
 assert o['status']=='EXTRACTED' and abs(float(o['history_last_s'])-float(r['last_s']))<1e-4
 add(d,job,o['step'],'E','旧七度罕遇',mod,rec,proof,7993991400,r['deck_sha256'])
for r in csvr(w/'I8R/jobs.csv'):
 case=r['case_id']+'_'+r['model'];d=w/'I8R'/case
 if not (d/'run.sta').exists():continue
 assert r['case_id']=='I8R_EQ05'and done(d,log='solve.txt')
 proof=p/'batch'/(case+'_audit.json');o=j(proof)
 assert o['verified'] and o['historical']and o['deck_sha256']==r['screen_sha256']
 add(d,'run',r['step'],'E','旧八度罕遇',r['model'],r['case_id'],proof,8088890796,o['deck_sha256'])
for r in csvr(s/'source7.csv'):
 d=p/('NEW21_I8R_'+r['record']+'_A100');o=j(d/'job.json')
 assert done(d,log='solve_console.log') and o['deck_sha256']==r['INP']
 add(d,'run',o['step'],'E','NEW21八度罕遇','A100',r['record'],d/'job.json',8090126349,r['INP'])
assert len(raw)==49
hashfe={v0['path']:v0['sha256'] for v0 in csvr(m/'legacy_hashes.csv')}
for label in ['A','A120','B','B120','R','R120','R/savedF','H120']:
 d=f/label;mod='IR120' if '120'in label else 'A100';o=j(d/'model.json')
 ef=label=='R/savedF'
 if ef:
  q=j(f/'R/post/savedF_check.json')
  assert q['following_step_frames']==0
  assert not done(d,'cont','cont.log') and not q['job_completed'] and q['case']=='F11'and q['n_frames']==280 and abs(q['last_time']-278.995)<0.001
 else:assert done(d,'cont','cont.log')
 for row in o['cases']:
  name=row['name']
  if ef and name!='F11':continue
  ref=f/('R' if ef else 'retain_H120_20261226'if label=='H120' else label)/'post'/(name+'_frames.csv')
  assert ref.exists()
  frames=csvr(ref)
  assert frames[-1]['case']==name and abs(float(frames[-1]['t_s'])-(248.995 if name=='E07' else 278.995))<0.001
  cat='WE' if row['wind'] is not None and row['eq'] is not None else 'E' if row['eq'] is not None else 'W'
  assert (cat=='WE')==(name[0]in 'CFD')
  assert (cat=='W')==name.startswith('W')
  add(d,'cont',name,cat,'FE21',mod,name,ref,7901203586 if ef else 7902576390,hashfe.get('FE21/'+label+'/cont.inp',o['sha256']),partial=ef)
assert len(raw)==73
for batch,rd,receipt,iss,desc,triplet in [
 ('D05基准','operating_20261226','native_evidence.json',8092661449,'A100',True),('D05模态复核','mode90_20261227','mode_review.json',8111296766,'A100',True),
 ('D05材料','stage2_material_20261227','mat_evidence.json',8109929782,'A100 Q420N',True),
 ('D05网格','mesh_20261226','mesh_evidence.json',8093294600,'A100 L6',False),('D05网格','stage1_synthesis_20261226','circ_evidence.json',8094252710,'A100 C48',False),
 ('D05网格','stage2_identification_20261226','c31_evidence.json',8094963788,'A100 C96',False),
 ('D05预压','stage2_identification_20261226/P99','../pt_evidence.json',8095324078,'A100 P99',False),
 ('D05预压','stage2_identification_20261226/P101','../pt_evidence.json',8095324078,'A100 P101',False)]:
 d=p/rd;proof=(d/receipt).resolve();o=j(proof);o=o.get(d.name,o)
 assert done(d)and (o.get('solve_complete') or 'COMPLETED SUCCESSFULLY'in o['native'])
 h=o.get('hashes',o.get('sha256',{})).get('run.inp','')
 for case,cat in [('E_D05','E'),('W_114','W'),('WE_114_D05','WE')]:
  if not triplet and cat!='WE':continue
  add(d,'run',case,cat,batch,desc,case,proof,iss,h,'90阶模态动力'if '90'in rd else '30阶模态动力')
for d in (s,p/'pulse90_20261227'):assert done(d)
assert j(s/'pulse_manifest.json')['independent_steps']==j(p/'pulse90_20261227/basis_input.json')['steps']==['PULSE_X','PULSE_Z']
assert len(set((r['job'],r['step'])for r in raw))==len(raw)
assert len(raw)==87
for key in sorted(set(r['batch']for r in raw)):
 rr=[r for r in raw if r['batch']==key];print(key,len(set(x['job']for x in rr)),collections.Counter(x['category'] for x in rr))
print('group',collections.Counter(r['category'] for r in raw),len(set(r['job']for r in raw)))
print('unusual hashes',[(r['batch'],r['model'],str(r['deck_sha256_receipt'])[:65])for r in raw if len(r['deck_sha256_receipt'])!=64][:4])
orth={r['case_id'] for r in csvr(s/'levels_peaks.csv')}
modes90={r['case_id'] for r in csvr(p/'pulse90_20261227/peak72.csv')}
assert orth==modes90 and len(orth)==63
rot={(r['eq'],int(r['deg'])) for r in csvr(s/'angles_rna7.csv')}
assert rot=={(r['eq'],int(r['deg'])) for r in csvr(s/'angles_local7.csv')}
coarse={(r['wind'],r['eq'],int(r['deg']),30) for r in csvr(s/'angles_wind_eq.csv')}
shift={(r['wind'],r['eq'],int(r['deg']),int(r['onset_s'])) for t0 in [30,40,50] for r in csvr(ss/('combo_%s.csv'%t0))}
extra=csvr(s/'R05_degree_local.csv')
fine={(r['wind'],'R05',int(r['deg']),30)for r in extra if r['wind']!='pure'}
pure={('R05',int(r['deg']))for r in extra if r['wind']=='pure'}
ntm={(r['wind'],r['record'])for r in csvr(u/'matrix21.csv')}
assert (len(rot),len(pure),len(rot&pure),len(rot|pure))==(168,360,24,504)
assert (len(coarse),len(shift),len(coarse&shift),len(coarse|shift))==(2520,630,210,2940)
assert (len(fine),len(fine&(coarse|shift)),len(coarse|shift|fine))==(5400,360,7980)
assert len(ntm)==21 and ('W11','D05')in ntm
print('rot/1deg combined',len(rot|pure),'parked base',len(coarse|shift),'incl. fine',len(coarse|shift|fine))
assert all(re.fullmatch(r'[A-Fa-f0-9]{64}',r['deck_sha256_receipt'])for r in raw)
def addrec(code,category,n,desc,src,overlap,comment):
 rtable.append(dict(series=code,category=category,number=n,meaning=desc,source=rel(src),overlap=overlap,issue=baseurl+str(comment)))
rtable=[]
addrec('NEW21','E',len(orth),'30阶，六七八度×三水准×七条',s/'levels_peaks.csv','含7条I8R和1条I7D D05的同条件原生参照',8092196351)
addrec('NEW21_90','E',len(modes90),'90阶同一63格，21条双水平记录各按三级幅值',p/'pulse90_20261227/peak72.csv','同一输入不增加样本',8112967125)
addrec('I8R_15deg','E',len(rot),'七波，各24方向',s/'angles_rna7.csv','含7条原方向',8090886907)
addrec('R05_1deg','E',len(pure),'R05单震加密',s/'R05_degree_local.csv','重合24；两方向表并集504，仍含7个原方向',8090886907)
addrec('NTM','WE',len(ntm),'三档运行风×七度设防D01至D07',u/'matrix21.csv','含11.4 m/s与D05原生参照，原18格被21格包含',8117191710)
addrec('EWM_15deg','WE',len(coarse),'15停驻风×7波×24方向，起震30 s',s/'angles_wind_eq.csv','40和50 m/s分别504、2016，均含在本表内',8091616813)
addrec('EWM_shift','WE',len(shift),'15停驻风×7波×2极性×3时移，另见同目录combo_40和combo_50',ss/'combo_30.csv','与方向表重合210，基础并集2940；本630格有截面结果',8091616813)
addrec('R05_WE_1deg','WE',len(fine),'R05与15条停驻风加密，360方向，起震30 s',s/'R05_degree_local.csv','重合360，含全部加密并集7980，仅为筛查条件',8090886907)
addrec('W11','W',1,'FE21 C11减E07恢复起震后248.995 s风增量',u/'wind_channels.csv','与原生W_114有104.995 s重合；不算新风场或新作业',8117191710)
save('native_steps.csv',raw);save('wind98_check.csv',dcmap);save('reconstruction.csv',rtable)

groups=[]
for b0,mod in sorted({(r['batch'],r['model'])for r in raw}):
 rows=[r for r in raw if r['batch']==b0 and r['model']==mod]
 groups.append(dict(batch=b0,model=mod,fully_completed_jobs=len({r['job'] for r in rows if r['acceptance'].startswith('STA')}),partially_usable_jobs=len({r['job']for r in rows if not r['acceptance'].startswith('STA')}),W=sum(r['category']=='W'for r in rows),E=sum(r['category']=='E'for r in rows),WE=sum(r['category']=='WE'for r in rows),steps=' '.join(r['step'] for r in rows)))
save('by_model_batch.csv',groups)
assert sum(r['fully_completed_jobs']for r in groups)==58 and sum(r['partially_usable_jobs']for r in groups)==1
assert collections.Counter(r['category']for r in raw if r['acceptance'].startswith('STA'))=={'W':38,'E':28,'WE':20}
