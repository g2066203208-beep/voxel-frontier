"""Read-only audit of two frozen repository snapshots. No solver, no physical data edits."""
from pathlib import Path, PurePosixPath
import collections, hashlib, json, re, subprocess
MAIN='2df7a43dc16d68e2347bf0041fc02ca7d87596f4'
RESEARCH='382eaa2c3368242a33648e3ea1b13435e65074ca'
out=Path('audit-output');out.mkdir(exist_ok=False)
roots={'main':Path('snapshot-main'),'research':Path('snapshot-research')}
def tree(root):
    raw=subprocess.check_output(['git','-C',str(root),'ls-tree','-r','--name-only','HEAD','-z'])
    return set(raw.decode().strip('\0').split('\0'))
trees={k:tree(v) for k,v in roots.items()}
readset=[]
def read(which,path):
    p=roots[which]/path
    b=p.read_bytes();readset.append({'snapshot':which,'path':path,'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)})
    return b.decode('utf-8-sig')
def save(name,obj):
    (out/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')
manpath='public/thesis-studio/editor-data/manuscript-advisor-v31.json'
j=json.loads(read('main',manpath))
chapters=[];assets=[];citations=collections.Counter();captions=[];headings=[]
seen_ids=collections.defaultdict(list); pending=[]
for c in j['chapters']:
    cid=str(c['id']); text=[]; kinds=collections.Counter(); caps=[];heads=[];has_pending=[]
    for i,b in enumerate(c['blocks']):
        bid=b.get('id','');seen_ids[bid].append([cid,i]);kind=b.get('kind','');kinds[kind]+=1
        s=b.get('text','')
        rows=b.get('rows',[])
        if rows:s+='\n'+'\n'.join(' | '.join(str(v) for v in row) for row in rows)
        text.append('### '+str(i)+' | '+bid+' | '+kind+' | '+b.get('style','')+'\n\n'+s+'\n')
        if b.get('figure_asset'):
            a=b['figure_asset'];a0=a.split('?')[0].split('#')[0]
            local=str(PurePosixPath('public/thesis-studio')/a0.removeprefix('./'))
            exists=local in trees['main']
            assets.append({'chapter':cid,'block':bid,'index':i,'asset':a,'git_path':local,'exists':exists,'caption':b.get('text','')})
            text[-1]+='\nAsset: '+a+' | exists='+str(exists)+'\n'
        if re.match(r'^\s*\d+\.\d+(?:\.\d+)?\s',s):heads.append({'index':i,'id':bid,'text':s})
        if kind in ('caption','figure'):
            m=re.match(r'\s*([图表])\s*(\d+)\s*[-－—.]\s*(\d+)',s)
            if m:
                d={'chapter':cid,'block':bid,'index':i,'type':m[1],'number':m[2]+'-'+m[3],'n':int(m[3]),'text':s}
                caps.append(d);captions.append(d)
        for v in re.findall(r'\[(REF\d+|\d+(?:[-–,，]\d+)*)\]',s):citations[v]+=1
        if re.search(r'尚未|待核|待验证|后续|候选|HOLD|未完成|工作室|GitHub|原生|Data Check|Codex|ChatGPT',s,re.I):
            d={'chapter':cid,'block':bid,'index':i,'text':s};has_pending.append(d);pending.append(d)
    full='\n'.join(text)
    (out/f'chapter-{cid}.md').write_text('# '+c['title']+'\n\n'+full,encoding='utf8')
    chapters.append({'id':cid,'title':c['title'],'blocks':len(c['blocks']),'kinds':dict(kinds),'text_characters':sum(len(b.get('text','')) for b in c['blocks']),'headings':heads,'caption_count':len(caps),'pending_or_process_blocks':len(has_pending)})
    headings.extend([dict(chapter=cid,**h) for h in heads])
save('manuscript-metadata.json',{k:v for k,v in j.items() if k!='chapters'})
save('chapters.json',chapters);save('figure-assets.json',assets);save('captions.json',captions)
save('pending-and-process-language.json',pending)
save('id-collisions.json',{k:v for k,v in seen_ids.items() if len(v)>1})
save('citation-tokens.json',citations)
nums=collections.defaultdict(list)
for x in captions:nums[x['type']+x['number']].append(x)
save('caption-duplicates.json',{k:v for k,v in nums.items() if len(v)>1})
order=[]
for cid in [c['id'] for c in chapters]:
    for typ in ('图','表'):
        seq=[x for x in captions if x['chapter']==cid and x['type']==typ]
        for a,b in zip(seq,seq[1:]):
            if b['n']<=a['n']:order.append({'preceding':a,'following':b})
save('caption-order-reversals.json',order)
# Inventory by paths, not by claims of absence outside these snapshots.
patterns={'meeting':r'AI总结|会议|导师|ADVISOR|MEETING','model_evidence':r'(formal-run|R57_NATIVE|MODEL_BASELINE|verification\.json|baseline).*','native_latest':r'ISSUE52.*(summary|manifest|\.csv$|\.odb$|\.zip$)','governance_routes':r'(governance|requirements|reviews)/.*(ROUTE|ROADMAP|MASTER|AUDIT|BASELINE|REVIEW|WHITEPAPER|总体|路线)','delivery':r'\.(docx|pptx|pdf)$'}
for key,pat in patterns.items():
    save('inventory-'+key+'.json',{which:sorted(p for p in files if re.search(pat,p,re.I) and (p.startswith('research/wind-tower/') or p.startswith('public/thesis-studio/'))) for which,files in trees.items()})
# Latest native comparison source available in research snapshot.
base='research/wind-tower/experiments/ISSUE52_RIGID_REFERENCE_20261216/'
for name in ('issue52_stage1_summary.json','flex_sensitivity_summary.json','flex_stage1_manifest.txt'):
    if base+name in trees['research']:
        s=read('research',base+name);(out/('latest-'+name)).write_text(s,encoding='utf8')
if (roots['research']/(base+'flex_sensitivity_summary.json')).is_file():
    x=json.loads(read('research',base+'flex_sensitivity_summary.json'));a,b=x['same_ramp_comparison']['cases']
    def rel(aa,bb):return 100*(bb-aa)/abs(aa)
    result={k:rel(a[k],b[k]) for k in ('end_theta_rad','end_omega_rad_s','ctm1_last5_rms_Nm','allke_end_J','allvd_end_J','allwk_end_J')}
    result.update(peak_abs_percent=rel(max(abs(a['ctm1_min_Nm']),abs(a['ctm1_max_Nm'])),max(abs(b['ctm1_min_Nm']),abs(b['ctm1_max_Nm']))),positive_peak_percent=rel(a['ctm1_max_Nm'],b['ctm1_max_Nm']),peak_to_peak_percent=rel(a['ctm1_max_Nm']-a['ctm1_min_Nm'],b['ctm1_max_Nm']-b['ctm1_min_Nm']),end_absolute_percent=rel(abs(a['ctm1_end_Nm']),abs(b['ctm1_end_Nm'])))
    save('recomputed-native-percentages.json',result)
    expected=['FLEX_R5_DT005_summary.json','FLEX_R5_DT005_history_raw.csv']
    save('latest-native-file-presence.json',{n:{which:sorted(p for p in files if PurePosixPath(p).name==n) for which,files in trees.items()} for n in expected})
# Export selected text inputs for audit readability; never execute imported scripts.
selected_main=[
'research/wind-tower/governance/DEVELOPMENT_WHITEPAPER.md',
'research/wind-tower/governance/ADVISOR_MEETING_REVIEW_20261215.md',
'research/wind-tower/governance/ADVISOR_18_REQUIREMENTS_20261215.md',
'research/wind-tower/formal-run/R57-v1/README.md',
'research/wind-tower/formal-run/R57-v1/verification.json',
'public/thesis-studio/inp-archive/R57_NATIVE/R57_record.md',
'scripts/qa-jiayu-browser.cjs',
'public/thesis-studio/index.html',
'public/thesis-studio/editor.html',
'public/thesis-studio/editor.js']
for p in selected_main:
    if (roots['main']/p).is_file():
        s=read('main',p); dest=out/'source-text'/p;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(s,encoding='utf8')
save('readset.json',readset)
summary={'snapshots':{'main':MAIN,'research':RESEARCH},'chapter_count':len(chapters),'chapter_statistics':[{k:v for k,v in c.items() if k!='headings'} for c in chapters],'figure_asset_count':len(assets),'missing_figure_assets':[x for x in assets if not x['exists']],'caption_duplicate_keys':[k for k,v in nums.items() if len(v)>1],'caption_order_reversals':len(order),'textual_pending_or_process_blocks':len(pending),'scope':'Static source audit only: no solver, no ODB opening, no validation of file content from names alone, no manuscript edits.'}
save('overview.json',summary)
print(json.dumps(summary,ensure_ascii=False,indent=2))
