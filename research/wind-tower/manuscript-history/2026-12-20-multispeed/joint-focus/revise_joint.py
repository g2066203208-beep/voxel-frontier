"""Prepare a research revision without changing the archived 09 deliverables."""
from pathlib import Path
import re,csv,hashlib,json
root=Path(__file__).resolve().parent
name='manuscript-advisor-v31.json'
src=root.parent/'v09'/name
digest=hashlib.sha256(src.read_bytes()).hexdigest()
assert digest=='c095582e09daf116f99e8b5ebed8f60dcfe7893a3d9623e9a9d2da4362afd7be',digest
m=json.loads(src.read_bytes())
m['online_revision']=dict(version='V31-R52-10',date='2026-12-20',base_commit='4679e4d9dfd3369a9cd52aba04c2035ec2016bf1',base_sha256=digest,scope='集中讨论钢混结合部，比较三类荷载在相同地震相位下的截面、邻段与法兰响应。第三章单风比较保留位移、弯矩和频谱。')
m['publication_state'].update(status='anonymous_research_review',current_text=name,label_zh='匿名审阅稿 V31-R52-10，钢混结合部修订。',evidence='research/wind-tower/manuscript-history/2026-12-20-multispeed/joint-focus')
blocks=lambda:[b for c in m['chapters'] for b in c['blocks']]
B={x['id']:x for x in blocks()}
B['wind36-v9-stat-text']['text']=B['wind36-v9-stat-text']['text'].split('，表3-10的等效弯矩')[0]+'。'
B['b0525']['text']='表3-10分别列出36组单风工况中塔顶合位移峰值、塔底合弯矩峰值及塔底合弯矩均方根的最大值和对应工况。'
B['b0526']['text']='表3-10　36组单风工况的控制峰值与均方根'
B['b0527']['rows']=B['b0527']['rows'][:4]
for r,t in zip(B['b0527']['rows'][1:],['合位移峰值最大','合弯矩峰值最大','合弯矩均方根最大']):r[-1]=t
B['total17-positions']['rows'][-1][0]='钢壁传力带对照位置'
B['total17-hotspot-distinction']['text']='表5-3另列6649号单元的10105号节点，以标识钢壁传力带内的对照位置。下文沿该单元所在的板厚路径比较应力分量，并在单风直接动力试算中考察该单元第5积分点的等效塑性应变增量。节点位置与积分点取值位置应予区分。'
b=B['sec17-paths']
b['text']=b['text'].replace('一列既有疲劳热点区域','一列钢壁传力带对照区域')
B['adv31-ch5-11a']['text']='钢塔底部、过渡法兰与混凝土顶节共同构成高程112 m附近的钢—混凝土结合部。钢塔壁将轴力、剪力和弯矩传至法兰，法兰下表面与混凝土顶面相连。预应力筋在锚固位置施加集中力。钢塔壁与法兰上表面、混凝土顶面与法兰下承压面均采用绑定约束。该假定维持绑定区域的位移连续，因而下文考察法兰内环弯曲、锚固带及钢塔壁下方的应力分布。高程109.20 m处的接触算例描述第30节与第31节混凝土之间的干接缝，其压力和开度不能用于判定112 m处法兰与混凝土之间的承压和分离。'
q=json.loads((root/'comparison.json').read_bytes())
rows={(r['tag'],int(r['phase_s'])):r for r in csv.DictReader((root/'same_phase.csv').open(encoding='utf8'))}
assert len(rows)==240
def vals(field,places,keys='WEC'):
    return '、'.join(('%.*f'%(places,float(rows[k,27][field]))) for k in keys)
mom,cc,ss,ff=[q['change_at_57s_pct'][k] for k in ['dM_MNm','C31_abs_MPa','S01_abs_MPa','flange_IR120_MPa']]
def para(i,s):return dict(id=i,kind='text',style='Normal',text=s,has_media=False,has_math=False)
new=[
para('joint10-phase','为考察相邻构件与法兰的响应是否按相同比例变化，将第4.6.7节的IR120截面结果与全法兰重建等效应力按保存时刻配对。以组合工况的起震时刻为相位零点，单风与组合取30～109 s，单震取0～79 s，间隔1 s，每种工况取80帧。单风的相位仅表示与组合工况对应的风载时刻。'),
para('joint10-demand',f'起震后27 s，按单风、单震和组合的顺序，109.55 m处混凝土截面的近似合弯矩增量分别为{vals("dM_MNm",2)} MN·m，全法兰最大等效应力分别为{vals("flange_IR120_MPa",3)} MPa。与同刻单风相比，组合下的截面合弯矩增量提高{mom:.2f}%，混凝土顶节与钢塔首段的轴向扰动应力绝对最大值分别提高{cc:.2f}%和{ss:.2f}%，而法兰最大等效应力仅提高{ff:.2f}%。两种工况的法兰控制位置均为4992号单元第8积分点。'),
para('joint10-limit','截面弯矩取自混凝土轴向应力增量的面积积分，邻段指标分别取各段的空间极值，法兰等效应力则计入预压和重力产生的初始应力。三者的取值范围和参考状态不同。上述结果表明，按截面弯矩增幅等比例估算法兰总应力会高估该时刻的增幅。若要定量分解各构件的传力份额，还需在同一时刻将钢塔底截面、筋束端部及混凝土顶截面的力和力矩移至同一参考点，并计入过渡段自重、惯性力及其他外荷载。')]
ch5=m['chapters'][5]['blocks']
k=ch5.index(B['r53-flange-history-analysis'])+1
ch5[k:k]=new
removed={'b0534','b0535','b0536','b0927','b0865','b0925'}
assert removed<=B.keys()
for c in m['chapters']:c['blocks']=[b for b in c['blocks'] if b['id'] not in removed]
cite=re.compile(r'\[\d{1,2}(?:[,，–\-、]\d{1,2})*\]')
def move(n):
    i=int(n[0])
    assert i not in (61,62,63),n[0]
    return str(i-3 if i>=64 else i)
def fix(s):
    s=re.sub(r'(?<=（3-)4[2-7](?=）)',lambda n:str(int(n[0])-1),s)
    return cite.sub(lambda m:re.sub(r'\d+',move,m[0]),s)
for b in blocks():
    if 'text' in b:b['text']=fix(b['text'])
    if 'rows' in b:b['rows']=[[fix(v) if isinstance(v,str) else v for v in r] for r in b['rows']]
    if re.fullmatch(r'3-4[2-7]',b.get('equation_label','')):
        b['equation_label']='3-'+str(int(b['equation_label'][2:])-1)
        assert b['text']=='（'+b['equation_label']+'）'
ref=[];seen=set()
for b in blocks():
    s=b.get('text','')+str(b.get('rows',''))
    match=re.match(r'^\[(\d+)\]\s',s)
    if match:ref.append(int(match[1]));continue
    assert not re.search(r'疲劳|雨流|等效弯矩|载荷DEL|\bDEL\b|fatigue',s,re.I),b['id']
    for c in cite.findall(s):
        for z in re.split(r'[,，、]',c[1:-1]):
            a=re.split('[–-]',z)
            seen.update(range(int(a[0]),int(a[-1])+1))
assert ref==list(range(1,77)),ref
assert seen==set(ref),(set(ref)-seen,seen-set(ref))
labs=[b['equation_label'] for b in blocks() if b.get('equation_label','').startswith('3-')]
assert labs==['3-'+str(i) for i in range(1,47)],labs
(root/name).write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('OK',len(blocks()),len(ref),len(labs),len(seen))
