"""Existing flange material/geometry and archived stress analysis. No solver."""
from pathlib import Path
import argparse,csv,copy,hashlib,json,math,re,zipfile
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);a=p.parse_args()
studio=Path('public/thesis-studio');out=Path('research/wind-tower/manuscript-history/2026-12-17-flange-total-stress');out.mkdir(parents=True,exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
jb=lambda x:(json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
def attr(s,k):
 m=re.search(r'(?:^|,)\s*'+re.escape(k)+r'\s*=\s*([^,\r\n]+)',s,re.I);assert m,(s,k);return m[1].strip()
def blocks(text):
 res=[]
 for line in text.splitlines():
  s=line.strip()
  if not s or s.startswith('**'):continue
  if s.startswith('*'):res.append([s,[]])
  elif res:res[-1][1].append(s)
 return res
def flange(text):
 m=re.search(r'(?ims)^\*Part,\s*name=FLANGE_SOLID\b.*?^\*End Part[^\r\n]*',text);assert m
 part=m.group();nodes={};elements={};types=set();material=None
 for h,ls in blocks(part):
  k=h.split(',')[0].upper()
  if k=='*NODE':
   for l in ls:
    v=l.split(',');nodes[int(v[0])]=list(map(float,v[1:4]))
  if k=='*ELEMENT':
   types.add(attr(h,'type'))
   for l in ls:
    v=list(map(int,l.split(',')));elements[v[0]]=v[1:]
  if k=='*SOLID SECTION':material=attr(h,'material')
 assert len(nodes)==10368 and len(elements)==6912 and types=={'C3D8I'}
 inst=re.search(r'(?ims)^\*Instance,\s*name=FLANGE_SOLID-1\b[^\r\n]*\r?\n(.*?)^\*End Instance',text);assert inst
 lines=[l for l in inst[1].splitlines() if l.strip() and not l.startswith('**')];assert len(lines)==1
 translation=list(map(float,lines[0].split(',')));assert translation==[0.,112.,0.]
 section=[];active=False
 for h,ls in blocks(text):
  if h.lower().startswith('*material'):
   if active:break
   active=attr(h,'name')==material
  if active:section.append([h,ls])
 d={h.split(',')[0].lower():ls for h,ls in section}
 elastic=list(map(float,d['*elastic'][0].split(',')));plastic=[list(map(float,l.split(','))) for l in d['*plastic']]
 mat={'name':material,'E_Pa':elastic[0],'nu':elastic[1],'density_kg_m3':float(d['*density'][0].rstrip(',')),'plastic_table_Pa':plastic}
 assert mat['name']=='Q355_FLANGE_PLATE_T100' and mat['E_Pa']==206e9 and plastic==[[315e6,0.]]
 identity={'nodes':sorted(nodes.items()),'elements':sorted(elements.items()),'translation':translation,'material':mat}
 return nodes,elements,translation,mat,section,identity,sha(jb(identity))
archive=studio/'inp-archive/R57_NATIVE/R57_native_model.zip'
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 found=[(n,z.read(n)) for n in z.namelist() if n.lower().endswith('.inp')]
 selected=[(n,b) for n,b in found if sha(b)=='5eb50f015b4137af578eeeba3680646f022c5b3bd613c65710d017cf5cd4744f']
 assert len(selected)==1,[(n,sha(b)) for n,b in found]
 member,original=selected[0]
with zipfile.ZipFile(a.baseline) as z:
 paths=[n for n in z.namelist() if n.endswith('R57_EQ04.inp')];assert len(paths)==1
 baseline=z.read(paths[0])
assert sha(baseline)=='c51650b7ba732546e45d0152399954793ea7962b6b29a08b9edcde844eb1eef5'
f=flange(original.decode('utf-8-sig'));other=flange(baseline.decode('utf-8-sig'))
assert f[-1]==other[-1],'Original and baseline flange identities differ'
nodes,elements,translation,material,cards,identity,signature=f
xyz={n:np.array(v)+translation for n,v in nodes.items()}
selected=[(6756,'风与组合作用扰动峰值','积分点6'),(6734,'单独地震扰动峰值','积分点5'),(6738,'地震27 s相位场峰值','积分点6'),(6649,'既有疲劳后处理热点','节点10105')]
positions=[]
for label,role,point in selected:
 cloud=np.array([xyz[n] for n in elements[label]]);c=cloud.mean(0)
 positions.append({'element':label,'role':role,'result_location':point,'centroid_m':c.tolist(),'radius_m':float(np.hypot(c[0],c[2])),'azimuth_X_to_Z_deg':float(math.degrees(math.atan2(c[2],c[0]))%360),'y_span_m':[float(cloud[:,1].min()),float(cloud[:,1].max())],'node_labels':elements[label]})
assert 10105 in elements[6649]
assert all(112.06666<r['y_span_m'][0]<112.06668 and abs(r['y_span_m'][1]-112.1)<1e-7 for r in positions)
rp=studio/'stage-reports/20261207/FLANGE_FATIGUE_ADDENDUM_20261208.md';report=rp.read_text()
assert sha(rp.read_bytes())=='e6d0800c50e15abf7958d0910358490d3b4f9f26ed00e1ff402a332df3b2ba06'
for token in ['315.000','342.205','6649','10105','Gravity','DYN_NTM_PILOT','601']:assert token in report
oldp=Path('research/wind-tower/manuscript/final-thesis/chapters/04_10MW混合塔架风致疲劳性能分析.md');oldtext=oldp.read_text()
assert '最不利位置位于法兰上表面单元6649、节点10105，最短寿命' in oldtext
historical={'base_state_reported_max_mises_MPa':315.,'reported_reconstructed_total_max_mises_MPa':342.205,'duration_s':600,'reported_frames':601,'frame_spacing_s':1.,'fatigue_hotspot_element':6649,'fatigue_hotspot_node':10105,'reported_total_peak_location':None,'source_report_sha256':sha(rp.read_bytes()),'old_chapter_sha256':sha(oldp.read_bytes())}
comparison={'envelope_max_ratio':342.205/315.,'envelope_max_difference_MPa':342.205-315.,'envelope_max_increase_percent':(342.205/315.-1)*100,'flange_initial_yield_MPa':material['plastic_table_Pa'][0][0]/1e6,'total_peak_to_baseline_initial_yield_reference':342.205/(material['plastic_table_Pa'][0][0]/1e6)}
assert abs(comparison['envelope_max_increase_percent']-8.63650793650794)<1e-10
(out/'material.json').write_bytes(jb(material));(out/'control_positions.json').write_bytes(jb(positions));(out/'source-stress-report.md').write_text(report)
(out/'flange_material_cards.inp').write_text('\n'.join(h+'\n'+'\n'.join(ls) for h,ls in cards)+'\n')
(out/'flange_mesh_identity.json').write_bytes(jb(identity))
with (out/'control_positions.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['element','role','result_location','centroid_X_m','centroid_Y_m','centroid_Z_m','centroid_radius_m','centroid_azimuth_deg','y_min_m','y_max_m'])
 for r in positions:w.writerow([r['element'],r['role'],r['result_location'],*r['centroid_m'],r['radius_m'],r['azimuth_X_to_Z_deg'],*r['y_span_m']])
mp=studio/'editor-data/manuscript-advisor-v31.json';raw=mp.read_bytes();doc=json.loads(raw);before=copy.deepcopy(doc)
ch=next(c for c in doc['chapters'] if c['id']=='05');assert len(ch['blocks'])==39
(out/'chapter05-before.json').write_bytes(jb(ch));by={x['id']:x for x in ch['blocks']};changes=[]
def change(id,text):
 changes.append({'id':id,'before':by[id].get('text'),'after':text});by[id]['text']=text
def para(id,text):return {'id':id,'kind':'text','style':'Normal','text':text,'has_math':False,'has_media':False}
def table(id,rows):return {'id':id,'kind':'table','rows':rows,'evidence_scope':{'analysis':'source INP parsing and archived report comparison','source_original_inp_sha256':sha(original),'source_baseline_inp_sha256':sha(baseline)}}
def cap(id,text):return {'id':id,'kind':'caption','style':'表题','text':text,'has_math':False,'has_media':False}
change('adv31-ch5-3','5.3 静动力总应力与控制部位分析')
change('adv31-ch5-31','5.3.1 应力张量重建与单独风荷载结果')
change('adv31-ch5-31a','线性扰动步输出平衡态附近的应力增量。对同一实例、单元、积分点和坐标基底，采用初始平衡应力与动力扰动张量重建总应力：')
change('acad31-mises-p','其中I为二阶单位张量，冒号表示双点积。先对六个应力分量进行张量叠加，再计算等效应力；不同空间位置的Mises极值不作标量相加。')
i=ch['blocks'].index(by['acad31-mises-p'])+1
new=[para('total17-existing-result','既有单独风荷载后处理以Gravity末帧为静态基态，对DYN_NTM_PILOT的600 s扰动历程逐帧重建，共601个场帧。静态应力包络最大值为315.000 MPa，重建总应力包络最大值为342.205 MPa；两包络最大值之差为27.205 MPa、相对增加8.64%。该增幅描述区域包络变化，不作为同一积分点的应力增量。法兰原生输入中的弹性模量为206 GPa，初始屈服参数为315 MPa；与钢塔段345 MPa参数分别使用。'),cap('total17-cap','表5-2　过渡法兰材料参数与既有单独风总应力结果'),table('total17-table',[
 ['项目','数值','数据来源或定义'],['法兰厚度 / mm','100','原始实体节点几何'],['弹性模量 / GPa','206','法兰材料Elastic输入'],['初始屈服参数 / MPa','315','法兰材料Plastic首点'],['静态基态Mises包络峰值 / MPa','315.000','既有单风后处理记录'],['静动力总应力Mises包络峰值 / MPa','342.205','600 s张量重建结果记录'],['总应力峰值/初始屈服参数','1.0864','局部需求筛选参照']]),para('total17-material-meaning','由总应力峰值与材料初始屈服参数的参照比可见，局部需求已达到需要考察塑性重分布的量级。该线性化重建结果用于确定局部材料状态检查范围；后续强度评价采用同一材料点的总应力与塑性状态，不将动态扰动应力或疲劳示例材料强度代入。')]
ch['blocks'][i:i]=new
change('s2-stress-bound-result','第5.2.3节同步相位的法兰场极值给出130.06～144.00 MPa的一致性区间，组合作用143.10 MPa落在该区间内。这一场包络比较与表5-2的静动力总应力重建分别报告。')
change('adv31-ch5-32','5.3.2 材料状态与控制位置比较')
change('adv31-ch5-32a','依据原始实体单元连接关系定位各评价指标的控制区域。表5-3采用单元质心坐标表示空间位置，积分点或节点标识仍按原始结果保留。原生输入与正式基准输入的法兰节点、单元、装配位置及材料参数一致，故相同单元标签可用于本组几何定位。')
i=ch['blocks'].index(by['adv31-ch5-32a'])+1
rows=[['评价指标','单元及结果位置','质心X / m','质心Y / m','质心Z / m','质心半径 / m']]
for r in positions:rows.append([r['role'],str(r['element'])+' / '+r['result_location'],*[f'{x:.4f}' for x in r['centroid_m']],f"{r['radius_m']:.4f}"])
ch['blocks'][i:i]=[cap('total17-positions-cap','表5-3　不同评价指标对应的法兰控制单元位置'),table('total17-positions',rows),para('total17-spatial-result','风与组合作用的动态峰值均位于6756号单元，其质心半径为2.4581 m；地震控制单元6734、6738的质心半径约2.4591 m和2.4581 m。三者均处于法兰上部外缘单元层，高程范围112.0667～112.1000 m，工况变化主要改变控制扇区。由此可将上部外缘带作为局部受力分析的优先区域，并沿相邻单元比较应力分布，而非仅保留单个极值。'),para('total17-hotspot-distinction','既有疲劳后处理标记的热点为6649号单元、10105号节点，位置在法兰上表面；它与6756号动态峰值单元不同。疲劳热点受循环幅值、平均应力及示例S–N曲线共同影响，总应力峰值则取决于静态基态与扰动张量的组合。因此分别使用“动态应力控制点”“总应力控制点”和“疲劳热点”，不以其中一种位置替代其他指标的控制位置。'),para('total17-mechanism','就当前真实结果而言，已确定的是法兰上部外缘的高需求区域及其随荷载类型变化的环向位置。具体受力机理按该区域的径向、环向及竖向应力分量、上下表面差异和塑性状态比较；钢材采用总应力与塑性应变，邻接混凝土采用主应力及拉压状态，预应力筋采用总轴向应力。相同工况下的材料状态结果用于选择局部改进对象。')]
change('adv31-ch5-5a','三类荷载下，法兰动态应力的控制单元均位于上部外缘带，风与组合作用对应相同的6756号单元，但峰值时刻分别为343 s和57 s。既有单独风总应力重建记录由静态包络315.000 MPa增至342.205 MPa，表明静态基态对局部受力评价不可忽略。疲劳热点6649号单元与动态峰值单元不同，材料状态与潜在破坏位置应按相应物理指标分别确定。')
replacements={x['before']:x['after'] for x in changes if x['id'] in ('adv31-ch5-3','adv31-ch5-31','adv31-ch5-32')}
for c in doc['chapters']:
 if c['id']=='05':continue
 for block in c['blocks']:
  old=block.get('text','');stripped=old.strip()
  if stripped in replacements:block['text']=old[:len(old)-len(old.lstrip())]+replacements[stripped]
revision={'source_main':'0242ba28083718081e384a125bc62e092bd22408','parent_manuscript_sha256':sha(raw),'source_original_inp_sha256':sha(original),'source_baseline_inp_sha256':sha(baseline),'geometry_material_signature':signature,'source_report_sha256':sha(rp.read_bytes()),'added_block_ids':[x['id'] for x in ch['blocks'] if x['id'].startswith('total17-')],'changed_existing_block_ids':[x['id'] for x in changes],'solver_invoked':False,'raw_stress_history_recomputed':False}
doc['online_revision']['flange_total_stress_20261217']=revision
mp.write_bytes(jb(doc));(out/'chapter05-after.json').write_bytes(jb(ch));(out/'changes.json').write_bytes(jb(changes))
assert len(ch['blocks'])==48
for oldc,newc in zip(before['chapters'],doc['chapters']):
 indexed={x['id']:x for x in newc['blocks']}
 for oldb in oldc['blocks']:
  assert oldb['id'] in indexed
  for k in ('rows','equation_latex','equation_label','figure_asset'):assert oldb.get(k)==indexed[oldb['id']].get(k),(oldb['id'],k)
receipt={'status':'EXISTING_RESULT_ANALYSIS_COMPLETE','source_original_zip_sha256':sha(archive.read_bytes()),'source_original_inp_member':member,'source_original_inp_sha256':sha(original),'source_paired_input_sha256':sha(baseline),'matching_original_and_paired_flange':True,'geometry_material_signature':signature,'material':material,'historical_result':historical,'derived_comparison':comparison,'control_elements':positions,'fatigue_hotspot_node_coordinate_m':xyz[10105].tolist(),'manuscript_sha256':sha(mp.read_bytes()),'new_tables':['5-2','5-3'],'scope':'Existing input geometry/material extraction and archived single-wind stress result interpretation. No new ODB read, solve, engineering yield certification or implied total-stress hotspot.'}
(out/'receipt.json').write_bytes(jb(receipt))
(out/'official-method-references.json').write_bytes(jb([{'title':'General and Perturbation Procedures','version':'Abaqus 2025','url':'https://docs.software.vt.edu/abaqusv2025/English/SIMACAEANLRefMap/simaanl-c-linearnonlinear.htm','use':'Perturbation response is relative to preceding general base state.'},{'title':'Conventions: Stress Invariants','version':'Abaqus 2025','url':'https://docs.software.vt.edu/abaqusv2025/English/SIMACAEMODRefMap/simamod-c-conventions.htm','use':'Compute Mises invariant after consistent-coordinate tensor addition.'}]))
print('FLANGE_TOTAL_STRESS_ANALYSIS_PASS',json.dumps({k:v for k,v in receipt.items() if k!='control_elements'},ensure_ascii=False))
